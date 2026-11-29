# Watchers and mail checks

A watcher runs for hours and is trusted when it says "nothing new". These rules make that silence mean something (Conference item I13, 20 Oct 2026). bob adds no send command: a send still goes through the session's own tools and the person's approval.

## Keep the seen file across restarts

Store the ids a watcher has already handled in a file, and load it on start. A watcher that re-seeds its baseline on restart drops every reply that landed while it was down. `~/Desktop/alpha/scripts/reply_watch.zsh` (Mac A only) runs as a 30-minute Monitor for Gmail and HeyReach replies and re-arms with no gap.

## Put a control row in every mail watch

Add one known old message per sender to the OR query. Count a read as failed unless every control row shows up, and exit on a new (date, thread) row. Without a control, a broken read looks the same as "no new mail". In Gmail's web UI, the date title has U+202F (narrow no-break space) before AM or PM, so a plain space won't match. The central wiki page `gmail-reply-check` has the details.

## Key a thread list on more than the thread id

A Gmail search lists threads, not messages, and a reply in an old thread keeps that thread's id. A watch whose seen set holds thread ids never fires on a reply to a mail you sent earlier, which is most replies. Key each row on the thread id plus its message count (or its last date), and skip a row whose last sender is the account itself, so your own sends don't fire it. On 21 Oct 2026 a 30-minute Alpha watch keyed on thread ids missed two cleaners' replies (14:23, 14:25) to 13:15 nudges; a hand search found them at 14:44. The list isn't ordered by latest activity either: a capped search over a long window (`newer_than:2d`, 60 threads) ran back to the evening before and still left out a thread with a reply 20 minutes old (Alpha, 21 Oct 14:59). Query a window short enough that every match fits under the cap (`newer_than:3h`), and keep the seen set on disk so a re-armed watch doesn't re-seed over a reply.

## Key only lines that have the row's shape

A watch that reads `search ... 2>&1` gets the script's stderr in the same stream, and a retry line ("stall 1 on threads/<id>: The read operation timed out; retrying") goes into the seen set and fires the watch like a new mail. Keep `2>&1` for the failure event, but before keying skip every line that lacks the row's shape: for `gmail_api.py search` rows, `printf '%s\n' "$l" | /usr/bin/grep -qE '^[0-9a-f]{16} [|] ' || continue`. Test the filter on one stall line and one real row before re-arming. On 21 Oct 2026 an Alpha watch keyed a stall line as row 125 (central note e6d23e2).

## Make a file watch print what it sees first

Keep a file watch's state in shell variables (`seen=$(find DIR -type f | sort)`, then `comm -13` against the next read), or write with `>|` and `command mv -f`. Monitor and Bash commands load this Mac's zsh profile, where noclobber is on and `mv`, `cp` and `rm` are `-i` aliases. Make the first line a control from the same read the loop uses: "watch ready: N files seen". A missing line, or 0 where files exist, means the watch is broken. On 21 Oct 2026 a door-inbox Monitor wrote `ls -R DIR > "$(mktemp)"` (0 bytes: mktemp had made the file) and `mv "$cur" "$seen"` (refused), stayed silent for 2.5 minutes, which read as "no reply yet", and left 78 empty temp files (wiki note "A Monitor or background watch on this Mac is blind").

A `tail -F` on a file other sessions commit (a shared `calls.log`) re-prints the whole file each time a commit or editor rewrites it in place, and every old line looks new. Drop dated lines at or before the newest time seen, print a `#` header only when it isn't in a copy taken at start, and diff a burst against `git show HEAD:<file>` before trusting it. On 27 Oct 2026 Multipeer Figma Frames' watch replayed calls.log 3 times at 03:47 and 03:50 with 0 lines lost (wiki raw note 09002f4f).

A watcher that calls bob needs the tab's env: start it from the tab. The same day Mac B's registry watcher ran bob with a stripped env and no `CMUX_SOCKET`; `bob roster` printed a traceback, and its JSON parse read "Expecting value: line 1 column 1 (char 0)", which looked like a broken roster while the door's `bob-roster` answered 77 reads in 10 minutes (wiki `note-remote-mac-locked-ready-watch`).

## Wait for a peer's commit by subject, not by HEAD

Every session commits in the shared repo, so a background loop that wakes on any new HEAD fires within a minute (21 Oct 2026: two other sessions' commits 41 s after arming). A filter on the peer's name alone still woke on a `coord:` board commit that only named the peer. Record HEAD when arming; every 30 s run `git log BASE..HEAD --format=%s`, drop subjects that start with `coord:` or your own proof prefix, and grep the rest for the tag the peer puts in its own subjects (`(Graph UX #4,`), not its work words: a struct name (`GraphHeader`) also turned up in another session's subject 6 minutes later (d420b3f). Check `gh release list -L 1` beside it for a release. Run it with `run_in_background` and end the turn: its exit re-invokes the session (central raw note 0040f65).

## Wait for a peer's report by its form at the start of the body

A watch that starts a one-way step (a release, a send, a spend) on a peer's report must match the report's fixed form at the start of the message body, from that sender, enqueued after the arming time. Never match the words anywhere in the text: peers quote the trigger when they say what comes next. On 23 Oct 2026 a watch on `bob arrival "checked 8d0de89"` fired at 02:42:42 on Bob: Site Copy's note '"checked 8d0de89" follows when all 6 pass', a promise of the report, and would have released an unchecked commit to getbob.sh. Read the transcript's `queue-operation` `enqueue` records, keep those whose content has `from-name="<peer>"`, take the body after the opening tag, and test it with `re.match(r'checked [0-9a-f]{7,40}\b', body)`. Before the step, read the matched message whole (central raw note dd0ab6b).

Anchor the pattern, but let it take every form the peer has really used. Before arming, list the peer's past reports from the enqueue records and test the pattern on each of them and on two decoys. Then, at each tick, check the watch's log against the peer's messages: a report with no log line is a missed fire. On 23 Oct 2026 Site Copy reported "Site Copy: I've checked e5952b6c (step 1082)" at 12:56:24. The `^checked` pattern skipped it, and the release started by hand at 14:44:47, 1 h 48 min late. The pattern became `(?:Site Copy: )?(?:I've |I have )?checked ([0-9a-f]{7,40})\b`, still matched at the start; the quoted '"checked 8d0de89" follows' and "Next: checked ..." still don't match (central note 2aeb5e6). Re-armed with it, the job caught "checked 80b28b08" (enqueued 18:39:45) and started the release at 18:39:57, 12 s later.

Before you open a picker, hand the step itself to a background job whose end is well past any likely answer. While the picker is open, the session reads no message, cron fire or background-job notice, so a watch that only reports a match wakes nobody. Make the job do the whole chain: match the body, run `bob arrival`, check the commit holds the last released one (`git merge-base --is-ancestor`), wait for any running release, mint the token into env and release. On 23 Oct 2026 Bob: Site Multipeer's picker was open from 04:34:40 to 11:12:25. Its report watch ended at 04:40:18, and Site Copy's "checked c371889" (04:48:42) and "checked e625a99" (08:09:29) waited 6 h 29 min and 3 h 9 min against a 60-minute release target (central note cd17734).

## Restart a watcher that mints a token

Run it in a loop: wait until the token call passes, run the watcher, sleep 120 s when it exits, and repeat until a fixed end time. On 20 Oct a DNS drop killed a Gmail-token watcher while the Mac was awake, and nothing restarted it.

When sessions share one token (one gcloud ADC config for several mail sessions), let one session renew it and tell the others before it starts: two renewals at once share the consent Chrome's port and profile copy. Say "I started the renewal at HH:MM; don't start a second one until I report done or failed", then report the result to the same sessions. A check script that reads mail can exit non-zero from the dead token alone, so read its output before logging that exit as a failed check. On 21 Oct 2026 both alpha Gmail configs failed ("Reauthentication failed") between a 16:13:28 send and a 16:14 census, where an exclusion check exited 3 for that reason; the headless renewal (`~/Desktop/alpha/scripts/gcloud_reauth.zsh`) finished in under 2 minutes with no focus, and Lambda held its two email nudges until the done report.

```bash
until [ "$(date +%s)" -ge "$END" ]; do
  until token_ok; do sleep 60; done
  ./watcher.sh; sleep 120
done
```

## Re-arm every watch after a session limit

During a session limit ("You've hit your session limit · resets 2am") each queued prompt still gets a turn, but the turn is one assistant record with `isApiErrorMessage` true and no tool call. A Monitor's expiry notice is one of those prompts, so the watch stays down after the limit lifts, and a cron fire looks taken in `bob fires` and in its user record while no work ran. When the limit lifts, re-arm each Monitor by hand, and redo the newest fire of each loop once (wiki raw note `cron-fires-during-a-session-limit-do-no-`). On 22 Oct 2026 Alpha: Housekeeping Haggle's limit replies ran from 00:41:02 to 01:01:03 AEST. They took the 00:41:55 reframe fire and the 00:51:49 mail-watch expiry. The session worked again at 01:11:52, 48 minutes before the stated reset, and the watch was re-armed at 01:12. A "usage limit has reset" prompt can also come with no limit before it: at 02:01:32 the same session got one 31 s after a finished tick, with no `isApiErrorMessage` record in the transcript and the watch still running. Before redoing a fire or re-arming, look for those records after the last real turn; with none, redo nothing.

## Swap a watcher onto a new build with no gap

1. Remove the old app copy, then copy the new one (`rm -rf X.app && /bin/cp -R <build>/X.app X.app`). The new inode leaves the running process its own file.
2. Wait for the old watcher's next log line.
3. Start the new watcher with `>>` on the same log.
4. Kill the old one before its next write. It opened the log with `>`, without O_APPEND, so a later write would land over the new lines.

A reader that keys on a reload counter breaks, because the counter restarts at 1. On 20 Oct 2026 the G3 watch moved to the 51eaf9e build with a 22 s longest gap, and its waiter ran on unchanged (wiki `note-watcher-swap-no-gap`).

## Send and book through the API, then read it back

Send mail and make calendar bookings through the Gmail and Calendar APIs, and read the result back as the proof: the sent message by id, the event by id. Each send or booking then leaves Gmail's or Calendar's own record, with no browser. `~/Desktop/kappa/sales/scripts/gmail_api_send.py` (Mac A only) replies in a thread with In-Reply-To, refuses a duplicate and reads the sent message back. `cal_api.py` beside it checks busy times, sends invites and keeps private HOLD events for offered slots.
