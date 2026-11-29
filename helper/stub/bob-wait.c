/* bob-wait: the ~1 MB stand-in for `bob _inbox wait` (proofs/perf-maxxing/shared-waiter/design.md).
 * Hook command: bob-wait <python hook argv...>. It reads the hook's stdin JSON, takes session_id, and when the beacon's
 * waiter runs (STATE/wait/.beacon names a live pid) it registers wait/<sid>.<pid>.json and blocks in kevent() on its own
 * FIFO wait/<sid>.<pid>.fifo. The beacon writes one byte: 'W' = wake (the text is in wait/<sid>.<pid>.msg: copy it to
 * stderr, exit 2, so asyncRewake wakes the model, as the Python hook does), 'B' = leave (exit 0).
 * With no .beacon file it runs the Python hook at once (fork and wait: only its exit 2 passes, any other is 0), stdin fed back through a pipe. When the beacon dies mid-wait
 * (kqueue NOTE_EXIT on its pid, so at once) it waits up to 5 s for a new one and registers again (marked "again", so stopfail runs once); with none it runs the
 * Python hook with BOB_HOOK_AGAIN set; the waiters file then names the child, which lives as long as this stub.
 * No timer: the FIFO, the beacon's exit, .beacon itself (EVFILT_VNODE) and the session's exit are each a kqueue event, so a
 * waiting stub never wakes for nothing (esxr/bob#75: a 10 s timer woke each stub 0.1 times a second, 3.7/s for 37). */
#include <errno.h>
#include <libproc.h>
#include <sys/proc.h>
#include <sys/proc_info.h>
#include <fcntl.h>
#include <sys/event.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define MAXIN (1 << 20)
static char in[MAXIN + 1], dir[1024], fifo[1200], reg[1200], msg[1200], tmp[1300], sid[128];
static size_t inlen;
static char **hook;

static pid_t child;
static void forward(int sig) { if (child > 0) kill(child, sig); }

static void fallback(int again) {
    unlink(fifo); unlink(reg);
    if (again) {
        setenv("BOB_HOOK_AGAIN", in, 1);
        int nul = open("/dev/null", O_RDONLY);
        if (nul >= 0) dup2(nul, 0);
    } else {
        int p[2];
        if (pipe(p) == 0) {  /* the hook JSON is small; a pipe buffer holds 64 KB, larger goes by env as again */
            if (inlen < 60000) { (void)!write(p[1], in, inlen); close(p[1]); dup2(p[0], 0); close(p[0]); }
            else { close(p[0]); close(p[1]); setenv("BOB_HOOK_AGAIN", in, 1); }
        }
    }
    /* fork and wait, never exec: a broken bin/bob (a syntax error, a bad first line) would exit 1 straight to Claude
       Code, and under asyncRewake a nonzero exit can wake the model; a hook that fails each time loops the session
       (anthropics/claude-code#96148: ~30 forced turns), on every session at once. Only exit 2 (a wake) passes. */
    child = fork();
    if (child == 0) { execv(hook[0], hook); _exit(127); }
    if (child < 0) { fprintf(stderr, "bob-wait: fork failed (%s); no wake\n", strerror(errno)); _exit(0); }
    struct sigaction sa = {0};
    sa.sa_handler = forward;
    sigaction(SIGTERM, &sa, NULL); sigaction(SIGINT, &sa, NULL); sigaction(SIGHUP, &sa, NULL);
    /* The child's own session-end test (getppid() == 1) now sees this stub, so watch the session (our parent) too:
       when it ends, end the child and leave at once, with no wake. */
    pid_t sess = getppid();
    int kq = kqueue(), st = 0, both = kq >= 0;
    struct kevent ev;
    /* one change per call: kevent stops at the first failed change, and a pid that has ended fails (ESRCH); the loop's
       own checks see that end, so only both watched means the wait has no timer (esxr/bob#75) */
    EV_SET(&ev, child, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, NULL);
    if (both && kevent(kq, &ev, 1, NULL, 0, NULL)) both = 0;
    EV_SET(&ev, sess, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, NULL);
    if (both && kevent(kq, &ev, 1, NULL, 0, NULL)) both = 0;
    for (int first = 1;; first = 0) {
        if (waitpid(child, &st, WNOHANG) == child) break;
        if (sess <= 1 || getppid() != sess) { kill(child, SIGTERM); waitpid(child, &st, 0); _exit(0); }
        struct kevent got;
        if (both) kevent(kq, NULL, 0, &got, 1, NULL);  /* the child's exit or the session's; a signal ends it early (EINTR) */
        else if (first) continue;  /* a failed watch: an end the checks above see now */
        else nanosleep(&(struct timespec){1, 0}, NULL);  /* no kqueue at all: a look each second, as before */
    }
    if (WIFEXITED(st) && (WEXITSTATUS(st) == 2 || WEXITSTATUS(st) == 0)) _exit(WEXITSTATUS(st));
    if (WIFEXITED(st)) fprintf(stderr, "bob-wait: the hook %s exited %d; no wake\n", hook[0], WEXITSTATUS(st));
    else fprintf(stderr, "bob-wait: the hook %s ended on signal %d; no wake\n", hook[0], WTERMSIG(st));
    _exit(0);
}

static long beacon_pid(void) {  /* the live beacon's pid; 0 when dead; -1 when there is no .beacon (no waiter here) */
    char b[1100], buf[64];
    snprintf(b, sizeof b, "%s/.beacon", dir);
    int fd = open(b, O_RDONLY);
    if (fd < 0) return -1;
    ssize_t n = read(fd, buf, sizeof buf - 1); close(fd);
    if (n <= 0) return 0;
    buf[n] = 0;
    char *end;
    long pid = strtol(buf, &end, 10), start = strtol(end, NULL, 10);
    struct proc_bsdinfo bi;  /* a zombie, or a pid the system gave to another process, is not the beacon */
    if (pid <= 1 || proc_pidinfo((int)pid, PROC_PIDTBSDINFO, 0, &bi, sizeof bi) != (int)sizeof bi) return 0;
    if (bi.pbi_status == SZOMB) return 0;
    return (!start || (long)bi.pbi_start_tvsec == start) ? pid : 0;
}

/* .beacon itself: write() in bin/bob replaces it by a rename (NOTE_DELETE on the old file), the waiter's give-up unlinks
   it while the beacon's process lives on, so no NOTE_EXIT comes (esxr/bob#75). Opened again at each look, so the watch is
   on the file that names the beacon now. 0, or -1 with no .beacon. */
static int bfd = -1;
static int watch_beacon(int kq) {
    char b[1100];
    snprintf(b, sizeof b, "%s/.beacon", dir);
    if (bfd >= 0) close(bfd);  /* its close removes its watch and any event of it not yet read */
    bfd = open(b, O_EVTONLY | O_CLOEXEC);  /* not into the Python hook fallback() runs */
    if (bfd < 0) return -1;
    struct kevent ev;
    EV_SET(&ev, bfd, EVFILT_VNODE, EV_ADD | EV_CLEAR, NOTE_DELETE | NOTE_RENAME | NOTE_WRITE | NOTE_EXTEND | NOTE_REVOKE, 0, NULL);
    return kevent(kq, &ev, 1, NULL, 0, NULL);
}

/* watch the fifo for a byte and the beacon for its exit (NOTE_EXIT: a dead beacon is seen at once, not at a poll) */
static int arm(int kq, int fd, long pid) {
    struct kevent ev[2];
    EV_SET(&ev[0], fd, EVFILT_READ, EV_ADD, 0, 0, NULL);
    EV_SET(&ev[1], (uintptr_t)pid, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, NULL);
    return kevent(kq, ev, 2, NULL, 0, NULL);  /* -1 (ESRCH) when the beacon is already gone */
}

static int enroll(int again) {
    snprintf(tmp, sizeof tmp, "%s.tmp", reg);
    int fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (fd < 0) return -1;
    char head[64];
    snprintf(head, sizeof head, "%d\n%d\n", (int)getpid(), again);
    (void)!write(fd, head, strlen(head));
    (void)!write(fd, in, inlen);
    close(fd);
    return rename(tmp, reg);
}

int main(int argc, char **argv) {
    if (argc < 2) return 0;  /* a bad hook line: no wake (see fallback) */
    hook = argv + 1;
    ssize_t n;
    while (inlen < MAXIN && (n = read(0, in + inlen, MAXIN - inlen)) > 0) inlen += (size_t)n;
    in[inlen] = 0;
    const char *home = getenv("HOME");
    snprintf(dir, sizeof dir, "%s/.local/state/bob/wait", home ? home : "");
    if (getenv("BOB_HOOK_AGAIN")) fallback(0);  /* a Python restart path: never intercept it */
    int handoff = getenv("BOB_WAIT_HANDOFF") != NULL;  /* a Python wait hook became this stub: stopfail already ran */
    unsetenv("BOB_WAIT_HANDOFF");
    char *k = strstr(in, "\"session_id\"");
    size_t m = 0;
    if (k && (k = strchr(k + 12, '"'))) {
        for (k++; *k && *k != '"' && m < sizeof sid - 1; k++) {
            char c = *k;
            if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_')) { m = 0; break; }
            sid[m++] = c;
        }
    }
    sid[m] = 0;
    long bp = m ? beacon_pid() : -1;
    if (bp <= 0) fallback(0);  /* a hand-off too: fallback(1) would leave the waiters file naming this pid, not the child */
    snprintf(fifo, sizeof fifo, "%s/%s.%d.fifo", dir, sid, (int)getpid());
    snprintf(reg, sizeof reg, "%s/%s.%d.json", dir, sid, (int)getpid());
    snprintf(msg, sizeof msg, "%s/%s.%d.msg", dir, sid, (int)getpid());
    unlink(fifo);
    if (mkfifo(fifo, 0600)) fallback(0);
    int fd = open(fifo, O_RDWR | O_NONBLOCK);  /* RDWR: open never blocks; liveness comes from .beacon, not EOF */
    if (fd < 0 || enroll(handoff)) fallback(0);
    int kq = kqueue();
    if (kq < 0 || watch_beacon(kq) || arm(kq, fd, bp)) fallback(0);
    pid_t sess = getppid();  /* the session: its exit ends this wait with no wake */
    struct kevent se;
    EV_SET(&se, sess, EVFILT_PROC, EV_ADD | EV_ONESHOT, NOTE_EXIT, 0, NULL);
    if (sess <= 1 || kevent(kq, &se, 1, NULL, 0, NULL)) {
        if (sess <= 1 || errno == ESRCH) { unlink(fifo); unlink(reg); return 0; }  /* it has ended already */
        fallback(0);
    }
    for (;;) {
        struct kevent got;
        int r = kevent(kq, NULL, 0, &got, 1, NULL);  /* no timer (esxr/bob#75) */
        if (getppid() != sess) { unlink(fifo); unlink(reg); return 0; }  /* the session ended */
        if (r <= 0) continue;  /* a signal (EINTR) */
        if (got.filter == EVFILT_READ) {
            char c;
            if (read(fd, &c, 1) == 1) {
                if (c == 'W') {
                    int mf = open(msg, O_RDONLY);
                    char buf[8192];
                    if (mf >= 0) { while ((n = read(mf, buf, sizeof buf)) > 0) (void)!write(2, buf, (size_t)n); close(mf); }
                    unlink(msg); unlink(fifo); unlink(reg);
                    return 2;
                }
                if (c == 'B') { unlink(fifo); unlink(reg); return 0; }
            }
            continue;
        }
        if (got.filter == EVFILT_PROC && (pid_t)got.ident == sess) { unlink(fifo); unlink(reg); return 0; }  /* the session ended */
        /* .beacon written again by the same beacon (its waiter's start again after a fault, an exec): watch the new file */
        if (got.filter == EVFILT_VNODE && watch_beacon(kq) == 0 && beacon_pid() == bp) continue;
        /* the beacon's exit, or .beacon gone or naming another: wait up to 5 s for a live one, then the Python hook */
        for (int tries = 0;; tries++) {
            long np = watch_beacon(kq) ? 0 : beacon_pid();
            for (int i = 0; i < 10 && np <= 0; i++) { usleep(500000); np = watch_beacon(kq) ? 0 : beacon_pid(); }
            if (np <= 0) fallback(1);
            if (np == bp) break;
            if (arm(kq, fd, np) == 0) {  /* a new beacon: watch it, and register again (stopfail already ran) */
                bp = np;
                if (access(reg, F_OK) != 0) enroll(1);
                break;
            }
            if (errno != ESRCH || tries >= 10) fallback(1);  /* ESRCH: that one ended too; look again */
        }
    }
}
