#!/usr/bin/env python3
"""count_clusters.py v2 : compte les grappes (identifiants uniques) par fichier imglist d'OpenMIBOOD et detecte les chevauchements entre fichiers (fuite entre entrainement et test).
Non teste sur les fichiers reels d'OpenMIBOOD : verifier d'abord le format avec --show-sample 5, puis adapter --regex.
Exemple OASIS-3 (sujets) : python count_clusters.py data/benchmark_imglist --regex "OAS3\\d{4}"
Code de sortie 2 si des lignes ne correspondent pas a l'expression reguliere (sous-comptage possible)."""
import argparse, re, pathlib, hashlib, itertools, sys
ap = argparse.ArgumentParser()
ap.add_argument('root'); ap.add_argument('--regex', required=True)
ap.add_argument('--glob', default='*.txt'); ap.add_argument('--show-sample', type=int, default=0)
a = ap.parse_args()
root = pathlib.Path(a.root); rx = re.compile(a.regex); sets = {}; rows = []; unmatched_total = 0
for p in sorted(root.rglob(a.glob)):
    ids, n, nomatch, sample = set(), 0, 0, []
    for line in p.read_text(errors='ignore').splitlines():
        if not line.strip(): continue
        n += 1
        if len(sample) < a.show_sample: sample.append(line)
        m = rx.search(line)
        if m: ids.add(m.group(0))
        else: nomatch += 1
    name = str(p.relative_to(root)); sets[name] = ids; unmatched_total += nomatch
    rows.append((name, n, len(ids), nomatch))
    print(f'{name}\tlignes={n}\tgrappes_uniques={len(ids)}\tlignes_sans_correspondance={nomatch}')
    for s in sample: print('   exemple:', s)
overlaps = []
for (f1, s1), (f2, s2) in itertools.combinations(sorted(sets.items()), 2):
    inter = s1 & s2
    if inter:
        overlaps.append((f1, f2, len(inter)))
        print(f'CHEVAUCHEMENT\t{f1}\t{f2}\tgrappes_communes={len(inter)}\texemples={sorted(inter)[:3]}')
print('sha256 des comptages (chemins relatifs):', hashlib.sha256(repr((rows, overlaps)).encode()).hexdigest())
if unmatched_total:
    print(f'ATTENTION : {unmatched_total} ligne(s) sans correspondance : adapter --regex', file=sys.stderr); sys.exit(2)
