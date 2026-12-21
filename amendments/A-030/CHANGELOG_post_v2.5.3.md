# Changelog post-v2.5.3 (proposition, a valider par amendement A-030)

Les fichiers verrouilles par le tag v2.5.3 ne sont pas modifies : les versions 3 sont ajoutees sous de nouveaux noms (count_clusters_v3.py, ehkscci_checks_v3.py). Le SHA256SUMS du depot v2.5.3 reste inchange ; les empreintes v3 vont dans MANIFEST_A030.sha256 (lignes proposees dans MANIFEST_V3.sha256).

## count_clusters_v3.py
- Base : count_clusters.py v2 (verrouille, 2 035 octets, SHA-256 4f3c714c...b4b821).
- v3 (3021 octets, SHA-256 22e9b1d88d589a4ae6d0bd6762a2f5197192ae581fd315abac871add01117076) : option --exclude MOTIF (fnmatch, repetable ; fichiers listes en IGNORE et inclus dans l'empreinte des comptages) et option --fail-on-overlap.
- Codes de sortie : 0 ; 2 = lignes sans correspondance (prioritaire, et aussi code d'argparse pour une erreur d'usage) ; 3 = chevauchement de grappes avec --fail-on-overlap.
- Sans --exclude, l'empreinte des comptages est identique a celle de la v2.

## ehkscci_checks_v3.py
- Base : ehkscci_checks.py v2 (verrouille, 8 158 octets, SHA-256 269cdac4...310ce).
- Version courante (8920 octets, SHA-256 f299417ae66b23813fee4f03de54f3916a172b07816cec18edfaa41fb31b9dcf) : correction de temps fini sur V t^2 (rapport V t^2/prediction monotone, ordonnee a l'origine < 1e-3, rapport final > 0,98 ; inclus dans all_pass) ; code de sortie 0 si all_pass, 4 sinon (la v2 sortait toujours avec 0). Fichiers de sortie renommes : ehkscci_checks_v3_results.json, ehkscci_checks_v3_env.json, ehkscci_checks_v3.sha256 ; resultats recalcules avec cette version (all_pass vrai, rapport final 0,99091, offset c = 0,811).
- Etats intermediaires RETIRES de tout envoi (plus aucune empreinte de reference) : 8 816 octets (1b0be73b...) et 8 838 octets (c3a9079b...), ainsi que la variante 8 893 octets (14b046f9...) avant renommage.
- Ecart de V t^2 mesure (52,849 contre 53,333 predits a t = 298) : correction de temps fini en 1/t, non une erreur.

## Tests (lignes synthetiques uniquement ; aucun fichier OpenMIBOOD reel lu)
- count_clusters_tests/run_tests.sh : 17 controles, 17/17 PASS (T1 a T7c ; jeu corrige sans fuite OASIS-3, jeu leaky comme temoin negatif, chevauchement BraTS-GLI-00012 synthetique, liste de reference brats_common25.txt de A-029 : 25 identifiants, SHA-256 9dac7246...c62f8e, BraTS-GLI-00012 absent).
- ehkscci_checks_tests/run_exit_test.sh : 2 controles, 2/2 PASS (code 0 ; echec force : code 4).

## Statut vis-a-vis d'A-030
- A-030 ne couvre pas les scripts v3 : voir A-030_decision5_proposition.md (decision 5 et deux lignes d'empreintes).
- Tag : non cree. Conditions de la section 6 non remplies : 7 champs distincts encore vides (8 occurrences, FICHIER_GRILLES_REF apparaissant deux fois), select_hparams_baselines_oasis3.py et MANIFEST_A030.sha256 absents ; aucun depot d'origine (commit v2.5.3 00cd27dd...) n'a ete fourni.
- Date : A-030 porte la date du 2026-12-11 ; ajouter la date de depot reelle de la version modifiee.
- valid_oasis3_near.txt (317 lignes) = valid_oasis3_atlas_near.txt (44) + valid_oasis3_brats_near.txt (126) + valid_oasis3_ct_near.txt (147).

## Invalidations
- Rapport PDF : empreintes 240eb61c..., 2a929142..., f1ded3cf..., 35a2fa5b..., ea4e2f11... et archives precedentes (archive_finale_2026-12-21.zip) perimees ; seules comptent celles du manifeste de cette archive.
