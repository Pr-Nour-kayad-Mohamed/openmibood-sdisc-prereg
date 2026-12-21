# Amendement A-030 — Méthodes de référence, grilles et scripts de vérification (post-v2.5.3)

Date : 21 décembre 2026
Auteur : NOUR KAYAD Mohamed (ORCID : 0009-0002-1443-7599), MENFOP, République de Djibouti
Statut : amendement à commiter et à tagguer (v2.5.4) avant toute exécution sur un modèle. Aucun score ni image de test lus.

## 1. Verrouillage et gouvernance

Sélection verrouillée une fois l'amendement, `select_hparams_baselines_oasis3.py`, le fichier de grilles, `count_clusters_v3.py`, `ehkscci_checks_v3.py` et leurs tests commités et tagués. Dépend de A-029 (v2.5.3), non modifié.

## 2. Décisions

1. **Méthodes de référence.** Cinq méthodes, dans cet ordre : MDSEns, ViM, Residual, MDS, KNN.
2. **Grilles.** Plages de l'annexe B.3 d'OpenMIBOOD, figées dans l'ordre publié : MDSEns noise [0, 0.0025, 0.0014, 0.005, 0.01, 0.02, 0.04, 0.08] ; ViM dim [1, 16, 32, 64, 128, 256] ; Residual dim [32, 64, 128, 256, 512, 1024] ; KNN k [1, 2, 5, 10, 25, 50, 100, 200, 500, 750, 1000]. MDS : aucun hyperparamètre à sélectionner. La règle de départage de A-029 (première configuration de la grille dont l'AUROC est ≥ max − 1e-12) s'applique dans l'ordre ci-dessus.
3. **Sensibilités.** S1, S2 et S3 de A-029 sont appliquées aux cinq méthodes de référence, avec la règle primaire, la graine 0 et la validation OASIS-3 de A-029.
4. **Section cible.** Annexe D du protocole (nouvelle annexe, à créer à l'insertion).
5. **Scripts v3 de vérification.** Deux scripts sont ajoutés, sans modifier les fichiers verrouillés par A-029 ni le tag v2.5.3 : `count_clusters_v3.py` (options `--exclude` et `--fail-on-overlap` ; code 3 en cas de chevauchement, code 2 prioritaire) et `ehkscci_checks_v3.py` (correction de temps fini sur V.t^2 ; code de sortie 4 si all_pass est faux). Tests sur lignes synthétiques uniquement ; aucun fichier OpenMIBOOD réel lu.

## 3. Texte à insérer (Annexe D)

Les cinq méthodes de référence (MDSEns, ViM, Residual, MDS, KNN) voient leurs hyperparamètres sélectionnés, un par un, sur la validation OASIS-3 de A-029 (`APS_mode: False`, graine 0, règle primaire, tolérance 1e-12), à partir des grilles de l'annexe B.3 d'OpenMIBOOD figées dans l'ordre publié. Les sensibilités (i) moyenne non pondérée atlas/BraTS/CT, (ii) exclusion des 25 patients BraTS, (iii) diagnostic far-OOD sont rapportées pour chaque méthode. Aucun score ni image de test n'a été lu.

## 4. Empreintes SHA-256 verrouillées

| Fichier | SHA-256 |
|---|---|
| select_hparams_baselines_oasis3.py | fa81412471dd40d6df5cbbebc0ec19455d35e12ffc69dadd0f0e232728db44f5 |
| grids_baselines_oasis3.json | e1a9ad4b074ddc99e18c7cd6d8493471ae8c0b544b83d574f38be0f8f38d21e4 |
| count_clusters_v3.py | 20987a047729ad0e5e9290202aea645a6c951af407371ebced80c07ae434af80 |
| ehkscci_checks_v3.py | f299417ae66b23813fee4f03de54f3916a172b07816cec18edfaa41fb31b9dcf |
