#!/bin/sh
# Usage: sh tools/restore.sh            -> lists backups
#        sh tools/restore.sh <file.tar.gz> -> restores it over the project
cd "$(dirname "$0")/.." || exit 1
if [ -z "$1" ]; then ls -1t _backups/*.tar.gz 2>/dev/null || echo "No backups yet."; exit 0; fi
printf 'Restore %s over the current files? [y/N] ' "$1"; read ans
[ "$ans" = "y" ] || { echo Cancelled; exit 1; }
tar -xzf "$1" && echo "Restored from $1"
