#!/usr/bin/env bash
# W8BDCR APK Agent — installer (Termux / Linux)
# Installs the Python dependency, then links the `w8apk` command.
set -e
cd "$(dirname "$0")"

echo "== W8BDCR APK Agent — install =="

# Self-update (fix #2, 2026-11-26): the 2026-11-24 phone failure was the
# OLD installer re-run 3 minutes after the fix was pushed — the phone had
# never done `git pull`, so it installed the old way again. Re-running
# install.sh now pulls the latest code first, so a stale copy can never
# install the old way again. Best effort: no git / no network / local
# edits must never block the install.
# NOTE: bash reads this file while running it, so after a pull we must
# re-exec the NEW file instead of continuing with the old one in memory.
if [ -z "${W8APK_SELF_UPDATED:-}" ] && [ -d .git ] && command -v git >/dev/null 2>&1; then
  echo "[0/3] আপডেট চেক করছি (git pull)..."
  BEFORE=$(git rev-parse HEAD 2>/dev/null || echo none)
  git pull --ff-only >/dev/null 2>&1 || echo "  (git pull হয়নি — এই কপি দিয়েই চলছে, নেট/লোকাল এডিট চেক করুন)"
  AFTER=$(git rev-parse HEAD 2>/dev/null || echo none)
  if [ "$BEFORE" != "$AFTER" ]; then
    echo "  নতুন ভার্সন এসেছে — নতুন installer দিয়ে আবার শুরু করছি..."
    W8APK_SELF_UPDATED=1 exec "${BASH:-bash}" "$0" "$@"
  fi
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 পাওয়া যায়নি — Termux হলে চালান: pkg install python -y"
  exit 1
fi

echo "[1/3] Installing dependencies (needs internet, a few minutes)..."

# Termux: pip CANNOT build cryptography/lxml here — the Rust/maturin build
# fails, and PyPI builds don't run on Android at all. Use Termux's own
# prebuilt packages instead, and a venv that can see them. Never
# `pip install cryptography` on Termux — it shadows the working system build.
is_termux=false
case "${PREFIX:-}" in
  *com.termux*) is_termux=true ;;
esac

if $is_termux; then
  echo "[Termux] python-cryptography + python-lxml pkg থেকে নিচ্ছি..."
  pkg update -y
  pkg install -y python-cryptography python-lxml
  rm -rf .venv
  python3 -m venv --system-site-packages .venv
  # Fail fast (fix #2): androguard needs cryptography, so if the system
  # packages are NOT visible inside the venv, pip would silently try to
  # BUILD cryptography from source and die on maturin 10 minutes later.
  # Check now, abort with a clear message instead.
  if ! .venv/bin/python -c "import cryptography, lxml" 2>/dev/null; then
    echo "ERROR: venv থেকে cryptography/lxml পাওয়া যাচ্ছে না।"
    echo "Termux-এ চালান: pkg install python-cryptography python-lxml"
    echo "তারপর ./install.sh আবার চালান।"
    exit 1
  fi
  # Never-build guard: even if pip thinks it needs cryptography/lxml, it
  # must NEVER build them from source here — prebuilt wheel or nothing.
  .venv/bin/pip install --only-binary=cryptography,lxml -r requirements.txt
elif ! pip install -r requirements.txt 2>/dev/null; then
  # Regular Linux (PEP 668): fall back to a venv.
  echo "Direct pip failed — installing into a virtualenv instead..."
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

chmod +x w8apk

BIN_DIR="${PREFIX:-/usr/local}/bin"
if [ -d "$BIN_DIR" ]; then
  ln -sf "$PWD/w8apk" "$BIN_DIR/w8apk"
  echo "[2/3] Linked: $BIN_DIR/w8apk"
else
  echo "[2/3] $BIN_DIR নেই — w8apk চালাতে এই ফোল্ডার থেকে চালান: ./w8apk"
fi

echo "[3/3] Testing..."
./w8apk --version

echo ""
echo "Done! ব্যবহার:"
echo "  w8apk audit app.apk -o report.md"
echo "  w8apk audit app.apk --no-ai -o report.md"
echo ""
echo "শুধু নিজের বা লিখিত অনুমতি পাওয়া APK অডিট করুন।"
