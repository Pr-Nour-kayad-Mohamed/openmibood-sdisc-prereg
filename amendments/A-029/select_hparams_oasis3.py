#!/usr/bin/env python
"""Selection des hyperparametres sur OASIS-3 sans APS_mode (amendement A-029), v2.

Entrees lues : valid_oasis3.txt (ID), valid_oasis3_{atlas,brats,ct}_near.txt (nOOD),
               et, en diagnostic seulement, valid_oasis3_far.txt.
Aucun fichier test_* n'est lu par ce script.
Convention AUROC : celle d'OpenOOD (ID = positif sur conf, plus haut = plus ID) ;
equivalente a OOD = positif sur -conf.
Primaire : AUROC poolee ; egalite (ecart <= 1e-12) -> premiere config de la grille.
Sensibilites : (1) moyenne non ponderee par jeu ; (2) BraTS sans les patients de --exclude-ids
(masque par ligne, regex BraTS-GLI-\\d{5}) ; (3) diagnostic far-OOD (jamais utilise pour choisir).
"""
import argparse, hashlib, importlib, itertools, json, os, re, subprocess, sys, time

LISTS = {"id": "valid_oasis3.txt", "atlas": "valid_oasis3_atlas_near.txt",
         "brats": "valid_oasis3_brats_near.txt", "ct": "valid_oasis3_ct_near.txt"}
FAR, UNION = "valid_oasis3_far.txt", "valid_oasis3_near.txt"
EXPECTED = {"id": 177, "atlas": 44, "brats": 126, "ct": 147, "near": 317}
TOL = 1e-12
PAT = re.compile(r"BraTS-GLI-\d{5}")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_lines(path):
    with open(path) as f:
        return [l.rstrip("\n") for l in f if l.strip()]


def check_lists(list_dir):
    info = {}
    for k, fn in LISTS.items():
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


def brats_keep_mask(brats_lines, excluded_ids):
    keep = []
    for l in brats_lines:
        m = PAT.search(l)
        if m is None:
            sys.exit("ECHEC: ligne BraTS sans identifiant patient : " + l)
        keep.append(m.group(0) not in excluded_ids)
    return keep


def pick(rows, key):
    best = None
    for r in rows:
        v = r.get(key)
        if v is None or v != v:
            continue
        if best is None or v > best[key] + TOL:
            best = r
    if best is None:
        sys.exit("ECHEC: aucune configuration avec AUROC finie pour " + key)
    return best


def run_selection(pp, net, loaders, names, grid, auroc_fn, np, keep_mask=None):
    def sub(out, m):
        m = np.asarray(m, dtype=bool)
        return tuple(x[m] for x in out)

    rows = []
    for i, hp in enumerate(grid):
        pp.set_hyperparam(list(hp))
        idout = pp.inference(net, loaders["id"])
        o = {k: pp.inference(net, loaders[k]) for k in ("atlas", "brats", "ct")}
        r = {"index": i, "hyperparam": dict(zip(names, hp)),
             "auroc_pooled": auroc_fn(idout, list(o.values()))}
        for k in o:
            r["auroc_" + k] = auroc_fn(idout, [o[k]])
        r["auroc_macro"] = float(np.mean([r["auroc_atlas"], r["auroc_brats"], r["auroc_ct"]]))
        if keep_mask is not None:
            bk = sub(o["brats"], keep_mask)
            r["auroc_brats_excl"] = auroc_fn(idout, [bk])
            r["auroc_pooled_excl"] = auroc_fn(idout, [o["atlas"], bk, o["ct"]])
            r["auroc_macro_excl"] = float(np.mean([r["auroc_atlas"], r["auroc_brats_excl"], r["auroc_ct"]]))
        if "far" in loaders:
            r["auroc_far_diag"] = auroc_fn(idout, [pp.inference(net, loaders["far"])])
        rows.append(r)
        print(i, r["hyperparam"], round(r["auroc_pooled"], 4), round(r["auroc_macro"], 4))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-dir", required=True)
    ap.add_argument("--out", default="selection_oasis3.json")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--exclude-ids", help="fichier : un identifiant BraTS-GLI-xxxxx par ligne (25 patients, A-028)")
    ap.add_argument("--diagnostic-far", action="store_true")
    ap.add_argument("--data-root"); ap.add_argument("--config-root", default=None)
    ap.add_argument("--net-factory"); ap.add_argument("--postprocessor", default="sdisc")
    ap.add_argument("--num-classes", type=int); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--batch-size", type=int, default=32); ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--repo", default="."); ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    lists = check_lists(args.list_dir)
    excl = None
    if args.exclude_ids:
        excl = {l.strip() for l in read_lines(args.exclude_ids)}
        if len(excl) != 25:
            sys.exit(f"ECHEC: {len(excl)} identifiants dans --exclude-ids, attendu 25")
        keep = brats_keep_mask(read_lines(os.path.join(args.list_dir, LISTS["brats"])), excl)
        lists["brats_excl"] = {"ids_sha256": sha(args.exclude_ids), "n_kept": sum(keep), "n_removed": len(keep) - sum(keep)}
    else:
        keep = None
    print("Listes OK :", {k: v.get("n") for k, v in lists.items()}, lists.get("brats_excl", ""))
    if args.dry:
        return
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
    ev = Evaluator(net, id_name="oasis3", data_root=args.data_root, config_root=args.config_root,
                   postprocessor_name=args.postprocessor, batch_size=args.batch_size,
                   shuffle=False, num_workers=args.num_workers)
    pp = ev.postprocessor
    pp.APS_mode = False
    pp.hyperparam_search_done = True
    pp.seed = args.seed
    pp.setup(ev.net, ev.dataloader_dict["id"], ev.dataloader_dict["ood"])

    pre = ev.preprocessor
    files = dict(LISTS)
    if args.diagnostic_far:
        files["far"] = FAR
    loaders = {}
    for k, f in files.items():
        ds = ImglistDataset(name="oasis3_sel_" + f, imglist_pth=os.path.join(args.data_root, "benchmark_imglist/oasis3/" + f),
                            data_dir=os.path.join(args.data_root, "oasis/"), num_classes=args.num_classes,
                            preprocessor=pre, data_aux_preprocessor=pre)
        loaders[k] = DataLoader(ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    names = list(pp.args_dict.keys())
    grid = list(itertools.product(*[pp.args_dict[n] for n in names]))
    print("Grille :", names, len(grid), "configurations")

    def auroc_fn(id_out, ood_list):
        ps, cs, gs = [id_out[0]], [id_out[1]], [id_out[2]]
        for op, oc, og in ood_list:
            ps.append(op); cs.append(oc); gs.append(-1 * np.ones_like(og))
        return float(compute_all_metrics(np.concatenate(cs), np.concatenate(gs), np.concatenate(ps))[1])

    rows = run_selection(pp, ev.net, loaders, names, grid, auroc_fn, np, keep)
    res = {"amendment": "A-029", "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "repo_rev": subprocess.run(["git", "-C", args.repo, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or None,
           "postprocessor": args.postprocessor, "seed": args.seed, "tol": TOL, "lists": lists,
           "names": names, "n_configs": len(rows),
           "selected_primary_pooled": pick(rows, "auroc_pooled"),
           "selected_sensitivity_macro": pick(rows, "auroc_macro")}
    if keep is not None:
        res["selected_sensitivity_pooled_excl"] = pick(rows, "auroc_pooled_excl")
        res["selected_sensitivity_macro_excl"] = pick(rows, "auroc_macro_excl")
    if args.diagnostic_far:
        res["selected_diagnostic_far_only"] = pick(rows, "auroc_far_diag")
    res["all"] = rows
    with open(args.out, "w") as f:
        json.dump(res, f, indent=2, default=str)
    print("Primaire :", res["selected_primary_pooled"]["hyperparam"], "| sha256", sha(args.out))


if __name__ == "__main__":
    main()
