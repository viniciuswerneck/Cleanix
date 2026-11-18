#!/bin/sh
set -eu
src="$1"
dst="$2"
mkdir -p "$(dirname "$dst")"
sed -e 's|^Exec=.*|Exec=cleanix|' -e '/^Path=/d' "$src" > "$dst"
chmod 644 "$dst"
