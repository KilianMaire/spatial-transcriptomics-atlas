#!/bin/zsh
# Reprend chaque morceau (plages de ranges.txt) jusqu'à sa taille exacte, puis assemble seulement si tout est complet.
cd "$1"; U="$2"
part() { local i=$1 a=$2 b=$3 want=$(( $3 - $2 + 1 ))
  for try in {1..30}; do
    local have=$(stat -f %z p$i 2>/dev/null || echo 0)
    [ $have -ge $want ] && return 0
    curl -sS -f --max-time 900 --speed-limit 20000 --speed-time 60 -r $((a+have))-$b $U >> p$i
  done; return 1; }
while read i a b; do part $i $a $b & done < ranges.txt; wait
while read i a b; do [ $(stat -f %z p$i) -eq $(( b - a + 1 )) ] || { echo "INCOMPLET p$i"; exit 1; }; done < ranges.txt
echo PARTS_OK
