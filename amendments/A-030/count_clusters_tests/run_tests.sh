#!/bin/sh
# Tests de count_clusters_v3.py v3 sur lignes SYNTHETIQUES (non issues d'OpenMIBOOD). Usage : sh run_tests.sh /chemin/count_clusters_v3.py
S="${1:-count_clusters_v3.py}"; H="$(dirname "$0")"; D="$H/benchmark_imglist"; L="$H/benchmark_imglist_leaky"; F=0
ok(){ if [ "$1" = "$2" ]; then echo "PASS $3"; else echo "FAIL $3 (obtenu $1, attendu $2)"; F=1; fi; }
R='OAS3\d{4}|BraTS-GLI-\d{5}'
python "$S" "$D" --regex '.' --show-sample 2 >/dev/null; ok $? 0 "T1 apercu du format"
OUT=$(python "$S" "$D" --regex 'OAS3\d{4}' --glob '*_oasis3.txt'); ok $? 0 "T2 OASIS train/valid separes : code 0"
echo "$OUT" | grep -q CHEVAUCHEMENT; ok $? 1 "T2 aucune fuite OASIS-3 (jeu corrige)"
OUT=$(python "$S" "$L" --regex 'OAS3\d{4}' --glob '*_oasis3.txt'); echo "$OUT" | grep -q 'CHEVAUCHEMENT.*grappes_communes=1.*OAS30003'; ok $? 0 "T2b fuite OAS30003 detectee (temoin negatif)"
OUT=$(python "$S" "$D" --regex 'BraTS-GLI-\d{5}' --glob '*brats_near.txt'); echo "$OUT" | grep -q 'CHEVAUCHEMENT.*grappes_communes=1.*BraTS-GLI-00012'; ok $? 0 "T3 chevauchement BraTS documente detecte"
python "$S" "$D" --regex 'OAS3\d{4}' --glob 'bad_format.txt' >/dev/null 2>&1; ok $? 2 "T4 code 2 sur bad_format.txt (scan explicite)"
python "$S" "$D" --regex "$R" >/dev/null 2>&1; ok $? 2 "T4b scan complet sans --exclude : code 2"
OUT=$(python "$S" "$D" --regex "$R" --exclude bad_format.txt); ok $? 0 "T4c scan complet avec --exclude : code 0"
echo "$OUT" | grep -q 'IGNORE.bad_format.txt'; ok $? 0 "T4c fichier ignore liste (IGNORE)"
python "$S" "$L" --regex 'OAS3\d{4}' --glob '*_oasis3.txt' --fail-on-overlap >/dev/null 2>&1; ok $? 3 "T6 --fail-on-overlap : code 3 sur fuite OASIS-3 (jeu leaky)"
python "$S" "$D" --regex 'OAS3\d{4}' --glob '*_oasis3.txt' --fail-on-overlap >/dev/null 2>&1; ok $? 0 "T6b --fail-on-overlap : code 0 sur jeu corrige"
python "$S" "$D" --regex 'BraTS-GLI-\d{5}' --glob '*brats_near.txt' --fail-on-overlap >/dev/null 2>&1; ok $? 3 "T6c --fail-on-overlap : code 3 sur BraTS-GLI-00012"
python "$S" "$D" --regex 'OAS3\d{4}' --glob 'bad_format.txt' --fail-on-overlap >/dev/null 2>&1; ok $? 2 "T6d code 2 prioritaire"
grep -qx 'BraTS-GLI-00012' "$H/reference/brats_common25.txt"; ok $? 1 "T7 BraTS-GLI-00012 absent des 25 identifiants reels"
ok "$(wc -l < "$H/reference/brats_common25.txt" | tr -d ' ')" 25 "T7b brats_common25.txt : 25 identifiants"
ok "$(sha256sum "$H/reference/brats_common25.txt" | cut -d' ' -f1)" 9dac7246544ca696d9c34ed480a40b77fa603c6a1b9ed0228c975acc9cf62f8e "T7c empreinte de brats_common25.txt (A-029)"
A=$(python "$S" "$D" --regex "$R" --exclude bad_format.txt | tail -1); B=$(python "$S" "$D" --regex "$R" --exclude bad_format.txt | tail -1)
ok "$A" "$B" "T5 empreinte deterministe"
exit $F
