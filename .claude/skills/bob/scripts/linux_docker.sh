#!/bin/bash
# Headless Linux check of a bob checkout in Docker on this Mac (Bob: Slack, 18 Nov 2026; done twice by hand first).
#   scripts/linux_docker.sh CHECKOUT OUT_DIR [STEPS]
# Builds bob-lite.tar.gz from CHECKOUT as helper/build.sh lays it out (bob stamped, bob-host.sh, the /bob skill and
# command, create-goal), a GitHub API answer with its sha256, and CHECKOUT's site/public/lite.txt with its two URLs
# changed to file:///rel/... ones. Then, in an ubuntu:24.04 image with python3, curl, git and a user grace (no cmux, no
# GUI), it runs the real lite script twice: on a bare box (doctor fails on no Claude Code, rightly), and after Claude
# Code's own installer (the hooks and skills land; doctor exits 0), each followed by `bob --version` and `bob doctor`. STEPS: more shell lines for the second container (CHECKOUT is /src,
# read-only). The log goes to OUT_DIR/linux.log and stdout.
# This Mac's rules (Bob: Issues): run it only through the parallel lane,
#   bash ~/Library/Caches/bob-release-rc53.noindex/par/start.sh NAME bash scripts/linux_docker.sh ...
# Docker starts with `open -g -a Docker` (never in front); the front app is logged before and after; Docker quits at the
# end. Keep OUT_DIR under ~/Library/Caches/<name>.noindex, not /tmp.
set -u
W=$(cd "${1:?checkout}" && pwd); O=${2:?out dir}; steps=${3:-true}
mkdir -p "$O"; exec > >(tee "$O/linux.log") 2>&1
front() { lsappinfo info -only name "$(lsappinfo front)" 2>&1; }
echo "== linux_docker start $(date '+%F %T %Z') checkout $W ($(git -C "$W" rev-parse --short HEAD))"
R=$O/rel; rm -rf "$R" && mkdir -p "$R/work/bob-lite/claude/skills" "$R/work/bob-lite/claude/commands" "$O/img"
L=$R/work/bob-lite; build=$(git -C "$W" rev-parse --short HEAD)+wt
install -m 755 "$W/bin/bob" "$W/helper/bob-host.sh" "$L/"
sed -i '' "s/^BOB_STAMP = None /BOB_STAMP = {'build': '$build', 'built': '$(date -u +%F)'}  /" "$L/bob"
rsync -aL --exclude __pycache__ --exclude .DS_Store "$W/.claude/skills/bob/" "$L/claude/skills/bob/"
install -m 644 "$W/.claude/commands/bob.md" "$L/claude/commands/bob.md"
rsync -a --exclude __pycache__ --exclude .DS_Store "$W/goal/create-goal/" "$L/claude/skills/create-goal/"
python3 "$W/helper/skill-clean.py" "$L/claude" >/dev/null
COPYFILE_DISABLE=1 tar --no-xattrs --no-mac-metadata -czf "$R/bob-lite.tar.gz" -C "$R/work" bob-lite
sha=$(shasum -a 256 "$R/bob-lite.tar.gz" | cut -d' ' -f1)
printf '{"assets":[{"name":"bob-lite.tar.gz","digest":"sha256:%s"}]}\n' "$sha" > "$R/api.json"
sed -e "s#^rel=.*#rel=file:///rel/bob-lite.tar.gz#" -e "s#^api=.*#api=file:///rel/api.json#" "$W/site/public/lite.txt" > "$R/lite.sh"
echo "bundle sha256 $sha, build $build"
cat > "$O/img/Dockerfile" <<'EOF'
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends curl ca-certificates python3 git && rm -rf /var/lib/apt/lists/*
RUN useradd -m -s /bin/bash grace
USER grace
WORKDIR /home/grace
EOF
echo "front before: $(front)"
# Each docker call gets a 10 s alarm: on 18 Nov a Docker app left running with its VM down made `docker info` hang for
# minutes. A daemon that doesn't answer means: quit Docker, wait for com.docker.backend to end, start it again.
dk() { perl -e 'alarm shift; exec @ARGV' 10 docker "$@"; }
if ! dk version >/dev/null 2>&1; then
  osascript -e 'quit app "Docker"'; for _ in $(seq 1 30); do pgrep -f com.docker.backend >/dev/null || break; sleep 2; done
  open -g -a Docker
fi
for _ in $(seq 1 30); do dk version >/dev/null 2>&1 && break; sleep 3; done
echo "docker: $(dk version --format '{{.Server.Version}}' 2>&1); front with docker up: $(front)"
docker build -q -t bob-linux-check "$O/img" >/dev/null || { echo "image build failed"; osascript -e 'quit app "Docker"'; exit 1; }
echo "== A: no ~/.claude"
docker run --rm -v "$R:/rel:ro" bob-linux-check bash -c '
  echo "cmux: $(command -v cmux || echo none) DISPLAY=${DISPLAY:-unset}"; sh /rel/lite.sh; echo "install exit $?"
  export PATH=$HOME/.local/bin:$PATH; bob --version; echo "version exit $?"; bob doctor; echo "doctor exit $?"'
echo "== B: Claude Code first (its own installer), then bob, then STEPS"
docker run --rm -v "$R:/rel:ro" -v "$W:/src:ro" bob-linux-check bash -c '
  curl -fsSL https://claude.ai/install.sh | bash >/tmp/ci.log 2>&1; echo "claude install exit $?"
  sh /rel/lite.sh; echo "install exit $?"; export PATH=$HOME/.local/bin:$PATH; claude --version
  ls ~/.claude/skills; bob --version; bob doctor; echo "doctor exit $?"
  '"$steps"
echo "front at end: $(front)"
osascript -e 'quit app "Docker"'; echo "== linux_docker end $(date '+%F %T %Z')"
