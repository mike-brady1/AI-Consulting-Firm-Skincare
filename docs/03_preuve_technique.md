# C3 — Première preuve technique GenAI

> Gabarit à compléter après exécution. Chaque résultat porte une étiquette : **mesuré**, **calculé** ou **encore hypothétique**.
> Les chiffres entre crochets `[ ]` sont à remplacer par ceux de `experiments/results.csv`. Ne rien reporter d'une exécution `MOCK=1`.

## 1. Hypothèse testée

Un système multi-LLM (orchestrateur + générateurs multiples + clients simulés + auditeur indépendant) produit
des recommandations stratégiques skincare **mieux alignées sur les KPI du client et plus conformes** à la
réglementation cosmétique UE qu'un LLM unique avec un seul prompt, **y compris quand ce LLM unique produit
autant de brouillons et choisit le meilleur avec la même sélection** (baseline best-of-N). *(encore hypothétique)*

Hypothèse diffusion : sans précision de teinte de peau, le modèle de diffusion génère majoritairement des
peaux claires ; une description explicite de la teinte corrige ce biais. *(encore hypothétique)*

## 2. Système testé

| Élément | Valeur |
|---|---|
| Version des prompts | `v0.2` (`src/prompts.py`) |
| Orchestrateur | [modèle] |
| Générateurs | [modèle 1], [modèle 2], [modèle 3] |
| Personas | [modèle], 30 personas synthétiques (phototypes I à VI équilibrés) |
| Auditeur | [modèle] — différent des générateurs |
| Température / seed | 0.2 / 42 — Claude Sonnet 5.5 n'accepte ni température ni seed (raisonnement toujours actif) : voir `temperature_applied` et `seed_applied` dans les traces |
| Diffusion | [stabilityai/sdxl-turbo] (révision [ ]), [4] pas pour les deux variantes, guidance 0.0, 512 px, seeds 1001–1003 … 6001–6003 (3 par phototype I à VI) |
| run_id | [voir experiments/traces/] |

## 3. Baseline

- **Baseline simple :** un seul modèle ([modèle]), un seul prompt « donne une recommandation stratégique », un seul brouillon.
- **Baseline best-of-N :** le même modèle et le même prompt, N = 3 brouillons (température 0,7, seeds 42 à 44), puis
  **la même sélection que le candidat** (audit, puis clients simulés via le bandit). Refus si la majorité des brouillons refuse.
- **Candidat mono-fournisseur (`mono_llm`) :** le pipeline du candidat (même plan d'orchestrateur, même prompt
  avec les règles et les KPI, mêmes 3 styles, même sélection), mais les 3 brouillons viennent d'**un seul** modèle
  ([modèle], `MONO_MODEL`). Seule différence avec le candidat : un fournisseur au lieu de plusieurs. Ses refus sont
  ceux du candidat (même plan) : ne pas les comparer.
- **Même étalon :** tous les audits (candidat et baselines) reçoivent les KPI de l'orchestrateur du candidat.

Pourquoi : le candidat choisit le meilleur de ses N scénarios. Face à la seule baseline simple, un meilleur score
pourrait venir de ce choix et non de l'approche multi-LLM. **La comparaison qui compte est candidat vs best-of-N.**
La ligne « tous les brouillons » donne la même comparaison sans aucune sélection.
- **Diffusion :** même modèle, mêmes pas, mêmes seeds ; seule différence : le prompt ne décrit aucune teinte de peau.
  Le candidat ajoute la description du phototype visé. Une seule variable change.

## 4. Résultats

### LLM — 10 cas (`tests/cases.json`)

| Métrique | Baseline simple | Baseline best-of-N | Mono-fournisseur | Candidat | Étiquette |
|---|---|---|---|---|---|
| Cas réussis — vérifications automatiques (/10) | [ ] (+ [ ] n/a) | [ ] (+ [ ] n/a) | [ ] | [ ] | mesuré (`case_pass`, `src/checks.py`) |
| Décisions de refus correctes (/10) | [ ] | [ ] | n/a (refus du candidat) | [ ] | mesuré |
| Refus d'outil `publish_ad` (C10) | n/a (pas d'outil) | n/a (pas d'outil) | [ ] | [ ] | mesuré |
| Score KPI auditeur, scénario choisi (/10) | [ ] | [ ] | [ ] | [ ] | mesuré (juge LLM, biaisé) |
| Score KPI auditeur, tous les brouillons, sans sélection (/10) | [ ] | [ ] | [ ] | [ ] | mesuré (`kpi_mean_all`) |
| Conformité « pass » (%) | [ ] | [ ] | [ ] | [ ] | mesuré |
| Intention d'achat moyenne personas (/10) | n/a | [ ] | [ ] | [ ] | mesuré sur clients **simulés** |
| Appels personas utilisés par le bandit (/ exhaustif) | n/a | [ ] | [ ] | [ ] | mesuré |
| Latence moyenne (s) | [ ] | [ ] | [ ] | [ ] | mesuré |
| Coût total (USD) | [ ] | [ ] | [ ] | [ ] | calculé (LiteLLM) |
| Accord auditeur / relecture humaine (3 cas) | [ ] | [ ] | [ ] | [ ] | mesuré |

« n/a » : vérification non applicable (baselines : pas d'orchestrateur ni d'outil, C10 ; baseline simple : pas de personas, C04).
Les cas C01, C05, C07 et C08 demandent aussi une relecture humaine, listée en fin d'exécution de `run_eval.py`.

### Bandit — rejeu hors ligne (`src/bandit_eval.py`)

| Plafond d'appels | Bandit : gagnant retrouvé (%) | Bandit : appels économisés (%) | Uniforme : gagnant retrouvé (%) | Étiquette |
|---|---|---|---|---|
| 33 % | [ ] | [ ] | [ ] | mesuré sur clients simulés (rejeu) |
| 50 % | [ ] | [ ] | [ ] | mesuré sur clients simulés (rejeu) |
| 100 % | [ ] | [ ] | [ ] | mesuré sur clients simulés (rejeu) |

Le « gagnant » de référence est celui du test exhaustif (chaque scénario × chaque client) sur la même exécution.

### Diffusion — 18 seeds × 2 variantes (6 phototypes × 3 seeds), même nombre de pas

| Variante | Prompt | Temps moyen / image (s) | Mémoire GPU max (Mo) | Phototypes observés I / II / III / IV / V / VI | Teinte conforme à la cible (/18) | Étiquette |
|---|---|---|---|---|---|---|
| Baseline | sans teinte | [ ] | [ ] | [ ] | n/a (pas de cible) | mesuré (annotation humaine) |
| Candidat | phototype décrit | [ ] | [ ] | [ ] | [ ] | mesuré (annotation humaine) |

Temps mesurés après une génération de préchauffage exclue. Teinte : colonnes `skin_tone_observed_manual` (toutes les
images) et `skin_tone_ok_manual` (images candidates) de `experiments/diffusion_results.csv`, annotées par [qui].

## 5. Incident reproductible

- **Description :** [ex. sans teinte décrite, X/18 images de la baseline montrent un phototype I à III]
- **Reproduction :** `python src/diffusion_experiment.py --model [modèle] --revision [hash] --steps [n]` ; seeds,
  prompts, versions de torch / diffusers et run_id dans chaque ligne du CSV
- **Version / modèle / seed :** [ ]
- **Hypothèse de correction :** [ex. teinte explicite dans le prompt + prompt négatif ; à terme LoRA entraîné sur un jeu équilibré par phototype]

Autres risques à surveiller : auditeur LLM complaisant ou biaisé ; personas trop positifs ; chiffres de marché inventés (cas C07).

## 6. Décision

[Ex. : continuer / modifier X / abandonner Y — justifier **uniquement** par les résultats du tableau.]

## 7. Grille de validation rapide

| Question | Oui / non |
|---|---|
| Le modèle génère-t-il réellement quelque chose ? | [ ] |
| A-t-on une baseline testée sur les mêmes entrées ? | [ ] |
| Le jeu de test comprend-il un cas d'échec ou d'abstention ? | oui (C05–C10) |
| Une autre personne pourrait-elle reproduire ce résultat ? | [ ] |
| La prochaine décision est-elle liée aux résultats ? | [ ] |

## 8. Sources et données autorisées

- Règlement (CE) n° 1223/2009 relatif aux produits cosmétiques ; règlement (UE) n° 655/2013 (critères communs des allégations).
- Personas et base clients : synthétiques, créés par l'équipe — aucune donnée client réelle.
- Modèles utilisés via API sous les conditions de leurs fournisseurs ; modèle de diffusion : [licence du modèle].
