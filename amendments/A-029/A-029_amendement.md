# Amendement A-029 — Sélection des hyperparamètres sur OASIS-3 sans APS_mode (v2)

Date : 11 décembre 2026
Auteur : NOUR KAYAD Mohamed (ORCID : 0009-0002-1443-7599), MENFOP, République de Djibouti
Statut : amendement à commiter et à tagguer dans le dépôt de pré-enregistrement avant toute exécution sur un modèle. Aucun score ni image de test lus.

## 1. Verrouillage et gouvernance

La sélection n'est verrouillée qu'une fois l'amendement, le script `select_hparams_oasis3.py` (v2), les fichiers SDisc listés ci-dessous, les empreintes SHA-256 des listes de validation et le fichier des 25 identifiants BraTS commités et tagués dans le dépôt de pré-enregistrement, avant toute exécution sur un modèle.

Aucun score ni image de test n'a été lu. Le fichier des 25 identifiants `BraTS-GLI-\d{5}` provient uniquement de la comparaison des noms de fichiers des listes `valid_oasis3_brats_near.txt` et `test_oasis3_brats_near.txt` (25 identifiants communs ; cohérent avec la vérification du 2026-12-09, Annexe C.3).

## 2. Décisions

1. **Règle primaire.** AUROC poolée (ID-positif sur `conf`, plus haut = plus ID, comme dans OpenOOD) entre `valid_oasis3.txt` (177 lignes) et `valid_oasis3_near.txt` (317 lignes, union exacte vérifiée de `valid_oasis3_atlas_near.txt` [44 lignes, ≈ 13,9 %], `valid_oasis3_brats_near.txt` [126 lignes, ≈ 39,7 %] et `valid_oasis3_ct_near.txt` [147 lignes, ≈ 46,4 %]). Tolérance TOL = 1e-12 : sélection de la première configuration de la grille dont l'AUROC est ≥ max − 1e-12, indépendamment de l'ordre de parcours.
2. **Graines.** Sélection unique sur la graine 0 (toute autre graine refusée sauf `--allow-other-seed`), puis configuration figée avant toute évaluation. Les graines 0 à 8 et 42 sont réservées à l'évaluation ultérieure avec la configuration figée. La graine est transmise à `Evaluator(seed=...)` et lue par SDisc via `postprocessor.seed`.
3. **Sensibilités.**
   - S1 : moyenne non pondérée des AUROC par sous-domaine (atlas, BraTS, CT) face à `valid_oasis3.txt` (`auroc_macro`).
   - S2 : exclusion, par masque de ligne et uniquement sur la validation BraTS, des 25 patients du fichier haché (`--exclude-ids`, contrôle optionnel `--exclude-ids-sha256`) : `auroc_brats_excl`, `auroc_pooled_excl`, `auroc_macro_excl`. Ce script ne lit aucun fichier de test ; l'exclusion sur le test relève de A-028 et de l'étape d'évaluation.
   - S3 : diagnostic far-OOD (`--diagnostic-far`) : enregistre dans une clé séparée (`sens3_far_diagnostic_only`, `auroc_far_diag`) le choix qu'aurait produit `valid_oasis3_far.txt` (12 lignes, CHAOS), sans influence sur la sélection.
4. **Méthode de référence.** Après sélection de ses propres hyperparamètres sur la même validation, la meilleure méthode de référence fondée sur les features est celle dont l'AUROC poolée est la plus grande (même règle de tolérance).
5. **Sortie.** Le JSON consigne le SHA-256 du script, les empreintes des listes, le hash git, la graine et toutes les AUROC ; il refuse d'être écrasé sans `--force`. Seuls les fichiers `valid_*` sont acceptés.

## 3. Texte à insérer (Section X / A-029)

Sélection des hyperparamètres sur OASIS-3 (`APS_mode: False` dans le flux principal). Aucun score ni image de test n'a été lu. L'évaluateur d'OpenMIBOOD sélectionne, avec `APS_mode`, sur `valid_oasis3_far.txt` (12 lignes far-OOD CHAOS) contre `valid_oasis3.txt` ; cette règle est écartée car elle ne correspond pas à la validation nOOD agrégée du §2. Les listes établissent que `valid_oasis3.txt` comporte 177 lignes et que `valid_oasis3_near.txt` (317 lignes) est l'union exacte des trois jeux quasi-OOD (44, 126 et 147 lignes).

La sélection est effectuée par `select_hparams_oasis3.py` (v2, `APS_mode: False`) sur la graine 0, puis figée avant toute évaluation sur les graines 0 à 8 et 42. Elle porte sur les paramètres de la grille active de `sdisc.yml` (k, r, σ_λ ; couche et γ seulement s'ils figurent dans la grille déclarée). La règle primaire retient la première configuration de la grille dont l'AUROC poolée entre `valid_oasis3.txt` et `valid_oasis3_near.txt` est ≥ max − 1e-12. La méthode de référence fondée sur les features est choisie, après sélection de ses hyperparamètres, selon la même règle. Sont rapportées en sensibilité : (i) la moyenne non pondérée des AUROC atlas/BraTS/CT ; (ii) l'exclusion des 25 patients BraTS sur la validation BraTS ; (iii) le diagnostic far-OOD. Les méthodes MFS mobilisant `val_proxy = full_luna16.txt` sont classées dans « Poids appris sur exemples OOD ».

## 4. Empreintes SHA-256 verrouillées

| Fichier | SHA-256 |
|---|---|
| select_hparams_oasis3.py (v2) | 8447fa92b0925765fcc6858447e31ea4c64b47e358f93b927e1e8d9ffd361c46 |
| sdisc_core.py | fb7d8b1adec20ddb44667adf594ca164c641704d84721957d40f0de90e906e14 |
| sdisc_scorer.py | a8273a92513ece95b61212f35a1e00e835941e299c439371574c47b603563bc9 |
| sdisc_postprocessor.py | ea8200859c713a31c320e5efdab553f74b4d254d698c67b902df805f35615e65 |
| sdisc.yml | 94f753558a207509adc8a8e4b6c380a9ba8427962fd2d544f03a8c122265a2ad |
| brats_common25.txt | 9dac7246544ca696d9c34ed480a40b77fa603c6a1b9ed0228c975acc9cf62f8e |

## 5. Erratum (tag v2.5.2 → v2.5.3)

Le tag `v2.5.2` (commit `e04d1ddfbf379fdaf838c0c957728d89c9cd8fab`, 2026-12-11) contient par erreur la première version du script `select_hparams_oasis3.py` (8 747 octets, SHA-256 `fecc5786580608723cb3079b8106eb8a83ddb87966488c56447b6544ddf1d77c`) et ne contient pas le texte de l'amendement. Aucune exécution sur un modèle n'a eu lieu et aucun score ni image de test n'ont été lus. Le tag `v2.5.3` remplace `v2.5.2` : il contient le script v2 (SHA-256 `8447fa92b0925765fcc6858447e31ea4c64b47e358f93b927e1e8d9ffd361c46`), le présent texte et le manifeste corrigé. Seul le contenu de `v2.5.3` fait foi ; `v2.5.2` est conservé à titre d'historique et n'est pas réécrit.
