# Protocole expérimental pré-déclaré : intégration OpenMIBOOD, définition locale de I_disc(x) (C3) et évaluation comparative (C8)

NOUR KAYAD Mohamed (ORCID : 0009-0002-1443-7599), MENFOP, République de Djibouti

Version finale du 9 décembre 2026. Statut : projet de pré-déclaration NON ENCORE DÉPOSÉ. Le journal d’amendements (Annexe A) enregistre les modifications effectuées avant le dépôt. L’auteur déclare n’avoir consulté aucune donnée de test OpenMIBOOD à cette date ; cette déclaration n’est pas vérifiable de l’extérieur. L’intégrité du protocole ne sera attestée qu’après dépôt horodaté de la fiche, avec le hash du commit du code et le SHA-256 du document (fichier d’accompagnement).

## 1. Positionnement et état de l’art

Il n’existe pas de méthode de référence unique en détection hors distribution (OOD) ni en prédiction sélective : les performances des 24 méthodes post-hoc évaluées dans OpenMIBOOD (MIDOG, PhaKIR, OASIS-3 ; 14 jeux de données) varient avec la nature du décalage (covariables csID, quasi-OOD nOOD, OOD lointain fOOD). Sur certains sous-domaines difficiles (domaine 5 de MIDOG, PhaKIR « fumée moyenne »), même les méthodes de caractéristiques dominantes (MDSEns, ViM, Residual, MDS, KNN) se dégradent nettement.

Prudence : Tan et al. (2024) emploient la courbure de graphe pour analyser la robustesse de réseaux ; aucun détecteur OOD médical combinant courbure d’Ollivier–Ricci et déficit spectral de type Ramanujan n’a été identifié dans la littérature consultée. Aucune revendication de nouveauté n’est formulée avant vérification bibliographique exhaustive et validation empirique.

Règle d’équité : I_disc étant une méthode de représentations (caractéristiques latentes), son évaluation principale porte contre MDSEns, ViM, Residual, MDS et KNN, et non uniquement contre les méthodes fondées sur les sorties (MSP, Energy, ODIN).

## 2. Définition du score local I_disc(x) (couplage C3)

Invariant sur un sous-graphe H = (V_H, E_H) de degré moyen effectif d̄_H = 2|E_H|/|V_H| > 1 :

I_disc(H) = w_κ · D_κ(H) + w_λ · Φ(H)

D_κ(H) = (1/|E_H|) Σ_{(u,v)∈E_H} (κ_H(u,v) − κ_ref)² ;  Φ(H) = [ ( 1 − 2√(d̄_H − 1)/d̄_H − λ₂(L_sym(H)) )₊ ]²

λ₂ := 0 si H est non connexe. κ_H est la courbure d’Ollivier–Ricci calculée dans H : oisiveté α = 0,5, distance en nombre d’arêtes dans H, W₁ exact par programmation linéaire.

Graphes locaux. Z_ref est l’ensemble de référence ID normalisé en L₂ ; G_ref son graphe k-NN symétrisé par union (distance cosinus). Pour un échantillon x : N(x) = k plus proches voisins dans Z_ref ; V_x = {x} ∪ N(x) ∪ ⋃_{v∈N(x)} N_{G_ref}(v) ; G_x⁻ = G_ref[V_x ∖ {x}] ; G_x⁺ = G_x⁻ ∪ {{x,v} : v ∈ N(x)}.

S_κ(x) = (1/k) Σ_{v∈N(x)} (κ_{G_x⁺}(x,v) − κ_ref)² ;  S_λ(x) = Φ(G_x⁺) − Φ(G_x⁻)

S_disc(x) = z(S_κ) + r · σ_λ · z(S_λ)   (plus élevé = plus anormal)

où z(·) est la standardisation robuste (médiane/MAD sur la validation ID), r ∈ {0 ; 0,25 ; 0,5 ; 1 ; 2 ; 4 ; ∞} (r = ∞ : S_λ seul) et σ_λ ∈ {+1, −1} sont réglés uniquement sur la validation nOOD agrégée (A-012, A-013). Calibration de κ_ref : médiane des κ_{G_u⁺}(u,v), v ∈ N(u), sur un sous-ensemble de calibration C ⊂ Z_ref avec retrait de u avant insertion (leave-one-out). Autres hyperparamètres : k ∈ {5, 10, 20}, couche (dernière seule ou agrégation de couches intermédiaires), n_ref fixé. Score hybride : S_comb(x) = z(S_best)(x) + γ · z(S_disc)(x), γ ∈ {0 ; 0,25 ; 0,5 ; 1 ; 2} réglé sur la validation. Tous les scores sont orientés « plus élevé = plus anormal ».

## 3. Protocole expérimental et statistique (couplage C8)

### 3.1 Intégration technique

Réutilisation stricte des poids pré-entraînés, des découpages officiels et de l’infrastructure post-hoc d’OpenMIBOOD (dépôt remic-othr/OpenMIBOOD, fondé sur OpenOOD) : 3 benchmarks, 14 jeux de données. Extraction multi-couches testée. Graines fixées, journaux complets, SHA-256 des sorties. Le temps d’exécution n’est jamais inclus dans les fichiers dont on calcule l’empreinte.

### 3.2 Métriques

- Détection OOD : AUROC (OOD = classe positive), FPR@95 (seuil conservant 95 % des échantillons ID ; FPR = fraction d’OOD conservés comme ID), AUPR dans les deux sens et leur moyenne harmonique, F1 sur le test ID.

- Abstention : fausses abstentions ID à α = 0,05 (seuil conforme calibré sur les scores ID de validation), AURC (couverture de 0,10 à 1,00 par pas de 0,01), risque sélectif à 70 % et 80 % (ID seul, puis mélange ID/nOOD à prévalence 50/50 avec les OOD comptés comme erreurs), AUROC de détection d’échecs.

- Robustesse et coût : AUROC sous PGD, AutoAttack, SPSA et BPDA+EOT ; ms par échantillon et Mo de mémoire à n_ref fixé.

- csID, nOOD et fOOD sont toujours rapportés séparément.

### 3.3 Inférence

- Rééchantillonnement : bootstrap hiérarchique par grappes (sujet pour OASIS-3 ; image/lame pour MIDOG), grappes ID et OOD tirées séparément, B = 1000. Exception : le sous-ensemble OASIS-3 CT (quasi-OOD) provient des mêmes sujets que les IRM ID ; pour ce sous-ensemble, les sujets sont rééchantillonnés conjointement pour l’ID et l’OOD (A-021).

- Estimande : ΔAUROC_nOOD apparié (mêmes grappes pour les deux méthodes) contre la meilleure méthode de caractéristiques, choisie sur la validation nOOD avant examen du test ; IC percentile à 95 %.

- p-valeur : p = (1 + #{Δ* ≤ 0})/(B + 1), unilatérale, seuil 0,05 pour une famille primaire de taille m = 1 (Holm si m > 1).

- Famille primaire : OASIS-3 seul (m = 1), sous réserve d’au moins 25 sujets de test ID et 25 grappes OOD (comptage par count_clusters.py, voir 3.7). MIDOG est descriptif : le test ID de MIDOG ne contient que 5 images (identifiants 3, 17, 25, 27, 49). PhaKIR est descriptif (6 vidéos ID, un seul hôpital).

- Tout le reste (variantes, ablations, abstention, robustesse, sous-groupes difficiles) est exploratoire et rapporté sans correction, avec la mention « exploratoire ».

### 3.4 Puissance statistique (simulation)

Modèle : scores binormaux pour la référence (AUROC de base 0,85) et pour S_disc (AUROC 0,85 + Δ), 20 échantillons par grappe, ICC = 0,2, corrélation ρ = 0,6 entre méthodes. Paramètres réalisés vérifiés sur 1500 grappes : variance totale 1,00, ρ = 0,59, ICC = 0,20. Test : ΔAUROC apparié, bootstrap par grappes (B = 250), 250 répétitions par cellule. Puissance de la famille primaire m = 1, seuil 0,05 unilatéral :

| Grappes ID / OOD | Type I (Δ=0) | Δ = 0,02 | Δ = 0,04 | Δ = 0,06 |
|---|---|---|---|---|
| 6 / 25 | 0,100 | 0,20 | 0,42 | 0,65 |
| 10 / 10 | 0,088 | 0,13 | 0,38 | 0,68 |
| 25 / 25 | 0,068 | 0,24 | 0,60 | 0,96 |
| 50 / 50 | 0,068 | 0,40 | 0,86 | 0,99 |
| 100 / 100 | 0,068 | 0,59 | 0,98 | 1,00 |

Sensibilité (25/25, Δ = 0,04, seuil 0,025) : ρ = 0,2 → 0,30 ; ρ = 0,9 → 0,94 ; ICC = 0,5 → 0,31. Le bootstrap percentile est libéral (type I observé 0,068 à 0,100 pour un niveau nominal de 0,05) : les IC sont approximatifs. Les paramètres du modèle sont des hypothèses, réestimées sur la validation avant le test. Si la puissance pour Δ = 0,04 est inférieure à 0,8 sur les grappes réelles, le résultat est déclaré « non concluant à cette puissance ».

### 3.5 Critère de succès

S_disc (ou son hybride) est jugé apporter un gain si la borne basse de l’IC à 95 % de ΔAUROC_nOOD est positive sur OASIS-3, benchmark primaire unique. Si la condition de 25 grappes par côté n’est pas satisfaite pour OASIS-3, aucun test confirmatoire n’est conduit et tous les résultats sont descriptifs. Sinon le résultat nul est publié.

### 3.6 Déviations

Tout écart reçoit un numéro, une date, une justification et la mention « test consulté : oui/non ». Un amendement fait après lecture de résultats de test est classé exploratoire.

### 3.7 Nombre de grappes : état de la vérification

| Benchmark | Unité de grappe | Constat (source : annexe A.4 d’OpenMIBOOD, domaine 1a de MIDOG) | Conséquence |
|---|---|---|---|
| MIDOG | image (ROI) du domaine ID 1a | Domaine 1a : 50 images. Découpage : entraînement 40, validation 5 (20, 26, 31, 32, 33), test 5 (3, 17, 25, 27, 49). Les domaines OOD comptent de l’ordre de quelques dizaines d’images chacun (plages d’identifiants de l’annexe A.4, lecture à reconfirmer) | Test ID = 5 grappes : inférence descriptive uniquement |
| PhaKIR | vidéo | 6 vidéos ID (01–05, 07), un seul hôpital | Descriptif uniquement |
| OASIS-3 | sujet | 1378 sujets au total ; sélection CN et AD ; reste divisé aléatoirement 70/15/15 (entraînement/validation/test). Nombre de sujets de test ID après sélection : non retrouvé ; unité du tirage (scan ou sujet) non précisée dans les extraits consultés | À compter avec count_clusters.py ; si le tirage est au niveau du scan, des sujets peuvent figurer à la fois en entraînement et en test (scans longitudinaux) |

## 4. Tables d’évaluation (gabarits)

Table A. Détection OOD par benchmark (MIDOG, PhaKIR, OASIS-3), csID / nOOD / fOOD séparés.

| Méthode / variante | Famille | Hyperparamètres réglés sur validation OOD | Poids appris sur exemples OOD | csID AUROC / FPR95 | nOOD AUROC / FPR95 | fOOD AUROC / FPR95 | H-AUPR | F1 ID | ΔAUROC (p) |
|---|---|---|---|---|---|---|---|---|---|
| MSP | Sortie | Non | Non | — | — | — | — | — | — |
| Energy / ODIN | Sortie | Oui | Non | — | — | — | — | — | — |
| KNN | Caractéristiques | Oui (k) | Non | — | — | — | — | — | — |
| ViM / Residual / MDS | Caractéristiques | Selon méthode | Non | — | — | — | — | — | — |
| MDSEns | Caractéristiques | Oui | Oui | — | — | — | — | — | Réf. (si choisie) |
| S_disc : S_κ seul | Caractéristiques | Oui | Non | — | — | — | — | — | — |
| S_disc : S_λ seul | Caractéristiques | Oui | Non | — | — | — | — | — | — |
| S_disc : complet | Caractéristiques | Oui | Non | — | — | — | — | — | — |
| S_comb : S_disc + meilleure réf. | Hybride | Oui | Non | — | — | — | — | — | — |

Table B. Abstention (couplages C3 et C8), à répliquer par benchmark.

| Méthode / variante | Couplage | Fausses abstentions ID (α = 0,05) | AURC | Risque 70 % | Risque 80 % | AUROC détection d’échecs |
|---|---|---|---|---|---|---|
| MSP | C8 | — | — | — | — | — |
| KNN | C8 | — | — | — | — | — |
| ViM / Residual / MDS | C8 | — | — | — | — | — |
| MDSEns | C8 (réf.) | — | — | — | — | — |
| S_disc : S_κ seul | C3 | — | — | — | — | — |
| S_disc : S_λ seul | C3 | — | — | — | — | — |
| S_disc : complet | C3 + C8 | — | — | — | — | — |
| S_comb | C8 | — | — | — | — | — |

Table C. Robustesse adversariale et coût (à n_ref fixé).

| Méthode / variante | n_ref | AUROC PGD | AUROC AutoAttack | AUROC SPSA (sans gradient) | AUROC BPDA+EOT | ms / échantillon | Mémoire (Mo) |
|---|---|---|---|---|---|---|---|
| KNN / MDSEns | — | — | — | — | — | — | — |
| S_disc : S_λ seul | — | — | — | — | — | — | — |
| S_disc : complet (W₁ LP) | — | — | — | — | — | — | — |

Table D. Sous-domaines difficiles (rapportés à part, sélectionnés par règle de validation a priori).

| Benchmark / sous-domaine | MDSEns AUROC / FPR95 | Meilleure méthode de référence (choisie sur validation) | S_disc complet | S_comb | Diagnostic d’échec |
|---|---|---|---|---|---|
| MIDOG : domaine 5 | — | — | — | — | — |
| PhaKIR : fumée moyenne | — | — | — | — | — |
| OASIS-3 : sous-groupe défini par règle (AUROC de MDSEns < 0,70 en validation) | — | — | — | — | — |

## 5. Discussion : limites du benchmark MIDOG

### 5.1 Taille effective du test ID

Le test ID de MIDOG ne compte que 5 images du domaine 1a (identifiants 3, 17, 25, 27, 49), issues d’un seul scanner et d’une seule institution (carcinome mammaire humain). Les vignettes de 50 × 50 px extraites d’une même image sont fortement dépendantes : un intervalle de confiance ou une p-valeur calculés au niveau des vignettes serait trop optimiste (pseudo-réplication). Un bootstrap par grappes avec 5 grappes ID est lui-même peu fiable (type I et puissance dégradés dans nos simulations). Les résultats MIDOG sont donc descriptifs : on rapporte, pour chacune des 5 images de test, l’AUROC contre l’ensemble OOD poolé (valeurs individuelles, minimum, médiane, maximum), sans p-valeur ni test d’hypothèse.

### 5.2 Construction de la tâche

La tâche de classification est dérivée d’un problème de détection : classes « figure mitotique » et « imposteur » issues des annotations, et une troisième classe construite en décalant de 100 px la fenêtre d’annotation, sans signification clinique. Les méthodes fondées sur les sorties du classifieur dépendent donc d’une tâche de substitution, et les conclusions ne se transfèrent pas telles quelles à la détection sur lame entière.

### 5.3 Nature des décalages

Les domaines quasi-OOD mélangent décalages sémantiques et décalages de covariables (scanner, institution, espèce, type de tumeur). Le domaine 5 partage scanner et institution avec l’ID : le décalage y est purement sémantique, et même les méthodes dominantes se dégradent (MDSEns, qui exploite des couches précoces sensibles aux covariables, passe de presque parfait sur le domaine 6a à nettement dégradé sur le domaine 5). Un AUROC moyen sur les domaines nOOD peut donc masquer l’échec sur un décalage purement sémantique ; le domaine 5 est rapporté séparément (Table D). S_disc ne comporte aucun mécanisme dédié au décalage sémantique à scanner constant : aucun gain n’est a priori attendu sur ce domaine.

### 5.4 Validation OOD de petite taille

Les hyperparamètres (k, r, σ_λ, γ, couche) sont réglés sur la validation nOOD agrégée. Les comptages de l’Annexe C montrent que cette validation ne contient que 32 images pour les domaines quasi-OOD 2 à 7 (respectivement 4, 5, 5, 5, 8, 1 et 4 images pour les domaines 2, 3, 4, 5, 6a, 6b et 7) et 5 images pour l’ID. Le risque de sur-ajustement des hyperparamètres est réel ; la grille est volontairement restreinte, et la sensibilité des résultats à la grille complète est rapportée.

### 5.5 Portée

Un seul domaine ID (un scanner, un type de tumeur, 5 images de test) : aucun résultat sur MIDOG ne soutient une généralisation à d’autres tâches d’histopathologie ou d’autres scanners. Son rôle dans ce protocole est celui d’un test de contrainte et de transparence (amendement A-019), pas d’une confirmation.

## Annexe A. Journal d’amendements (tous datés du 2026-12-09, avant dépôt, test consulté : non)

| N° | Section | Description |
|---|---|---|
| A-001 | §2 | Définition complète de I_disc(H) et du score local S_disc(x) |
| A-002 | §2 | κ_ref calibré par leave-one-out avec la procédure locale |
| A-003 | §3.3 | Famille de Holm primaire restreinte ; le reste est exploratoire |
| A-004 | §3.3 | Meilleure méthode de référence choisie sur la validation |
| A-005 | §3.3 | Bootstrap par grappes séparées ID/OOD |
| A-006 | §3.2 | FPR@95 défini explicitement |
| A-007 | Table A | Deux colonnes : hyperparamètres réglés sur validation OOD ; poids appris sur exemples OOD |
| A-008 | Table D | Colonne de référence renommée ; sous-groupe OASIS-3 défini par règle de validation |
| A-009 | §1 | Phrase sur Tan et al. (2024) reformulée |
| A-010 | Table B | Table B ajoutée |
| A-011 | §3.5 | Critère de succès (remplacé par A-016 puis A-020) |
| A-012 | §2 | Standardisation médiane/MAD des composantes de S_disc |
| A-013 | §2 | Signe de S_λ réglé sur la validation |
| A-014 | §2 | Variante globale ΔI_disc retirée de la liste principale (coût) |
| A-015 | §3.3 | Famille primaire MIDOG + OASIS-3 (remplacé par A-019) |
| A-016 | §3.5 | Critère sur les deux benchmarks primaires (remplacé par A-020) |
| A-017 | §3.3 | Inférence primaire seulement avec au moins 25 grappes par côté |
| A-018 | Annexe B | Résultats archivés sans mesure de temps ; puissance conjointe ajoutée à la simulation |
| A-019 | §3.3, §3.7 | MIDOG passe en descriptif : le test ID ne contient que 5 images (3, 17, 25, 27, 49). Famille primaire : OASIS-3 seul (m = 1), conditionnelle à 25 sujets ID de test et 25 grappes OOD |
| A-020 | §3.5 | Critère de succès : borne basse de l’IC de ΔAUROC_nOOD positive sur OASIS-3 ; sinon descriptif ou résultat nul |
| A-021 | §3.3 | Bootstrap conjoint des sujets pour OASIS-3 CT (mêmes sujets que les IRM ID) |
| A-022 | Annexe B | Ajout du script count_clusters.py (non testé sur les fichiers réels) pour établir le nombre de grappes OASIS-3 |
| A-023 | §5 | Section de discussion sur les limites de MIDOG ajoutée |
| A-024 | Annexe B | Hash du commit de référence renseigné (reproductible) ; V2.1 du document |
| A-025 | Annexe B | count_clusters.py v2 : chemins relatifs, signalement des lignes sans correspondance (code de sortie 2), détection des chevauchements entre fichiers (fuite entraînement/test) ; hash du commit recalculé |
| A-026 | Annexe C / §5.4 | Comptage des grappes exécuté sur les listes OpenMIBOOD (commit b4f31627…) avant toute évaluation ; conditions de A-020 satisfaites ; §5.4 chiffré |
| A-027 | Annexe B | Reproduction du commit de référence confirmée sur Termux ARM64 (hash identique) ; V2.4 |
| A-028 | Annexe C | Analyse de sensibilité pré-déclarée excluant du test BraTS les 25 patients communs à la validation ; rapportée à côté du résultat principal ; V2.5 |

Règle pour les amendements futurs : numéro, date, justification et mention « test consulté : oui/non » ; amendement après lecture de résultats de test = exploratoire.

## Annexe B. Scripts archivés, empreintes et identifiants de dépôt

| Élément | Valeur |
|---|---|
| Hash du commit du code (dépôt Termux) | 7d110284ebecbf2e4bb6ccbc67c1e924a7f6ab0f. Commit de référence reproductible (auteur NOUR KAYAD Mohamed, date 2026-12-09T18:30:00+03:00, branche main, quatre scripts, message de commit fixé). Reproduction CONFIRMÉE sur Termux ARM64 (Android, git 2.56.1) le 2026-12-09 : sha256sum -c des quatre scripts conforme, git rev-parse HEAD identique au hash ci-dessus. |
| SHA-256 du présent document | Fichier d’accompagnement .sha256 (un document ne peut pas contenir son propre hash) |
| ehkscci_checks.py (v2, avec ρ(B)) | 269cdac47def60822ef9a3fa2cd808ffe579c202c880cecd08e1e5657f0310ce |
| sdisc_dryrun.py (v2.1) | e3b27660ab248f1b39df9e6bb4e78fd1c64e75d80051e9a7e875d4eb4370fbff |
| sdisc_dryrun_results.json (x86_64) | 7b8c44065e114876220f5fdbeb760980dcfb5d7204437404a340fe49686eb806 |
| power_sim_dauroc.py (v2) | 3e5310b6b30b03b7bebfa71f1ac8a0320ea0d55be84f23c9cc3e33ad178d56e2 |
| power_sim_results.json | cd84c07450285d30ad16033db28e578268e1e132912842de862f2d74bc416d46 |
| count_clusters.py | 4f3c714c07a047c7e4d4634a99bc754daeaafec978e0d362c4f4bb116ad4b821 (v2) |

Les empreintes des fichiers de résultats peuvent différer sur ARM64 (arrondis numpy/BLAS) : comparer alors les valeurs à la tolérance près et archiver l’empreinte de l’exécution Termux.

Validations effectuées sur sdisc_dryrun.py : courbures de graphes connus (K5 : 0,625 ; C5 : 0,25 ; C6 et C8 : 0 ; arête feuille–centre d’une étoile à 4 feuilles : 0,25), AUROC scikit-learn identique à un calcul par rangs, deux exécutions de la v2.1 d’empreinte de résultats identique.

Reproduction du commit de référence (Termux) : créer msg.txt avec le texte exact du message (voir annexe de la réponse), puis git init -b main ; git config core.filemode false ; git config core.autocrlf false ; git add ehkscci_checks.py sdisc_dryrun.py power_sim_dauroc.py count_clusters.py ; git update-index --chmod=-x <ces fichiers> ; exporter GIT_AUTHOR_* et GIT_COMMITTER_* (NOUR KAYAD Mohamed, mnkr20232030@gmail.com, 2026-12-09T18:30:00+03:00) ; git commit -F msg.txt ; git rev-parse HEAD. Le hash obtenu ne coïncide que si les octets des scripts sont identiques (empreintes SHA-256 ci-dessus).

## Annexe C. Comptage des grappes (listes OpenMIBOOD)

Provenance : dépôt remic-othr/OpenMIBOOD, clone superficiel du 2026-12-09, commit b4f316277e95f723cde6d757512040db4b29aaed, dossier data/benchmark_imglist (sparse checkout). Empreinte de la liste des fichiers : sha256sum */*.txt | sha256sum = 7df9da82b6e875e1cd5551e0d23a290442ce3e0de3a510a1ccece330e9c0db14. Script : count_clusters.py v2 (SHA-256 4f3c714c07a047c7e4d4634a99bc754daeaafec978e0d362c4f4bb116ad4b821), exécuté sous Termux ARM64. Le comptage porte uniquement sur les noms de fichiers ; aucun score ni résultat de modèle n’a été consulté (test consulté : non).

### C.1 OASIS-3 (grappe = sujet, regex OAS3\d{4}, sauf mention)

| Liste | Lignes | Grappes | Remarque |
|---|---|---|---|
| train_oasis3 | 848 | 848 | un scan par sujet |
| valid_oasis3 | 177 | 177 | un scan par sujet |
| test_oasis3 (ID) | 181 | 181 | aucun chevauchement avec train/valid |
| test_oasis3_t2w_csid | 582 | 563 | sujets communs : train 446, valid 83, test 34 |
| test_oasis3_scanner_csid | 83 | 30 | aucun sujet commun |
| test_oasis3_ct_near | 1321 | 837 | sujets communs : train 551, valid 113, test 113 (A-021) |
| test_oasis3_atlas_near (sub-r\d{3}s\d{3}) | 551 | 551 | valid : 44 grappes, sans chevauchement |
| test_oasis3_brats_near (BraTS-GLI-\d{5}) | 1125 | 1034 | valid : 124 grappes ; 25 patients communs test/valid |

Empreintes des sorties : OASIS-3 IRM/CT 8209804ff65ef99d47f537586cb91d58b05e01594900e74a355ea3aeb7f39576 ; ATLAS e2ccd1cbea55a7d66e3ba839058e8f184180996ec38900d570f8e9898e12b1f5 ; BraTS 7ff99db1a5e558853c708e00f276d081cb103c3389b7063d48345ff7f6c3283e.

Conséquences : unité de partition ID = sujet (848/177/181 sur 1206 sujets) ; conditions de A-020 satisfaites (181 sujets ID de test ≥ 25 ; chaque jeu quasi-OOD ≥ 25 grappes) ; rééchantillonnage conjoint par sujet pour le CT (A-021) ; 25 patients BraTS communs à la validation et au test OOD : limite déclarée (voir C.3).

### C.2 MIDOG (grappe = image, regex /\d{3}/ ; far-OOD : crops/[^/]+)

| Ensemble | Test | Validation |
|---|---|---|
| ID 1a (train : 40) | 5 | 5 |
| cs-ID 1b | 45 | 5 |
| cs-ID 1c | 45 | 5 |
| Quasi-OOD 2 | 40 | 4 |
| Quasi-OOD 3 | 50 | 5 |
| Quasi-OOD 4 | 45 | 5 |
| Quasi-OOD 5 | 50 | 5 |
| Quasi-OOD 6a | 77 | 8 |
| Quasi-OOD 6b | 14 | 1 |
| Quasi-OOD 7 | 45 | 4 |
| Far-OOD CCAgT (dossiers) | 8132 | 1153 |
| Far-OOD FNAC2019 (dossiers) | 189 | 21 |

Empreintes des sorties : MIDOG ID bea76044f9b4cc28b2dd306b6b1a98f7162625b49b9dc1f87dff70bc5968c810 ; cs-ID/quasi-OOD d6be1f8c307fba54f813c894a0caa2fa051fafc613cc2e147c51132b76c3bfa9 ; far-OOD a483bedfa24dffb453c63b7df8e518b32a9987ca365371b9d77a1e00058ad20a. Aucun chevauchement entre train, valid et test ID, ni entre valid et test d’un même domaine. La signification des identifiants de dossier CCAgT et FNAC2019 n’est pas établie. Conséquence : 5 grappes ID de test, donc MIDOG reste descriptif (A-019).

### C.3 Recoupement BraTS entre validation et test OOD

Vingt-cinq patients BraTS (sur 1034 en test et 124 en validation) figurent à la fois en validation et en test OOD, à des points temporels différents ; aucun examen (patient-temps) ni fichier n’est partagé, et aucune ligne n’est dupliquée (vérification du 2026-12-09, avant toute évaluation). Résultats des vérifications : patients communs 25 ; examens communs 0 ; fichiers identiques 0 ; doublons de lignes 0 (test et validation). La fuite est donc limitée à un recoupement de patients, non d’images. Une analyse de sensibilité excluant ces 25 patients du test BraTS est pré-déclarée (amendement A-028) et rapportée à côté du résultat principal.
