#!/bin/sh
# Snapshot the project (no build output, no .git, no backups) into _backups/.
cd "$(dirname "$0")/.." || exit 1
mkdir -p _backups
STAMP=$(date +%Y%m%d-%H%M%S)
OUT="_backups/cc-backup-$STAMP.tar.gz"
tar --exclude='./build' --exclude='./build-*' --exclude='./dist' --exclude='./.git' \
    --exclude='./_backups' --exclude='./_to_delete/build-dirs' \
    -czf "$OUT" . && echo "Backup saved: $OUT ($(du -h "$OUT" | cut -f1))"
