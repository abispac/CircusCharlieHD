#!/bin/sh
# Regraba los seis clips de demostracion del arranque con el arte actual.
# Uso: cd al repo y luego: sh tools/record_attract.sh [eventos...]
# Sin argumentos graba los eventos 1 a 6 (cada uno juega solo hasta que Charlie cae).
cd "$(dirname "$0")/.." || exit 1
events="${*:-1 2 3 4 5 6}"
for n in $events; do
  echo "Grabando evento $n ..."
  rm -rf "assets/attract/stage$n.new"
  ./build/circus_charlie_hd --event "$n" --record "assets/attract/stage$n.new" || exit 1
  rm -rf "assets/attract/stage$n"
  mv "assets/attract/stage$n.new" "assets/attract/stage$n"
done
echo "Listo. Ahora: cmake --build build"
