#!/bin/sh
# Regraba los clips de demostracion con el arte actual: 10 segundos por stage, con audio.
# Juega tu mismo cada stage; la grabacion termina a los 10 s (o si Charlie cae antes).
# Uso: cd al repo y luego: sh tools/record_attract.sh [eventos...]
cd "$(dirname "$0")/.." || exit 1
events="${*:-1 2 3 4 5 6}"
secs="${ATTRACT_SECONDS:-10}"
for n in $events; do
  echo "Evento $n: juega cuando diga YA, grabo $secs segundos ..."
  rm -rf "assets/attract/stage$n.new"
  if [ "$(uname)" = "Darwin" ]; then
    (sleep 1; osascript -e 'tell application "System Events" to set frontmost of first process whose name is "circus_charlie_hd" to true' >/dev/null 2>&1) &
  fi
  ./build/circus_charlie_hd --event "$n" --record "assets/attract/stage$n.new" --record-seconds "$secs" || exit 1
  rm -rf "assets/attract/stage$n"
  mv "assets/attract/stage$n.new" "assets/attract/stage$n"
done
echo "Listo. Ahora: cmake --build build"
