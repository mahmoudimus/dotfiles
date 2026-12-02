#!/usr/bin/env bash
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

# Syntax-check the shell entry points.
bash -n "$ROOT/install"
bash -n "$ROOT/bootstrap"

# No private keys may be tracked.
if git -C "$ROOT" ls-files | grep -E '(^|/)id_(rsa|ed25519)$'; then
  fail "private key tracked in git"
fi

# Stow the Linux package into an isolated HOME and verify the links.
export HOME="$TMP/home"
mkdir -p "$HOME"
git -C "$ROOT" archive HEAD | tar -x -C "$TMP"
stow -R --dir="$TMP" --target="$HOME" linux

[ -L "$HOME/.ssh" ] || fail "~/.ssh is not a symlink"
[ -f "$HOME/.ssh/config" ] || fail "~/.ssh/config missing"
[ -f "$HOME/.ssh/authorized_keys" ] || fail "~/.ssh/authorized_keys missing"
grep -q "StrictHostKeyChecking accept-new" "$HOME/.ssh/config" || fail "missing accept-new"
grep -q "Host github.com" "$HOME/.ssh/config" || fail "missing github.com host"
[ -s "$HOME/.ssh/authorized_keys" ] || fail "authorized_keys is empty"

# The install script must reject unknown package groups.
if "$ROOT/install" nonsense >/dev/null 2>&1; then
  fail "install accepted an invalid package group"
fi

echo "PASS"
