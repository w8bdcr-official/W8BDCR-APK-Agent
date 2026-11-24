#!/usr/bin/env bash
# W8BDCR APK Agent — installer (Termux / Linux)
# Installs the Python dependency, then links the `w8apk` command.
set -e
cd "$(dirname "$0")"

echo "== W8BDCR APK Agent — install =="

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
  .venv/bin/pip install -r requirements.txt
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
