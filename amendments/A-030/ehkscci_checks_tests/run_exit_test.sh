#!/bin/sh
# Verifie le code de sortie de ehkscci_checks_v3.py : 0 si all_pass, 4 sinon (echec force par un seuil impossible). Usage : sh run_exit_test.sh /chemin/ehkscci_checks_v3.py
S="${1:-ehkscci_checks_v3.py}"; T="$(mktemp -d)"; F=0
ok(){ if [ "$1" = "$2" ]; then echo "PASS $3"; else echo "FAIL $3 (obtenu $1, attendu $2)"; F=1; fi; }
cp "$S" "$T/ok.py"; (cd "$T" && python ok.py >/dev/null 2>&1); ok $? 0 "E1 all_pass vrai : code 0"
sed 's/ratio2\[-1\] > 0.98/ratio2[-1] > 1.5/' "$S" > "$T/bad.py"; (cd "$T" && python bad.py >/dev/null 2>&1); ok $? 4 "E2 echec force : code 4"
rm -rf "$T"; exit $F
