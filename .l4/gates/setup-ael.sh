#!/bin/sh
# Setup gate (gates.setup in .l4/config.yaml): AEL, the import-boundary checker that the lint gate
# .l4/gates/lint-ael.sh runs against .ael/ (phase 1 trial, started 2026-12-15). The release is pinned by version and
# by the SHA-256 that its SHA256SUMS lists, and goes to .l4-out/bin (git ignores .l4-out/), like the Go tools of
# setup-go.sh. Only the setup gate has the network.
#
# This gate never fails: an outage of the release host must not stop every unit. A failed download, a checksum that
# does not match or an unknown platform prints a warning and installs nothing; the lint gate then warns that it did
# not check.
VERSION=v0.3.0-rc.1
R=$PWD
BIN="$R/.l4-out/bin"
warn() {
  echo "setup-ael: WARNING: $*; AEL is not installed, so the lint-ael gate will not check" >&2
  exit 0
}
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) T=ael-x86_64-unknown-linux-gnu.tar.gz; SUM=5e0746697b2e8adefebc3acab9fb73119385a948efc8c27b444a9c4930c72581 ;;
  Linux-aarch64|Linux-arm64) T=ael-aarch64-unknown-linux-gnu.tar.gz; SUM=8fc3cdc41c7d735a1546961eec83724fe8af9d2a5a06c02a73f2bf53c268a64b ;;
  *) warn "no pinned AEL build for $(uname -s)-$(uname -m)" ;;
esac
if [ -x "$BIN/ael" ] && [ "$("$BIN/ael" --version 2>/dev/null)" = "ael ${VERSION#v}" ]; then
  exit 0
fi
W=$(mktemp -d) || warn "no temporary folder"
trap 'rm -rf "$W"' EXIT
curl -fsSL --connect-timeout 20 --max-time 180 --retry 2 -o "$W/$T" \
  "https://github.com/0xff-ai/ael/releases/download/$VERSION/$T" || warn "the download of $T failed"
echo "$SUM  $W/$T" | sha256sum -c - >/dev/null 2>&1 || warn "the SHA-256 of $T is not the pinned one"
tar -xzf "$W/$T" -C "$W" ael || warn "$T does not unpack"
mkdir -p "$BIN" && install -m 0755 "$W/ael" "$BIN/ael" || warn "it cannot be installed into $BIN"
"$BIN/ael" --version
