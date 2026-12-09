#!/usr/bin/env bash
# Commit de reference reproductible (pre-declaration OpenMIBOOD).
# Usage : placer les 4 scripts dans un dossier VIDE, puis : bash commit_reference.sh
FILES="count_clusters.py ehkscci_checks.py power_sim_dauroc.py sdisc_dryrun.py"
EXPECTED=7d110284ebecbf2e4bb6ccbc67c1e924a7f6ab0f
for f in $FILES; do [ -f "$f" ] || { echo "MANQUANT : $f (copier les 4 scripts dans $(pwd))"; exit 1; }; done
[ -e .git ] && { echo ".git existe deja : utiliser un dossier vide"; exit 3; }
cat > SHA256SUMS <<'EOF'
4f3c714c07a047c7e4d4634a99bc754daeaafec978e0d362c4f4bb116ad4b821  count_clusters.py
269cdac47def60822ef9a3fa2cd808ffe579c202c880cecd08e1e5657f0310ce  ehkscci_checks.py
3e5310b6b30b03b7bebfa71f1ac8a0320ea0d55be84f23c9cc3e33ad178d56e2  power_sim_dauroc.py
e3b27660ab248f1b39df9e6bb4e78fd1c64e75d80051e9a7e875d4eb4370fbff  sdisc_dryrun.py
EOF
sha256sum -c SHA256SUMS || { echo "ECART D'EMPREINTE : les octets des scripts different ; le hash de commit ne coincidera pas"; exit 2; }
printf '%s\n' "Pre-declaration OpenMIBOOD : scripts d'archivage (couplages C3 et C8)" "" "- ehkscci_checks.py (v2, avec rho(B))" "- sdisc_dryrun.py (v2.1)" "- power_sim_dauroc.py (v2)" "- count_clusters.py (v2 : detection des chevauchements et des lignes non appariees)" "Aucune donnee de test OpenMIBOOD utilisee." > msg.txt
git init -q -b main
git config core.filemode false; git config core.autocrlf false; git config commit.gpgsign false
git add $FILES
git update-index --chmod=-x $FILES
export GIT_AUTHOR_NAME="NOUR KAYAD Mohamed" GIT_AUTHOR_EMAIL="mnkr20232030@gmail.com" GIT_AUTHOR_DATE="2026-12-09T18:30:00+03:00"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL" GIT_COMMITTER_DATE="$GIT_AUTHOR_DATE"
git commit -q -F msg.txt
HASH=$(git rev-parse HEAD)
echo "Hash du commit : $HASH"
if [ "$HASH" = "$EXPECTED" ]; then echo "OK : identique au hash de reference"; else echo "DIFFERENT du hash de reference ($EXPECTED) : conserver le hash ci-dessus dans l'annexe B"; fi
