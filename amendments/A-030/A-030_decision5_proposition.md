# Proposition : decision 5 de A-030 (a integrer par l'auteur)

### Decision 5 : scripts v3 de verification

Deux scripts ajoutes, sans modifier les fichiers verrouilles par A-029 et le tag v2.5.3 :
- count_clusters_v3.py (options --exclude et --fail-on-overlap ; code 3 en cas de chevauchement, code 2 prioritaire) ;
- ehkscci_checks_v3.py (correction de temps fini sur V.t^2 ; code de sortie 4 si all_pass est faux).
Tests sur lignes synthetiques uniquement ; aucun fichier OpenMIBOOD reel lu. Leurs empreintes figurent en section 4.

### Lignes d'empreintes a ajouter en section 4

| Fichier | SHA-256 |
|---|---|
| count_clusters_v3.py | 22e9b1d88d589a4ae6d0bd6762a2f5197192ae581fd315abac871add01117076 |
| ehkscci_checks_v3.py | f299417ae66b23813fee4f03de54f3916a172b07816cec18edfaa41fb31b9dcf |

Rappel : indiquer la date de depot reelle de la version modifiee d'A-030 (l'en-tete porte 2026-12-11).
