#!/bin/sh
set -eu

stage="$2.src"
mkdir -p "$stage"
cp "$1" "$stage/main.k1"
help=$(k1 --help 2>&1)
case "$help" in
    *--backend*) k1 build "$stage/main.k1" --backend llvm --optimize ;;
    # v2026.12.03 only has LLVM and predates the backend selector.
    *--emit-llvm*) k1 build "$stage/main.k1" --optimize ;;
    *) echo "k1 with LLVM required" >&2; exit 1 ;;
esac
cp "$stage/.k1-out/main" "$2"
