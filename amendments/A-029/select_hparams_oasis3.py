#!/usr/bin/env python
"""select_hparams_oasis3.py v2 -- amendement A-029.

Lit UNIQUEMENT des listes valid_* (aucun test_*). APS_mode force a False.
Regle primaire : AUROC poolee (ID-positif sur conf) valid_oasis3.txt vs valid_oasis3_near.txt.
Egalite : premiere configuration de la grille dont l'AUROC >= max - TOL (TOL = 1e-12).
Sensibilites : (1) moyenne non ponderee atlas/brats/ct ; (2) --exclude-ids (25 patients BraTS,
masque par ligne sur la validation BraTS) ; (3) --diagnostic-far (choix qu'aurait fait
valid_oasis3_far.txt, jamais utilise pour la selection).
"""
import argparse, hashlib, importlib, itertools, json, os, re, subprocess, sys, time

TOL = 1e-12
LISTS = {"id": "valid_oasis3.txt", "atlas": "valid_oasis3_atlas_near.txt",
         "brats": "valid_oasis3_brats_near.txt", "ct": "valid_oasis3_ct_near.txt"}
UNION, FAR = "valid_oasis3_near.txt", "valid_oasis3_far.txt"
EXPECTED = {"id": 177, "atlas": 44, "brats": 126, "ct": 147, "near": 317, "far": 12}
BRATS_RE = re.compile(r"BraTS-GLI-\d{5}")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_lines(path):
    with open(path) as f:
        return [l.rstrip("\n") for l in f if l.strip()]


def check_lists(list_dir):
    info = {}
    files = dict(LISTS); files["far"] = FAR
    for k, fn in files.items():
        if not fn.startswith("valid_"):
            sys.exit("ECHEC: seuls les fichiers valid_* sont autorises")
        p = os.path.join(list_dir, fn)
        info[k] = {"file": fn, "n": len(read_lines(p)), "sha256": sha(p)}
    pu = os.path.join(list_dir, UNION)
    ul = read_lines(pu)
    parts = sorted(set(sum((read_lines(os.path.join(list_dir, LISTS[k])) for k in ("atlas", "brats", "ct")), [])))
    info["near"] = {"file": UNION, "n": len(ul), "sha256": sha(pu), "equals_union": sorted(set(ul)) == parts}
    for k, n in EXPECTED.items():
        if info[k]["n"] != n:
            sys.exit(f"ECHEC: {info[k]['file']} a {info[k]['n']} lignes, attendu {n}")
    if not info["near"]["equals_union"]:
        sys.exit("ECHEC: valid_oasis3_near.txt differe de l'union des trois fichiers")
    return info


def load_exclude_ids(path, expected_sha=None):
    h = sha(path)
    if expected_sha and h != expected_sha:
        sys.exit(f"ECHEC: SHA-256 du fichier d'identifiants {h} != attendu {expected_sha}")
    ids = [l.strip() for l in read_lines(path) if not l.lstrip().startswith("#")]
    if len(ids) != 25 or len(set(ids)) != 25 or not all(re.fullmatch(BRATS_RE.pattern, i) for i in ids):
        sys.exit("ECHEC: --exclude-ids doit contenir exactement 25 identifiants BraTS-GLI-\\d{5} distincts")
    return set(ids), h


def exclusion_mask(lines, ids):
    keep = []
    for l in lines:
        m = BRATS_RE.search(l)
        keep.append(not (m and m.group(0) in ids))
    return keep


def pick(rows, key, tol=TOL):
    vals = [r[key] for r in rows if r[key] == r[key]]
    if not vals:
        sys.exit(f"ECHEC: aucune AUROC finie pour {key}")
    m = max(vals)
    for r in rows:
        if r[key] == r[key] and r[key] >= m - tol:
            return r


def selftest():
    rows = [{"k": 0.70}, {"k": 0.80 - 5e-13}, {"k": 0.80}, {"k": float("nan")}, {"k": 0.80}]
    assert pick(rows, "k") is rows[1]
    assert pick([{"k": float("nan")}, {"k": 0.5}], "k")["k"] == 0.5
    ls = ["x/BraTS-GLI-00001-000/a.nii 0", "x/BraTS-GLI-00002-000/b.nii 0", "x/BraTS-GLI-00001-001/c.nii 0"]
    assert exclusion_mask(ls, {"BraTS-GLI-00001"}) == [False, True, False]
    print("selftest OK")


def git_rev(p):
    try:
        return subprocess.check_output(["git", "-C", p, "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-dir"); ap.add_argument("--out", default="selection_oasis3.json")
    ap.add_argument("--dry", action="store_true"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--data-root"); ap.add_argument("--config-root", default=None)
    ap.add_argument("--net-factory"); ap.add_argument("--postprocessor", default="sdisc")
    ap.add_argument("--num-classes", type=int); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--allow-other-seed", action="store_true")
    ap.add_argument("--batch-size", type=int, default=32); ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--repo", default="."); ap.add_argument("--force", action="store_true")
    ap.add_argument("--exclude-ids"); ap.add_argument("--exclude-ids-sha256")
    ap.add_argument("--diagnostic-far", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.list_dir:
        sys.exit("--list-dir requis")
    lists = check_lists(args.list_dir)
    print("Listes OK :", {k: v["n"] for k, v in lists.items()})
    excl, excl_sha = (None, None)
    if args.exclude_ids:
        excl, excl_sha = load_exclude_ids(args.exclude_ids, args.exclude_ids_sha256)
        print("Identifiants exclus OK :", len(excl), excl_sha)
    if args.dry:
        return
    if args.seed != 0 and not args.allow_other_seed:
        sys.exit("ECHEC: la selection finale est figee sur la graine 0")
    if os.path.exists(args.out) and not args.force:
        sys.exit(f"{args.out} existe : selection figee (--force pour ecraser)")
    for a in ("data_root", "net_factory", "num_classes"):
        if getattr(args, a) is None:
            sys.exit(f"--{a.replace('_', '-')} requis hors --dry")

    import numpy as np
    from torch.utils.data import DataLoader
    from openood.evaluation_api import Evaluator
    from openood.evaluation_api.datasets import ImglistDataset
    from openood.evaluators.metrics import compute_all_metrics

    mod, fn = args.net_factory.split(":")
    net = getattr(importlib.import_module(mod), fn)()
    try:
        ev = Evaluator(net, id_name="oasis3", data_root=args.data_root, config_root=args.config_root,
                       postprocessor_name=args.postprocessor, batch_size=args.batch_size,
                       shuffle=False, num_workers=args.num_workers, seed=args.seed)
    except TypeError as e:
        sys.exit("ECHEC: signature d'Evaluator incompatible (seed ?) : " + str(e))
    pp = ev.postprocessor
    pp.APS_mode = False
    pp.hyperparam_search_done = True
    assert pp.seed == args.seed, "la graine du postprocesseur differe de --seed"
    pre = ev.preprocessor

    def mk(fname):
        ds = ImglistDataset(name="sel_" + fname, imglist_pth=os.path.join(args.data_root, "benchmark_imglist/oasis3/" + fname),
                            data_dir=os.path.join(args.data_root, "oasis/"), num_classes=args.num_classes,
                            preprocessor=pre, data_aux_preprocessor=pre)
        return DataLoader(ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    files = dict(LISTS)
    if args.diagnostic_far:
        files["far"] = FAR
    loaders = {k: mk(f) for k, f in files.items()}
    brats_lines = read_lines(os.path.join(args.list_dir, LISTS["brats"]))
    keep = exclusion_mask(brats_lines, excl) if excl else None
    if keep is not None:
        print("BraTS validation : lignes exclues =", keep.count(False))

    names = list(pp.args_dict.keys())
    grid = list(itertools.product(*[pp.args_dict[n] for n in names]))
    print("Grille :", names, len(grid))

    def au(id_out, oods):
        ps, cs, gs = [id_out[0]], [id_out[1]], [id_out[2]]
        for op, oc, og in oods:
            ps.append(op); cs.append(oc); gs.append(-1 * np.ones_like(og))
        return float(compute_all_metrics(np.concatenate(cs), np.concatenate(gs), np.concatenate(ps))[1])

    def sub(o, m):
        m = np.asarray(m, bool)
        return (o[0][m], o[1][m], o[2][m])

    rows = []
    for i, hp in enumerate(grid):
        pp.set_hyperparam(list(hp))
        out = {k: pp.inference(ev.net, l) for k, l in loaders.items()}
        if len(out["brats"][1]) != len(brats_lines):
            sys.exit("ECHEC: nombre de scores BraTS != nombre de lignes de la liste")
        r = {"index": i, "hyperparam": dict(zip(names, [x if isinstance(x, (int, float, str)) else float(x) for x in hp]))}
        o3 = [out["atlas"], out["brats"], out["ct"]]
        r["auroc_pooled"] = au(out["id"], o3)
        for k in ("atlas", "brats", "ct"):
            r["auroc_" + k] = au(out["id"], [out[k]])
        r["auroc_macro"] = float(np.mean([r["auroc_atlas"], r["auroc_brats"], r["auroc_ct"]]))
        if keep is not None:
            bx = sub(out["brats"], keep)
            r["auroc_brats_excl"] = au(out["id"], [bx])
            r["auroc_pooled_excl"] = au(out["id"], [out["atlas"], bx, out["ct"]])
            r["auroc_macro_excl"] = float(np.mean([r["auroc_atlas"], r["auroc_brats_excl"], r["auroc_ct"]]))
        if "far" in out:
            r["auroc_far_diag"] = au(out["id"], [out["far"]])
        rows.append(r)
        print(i, r["hyperparam"], round(r["auroc_pooled"], 4))

    res = {"amendment": "A-029", "script_version": "v2", "script_sha256": sha(os.path.abspath(__file__)),
           "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "repo_rev": git_rev(args.repo),
           "postprocessor": args.postprocessor, "seed": args.seed, "tol": TOL, "lists": lists,
           "exclude_ids_sha256": excl_sha, "names": names, "n_configs": len(rows),
           "selected_primary_pooled": pick(rows, "auroc_pooled"),
           "sens1_macro": pick(rows, "auroc_macro")}
    if keep is not None:
        res["sens2_pooled_excl"] = pick(rows, "auroc_pooled_excl")
        res["sens2_macro_excl"] = pick(rows, "auroc_macro_excl")
    if args.diagnostic_far:
        res["sens3_far_diagnostic_only"] = pick(rows, "auroc_far_diag")
    res["all"] = rows
    with open(args.out, "w") as f:
        json.dump(res, f, indent=2)
    print("Primaire :", res["selected_primary_pooled"]["hyperparam"], "| sha256", sha(args.out))


if __name__ == "__main__":
    main()
