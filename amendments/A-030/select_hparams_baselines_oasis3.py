#!/usr/bin/env python
"""select_hparams_baselines_oasis3.py v1 -- amendement A-030.

Reutilise sans modification les fonctions verrouillees de A-029 (select_hparams_oasis3.py v2) :
check_lists, load_exclude_ids, exclusion_mask, pick, sha. Lit UNIQUEMENT des listes valid_*.
APS_mode force a False. Une selection par methode (MDSEns, ViM, Residual, MDS, KNN), grilles du
fichier JSON fige (ordre conserve). Regle, tolerance et sensibilites S1-S3 : identiques a A-029.
"""
import argparse, importlib.util, itertools, json, os, sys, time

METHODS = ["MDSEns", "ViM", "Residual", "MDS", "KNN"]
A029_SHA = "8447fa92b0925765fcc6858447e31ea4c64b47e358f93b927e1e8d9ffd361c46"


def load_a029(path):
    spec = importlib.util.spec_from_file_location("a029", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def load_grid(path, a):
    with open(path) as f:
        g = json.load(f, object_pairs_hook=lambda p: dict(p))
    if list(g.keys()) != METHODS:
        sys.exit("ECHEC: le fichier de grilles doit lister exactement " + ", ".join(METHODS) + " dans cet ordre")
    for k, v in g.items():
        if not isinstance(v, dict) or any(not isinstance(x, list) or not x for x in v.values()):
            sys.exit(f"ECHEC: grille invalide pour {k}")
    return g, a.sha(path)


def configs(spec):
    names = list(spec.keys())
    return names, (list(itertools.product(*[spec[n] for n in names])) if names else [()])


def selftest(a):
    g = {"A": {"p": [1, 2]}, "B": {}}
    assert configs(g["A"]) == (["p"], [(1,), (2,)])
    assert configs(g["B"]) == ([], [()])
    rows = [{"k": 0.7}, {"k": 0.8 - 5e-13}, {"k": 0.8}]
    assert a.pick(rows, "k") is rows[1]
    print("selftest OK")


def hashlib_sha(p):
    import hashlib
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-dir"); ap.add_argument("--grid-file"); ap.add_argument("--grid-sha256")
    ap.add_argument("--a029-script", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "A-029", "select_hparams_oasis3.py"))
    ap.add_argument("--out", default="selection_baselines_oasis3.json")
    ap.add_argument("--dry", action="store_true"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--data-root"); ap.add_argument("--config-root", default=None)
    ap.add_argument("--net-factory"); ap.add_argument("--num-classes", type=int)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--allow-other-seed", action="store_true")
    ap.add_argument("--batch-size", type=int, default=32); ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--repo", default="."); ap.add_argument("--force", action="store_true")
    ap.add_argument("--exclude-ids"); ap.add_argument("--exclude-ids-sha256")
    ap.add_argument("--diagnostic-far", action="store_true")
    args = ap.parse_args()

    a029 = os.path.abspath(args.a029_script)
    if not os.path.exists(a029):
        sys.exit("ECHEC: script A-029 introuvable : " + a029)
    h29 = hashlib_sha(a029)
    if h29 != A029_SHA:
        sys.exit(f"ECHEC: select_hparams_oasis3.py {h29} != verrouille {A029_SHA}")
    a = load_a029(a029)
    if args.selftest:
        return selftest(a)
    if not args.list_dir or not args.grid_file:
        sys.exit("--list-dir et --grid-file requis")
    grid, grid_sha = load_grid(args.grid_file, a)
    if args.grid_sha256 and grid_sha != args.grid_sha256:
        sys.exit(f"ECHEC: SHA-256 des grilles {grid_sha} != attendu {args.grid_sha256}")
    lists = a.check_lists(args.list_dir)
    print("Listes OK :", {k: v["n"] for k, v in lists.items()})
    print("Grilles OK :", {m: len(configs(s)[1]) for m, s in grid.items()}, grid_sha)
    excl, excl_sha = (None, None)
    if args.exclude_ids:
        excl, excl_sha = a.load_exclude_ids(args.exclude_ids, args.exclude_ids_sha256)
    if args.dry:
        return
    if args.seed != 0 and not args.allow_other_seed:
        sys.exit("ECHEC: la selection finale est figee sur la graine 0")
    if os.path.exists(args.out) and not args.force:
        sys.exit(f"{args.out} existe : selection figee (--force pour ecraser)")
    for k in ("data_root", "net_factory", "num_classes"):
        if getattr(args, k) is None:
            sys.exit(f"--{k.replace('_', '-')} requis hors --dry")

    import importlib
    import numpy as np
    from torch.utils.data import DataLoader
    from openood.evaluation_api import Evaluator
    from openood.evaluation_api.datasets import ImglistDataset
    from openood.evaluators.metrics import compute_all_metrics

    mod, fn = args.net_factory.split(":")
    net = getattr(importlib.import_module(mod), fn)()
    brats_lines = a.read_lines(os.path.join(args.list_dir, a.LISTS["brats"]))
    keep = a.exclusion_mask(brats_lines, excl) if excl else None
    files = dict(a.LISTS)
    if args.diagnostic_far:
        files["far"] = a.FAR

    def au(id_out, oods):
        ps, cs, gs = [id_out[0]], [id_out[1]], [id_out[2]]
        for op, oc, og in oods:
            ps.append(op); cs.append(oc); gs.append(-1 * np.ones_like(og))
        return float(compute_all_metrics(np.concatenate(cs), np.concatenate(gs), np.concatenate(ps))[1])

    def sub(o, m):
        m = np.asarray(m, bool)
        return (o[0][m], o[1][m], o[2][m])

    results = {}
    for method in METHODS:
        try:
            ev = Evaluator(net, id_name="oasis3", data_root=args.data_root, config_root=args.config_root,
                           postprocessor_name=method.lower() if method != "MDSEns" else "mds_ensemble",
                           batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers, seed=args.seed)
        except TypeError as e:
            sys.exit("ECHEC: signature d'Evaluator incompatible : " + str(e))
        pp = ev.postprocessor
        pp.APS_mode = False
        pp.hyperparam_search_done = True
        pre = ev.preprocessor

        def mk(fname):
            ds = ImglistDataset(name="sel_" + fname, imglist_pth=os.path.join(args.data_root, "benchmark_imglist/oasis3/" + fname),
                                data_dir=os.path.join(args.data_root, "oasis/"), num_classes=args.num_classes,
                                preprocessor=pre, data_aux_preprocessor=pre)
            return DataLoader(ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

        loaders = {k: mk(f) for k, f in files.items()}
        names, grid_m = configs(grid[method])
        declared = list(getattr(pp, "args_dict", {}).keys())
        if names != declared:
            sys.exit(f"ECHEC: {method} : parametres du fichier {names} != parametres de la methode {declared}")
        rows = []
        for i, hp in enumerate(grid_m):
            if names:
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
            print(method, i, r["hyperparam"], round(r["auroc_pooled"], 4))
        res = {"names": names, "n_configs": len(rows), "selected_primary_pooled": a.pick(rows, "auroc_pooled"),
               "sens1_macro": a.pick(rows, "auroc_macro")}
        if keep is not None:
            res["sens2_pooled_excl"] = a.pick(rows, "auroc_pooled_excl")
            res["sens2_macro_excl"] = a.pick(rows, "auroc_macro_excl")
        if args.diagnostic_far:
            res["sens3_far_diagnostic_only"] = a.pick(rows, "auroc_far_diag")
        res["all"] = rows
        results[method] = res

    cand = [{"method": m, "auroc_pooled": results[m]["selected_primary_pooled"]["auroc_pooled"]} for m in METHODS]
    best = a.pick(cand, "auroc_pooled")
    out = {"amendment": "A-030", "script_version": "v1", "script_sha256": a.sha(os.path.abspath(__file__)),
           "a029_script_sha256": h29, "grid_sha256": grid_sha, "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "repo_rev": a.git_rev(args.repo), "seed": args.seed, "tol": a.TOL, "lists": lists,
           "exclude_ids_sha256": excl_sha, "best_reference_method": best["method"], "methods": results}
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print("Meilleure methode de reference :", best["method"], "| sha256", a.sha(args.out))


if __name__ == "__main__":
    main()
