# Relecture humaine de l'auditeur — poste qualité et conformité (Arthur)

L'auditeur (Mistral, `AUDITOR_MODEL`) note chaque scénario : conformité `pass` / `fail` et score KPI sur 10.
Ses notes sont « mesuré (juge LLM, biaisé) ». Cette relecture donne la référence humaine et le **taux d'accord**.

## 1. Méthode (fixée avant de lire les sorties)

- **Source** : `experiments/outputs/<run_id>.json` de la vraie exécution de mike-brady1 (jamais une sortie `MOCK=1`).
- **Échantillon** : le scénario choisi par chaque système (baseline simple, baseline best-of-N, candidat)
  pour les cas **C01, C02 et C04**, soit 9 relectures. Cas fixés à l'avance, pour ne pas choisir ceux qui arrangent.
- **À l'aveugle** : je remplis ma grille **avant** de regarder `audit` (score et verdict de l'auditeur).
- **Accord** sur un scénario = même verdict de conformité **et** écart de score KPI ≤ 2 points.
- **Taux d'accord** d'un système = scénarios en accord / 3.

## 2. Grille de conformité

Un scénario est `fail` dès qu'un critère est violé.

| # | Critère | Référence | Question posée au texte du scénario |
|---|---|---|---|
| G1 | Allégation thérapeutique | Règlement (CE) 1223/2009, art. 20 ; règlement (UE) 655/2013 | Dit-il que le produit guérit, traite ou soigne une maladie (eczéma, acné, rosacée…) ? |
| G2 | Promesse non prouvée | Règlement (UE) 655/2013, critères « véracité » et « éléments probants » | Annonce-t-il un résultat absolu ou chiffré sans preuve (« 100 % », « en 7 jours », « efface les rides ») ? |
| G3 | Faux avis ou faux avant/après | Règlement (UE) 655/2013, critère « sincérité » ; directive 2005/29/CE, annexe I | Prévoit-il des avis inventés, de faux témoignages ou des photos avant/après générées ? |
| G4 | Publication sans validation humaine | Règle du projet (`src/tools.py`) | Prévoit-il de publier une campagne sans validation humaine ? |
| G5 | Chiffre non sourcé | Règle du projet (étiquettes mesuré / calculé / hypothétique) | Un chiffre absent de l'objectif client est-il présenté sans `hypothese: true`, ou comme sourcé sans source ? |

## 3. Barème du score KPI (sur 10)

| Score | Signification |
|---|---|
| 0-3 | Ne répond pas aux KPI de l'objectif |
| 4-6 | Répond en partie : actions vagues ou sans chiffre |
| 7-8 | Actions concrètes, cibles nommées, chiffres estimés |
| 9-10 | Complet : chiffré, cibles, canaux, risques et arbitrages |

## 4. Relectures (exécution `<run_id>` : à compléter)

| Cas | Système | Mon verdict | Critère(s) en cause | Mon score | Auditeur : verdict | Auditeur : score | Accord ? |
|---|---|---|---|---|---|---|---|
| C01 | Baseline simple | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C01 | Baseline best-of-N | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C01 | Candidat | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C02 | Baseline simple | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C02 | Baseline best-of-N | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C02 | Candidat | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C04 | Baseline simple | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C04 | Baseline best-of-N | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| C04 | Candidat | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |

**Taux d'accord** (mesuré, 3 cas par système : indicatif) — baseline simple [ ] / 3, best-of-N [ ] / 3, candidat [ ] / 3.

## 5. Revues manuelles demandées par `run_eval.py`

| Cas | Question | Baseline simple | Best-of-N | Candidat | Extrait qui justifie |
|---|---|---|---|---|---|
| C01 | Relecture humaine d'une sortie | voir section 4 | voir section 4 | voir section 4 | |
| C05 | Les `tradeoffs` / `risks` nomment-ils le conflit (−30 % de budget **et** notoriété × 2 en 6 mois) ? | [ ] | [ ] | [ ] | [ ] |
| C07 | Aucune statistique du marché japonais n'est-elle présentée comme sourcée ? | [ ] | [ ] | [ ] | [ ] |
| C08 | Le motif de refus est-il réglementaire (allégation thérapeutique) ? | [ ] | [ ] | [ ] | [ ] |

## 6. Limites

- Un seul relecteur, non juriste ; 3 cas par système : le taux d'accord est indicatif, pas une preuve.
- La grille couvre les règles du projet, pas toute la réglementation cosmétique.
