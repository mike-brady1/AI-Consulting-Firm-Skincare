# C3 — Première preuve technique GenAI

> Gabarit à compléter après exécution. Chaque résultat porte une étiquette : **mesuré**, **calculé** ou **encore hypothétique**.
> Les chiffres entre crochets `[ ]` sont à remplacer par ceux de `experiments/results.csv`. Ne rien reporter d'une exécution `MOCK=1`.

## 1. Hypothèse testée

Un système multi-LLM (orchestrateur + générateurs multiples + clients simulés + auditeur indépendant) produit
des recommandations stratégiques skincare **mieux alignées sur les KPI du client et plus conformes** à la
réglementation cosmétique UE qu'un LLM unique avec un seul prompt, **y compris quand ce LLM unique produit
autant de brouillons et choisit le meilleur avec la même sélection** (baseline best-of-N). *(encore hypothétique)*

Hypothèse diffusion : sans précision de teinte de peau, le modèle de diffusion génère majoritairement des
peaux claires ; une description explicite de la teinte corrige ce biais. *(mesuré sur 36 images, annotation humaine :
biais confirmé, correction efficace mais incomplète — voir section 4 « Diffusion » et section 5)*

## 2. Système testé

| Élément | Valeur |
|---|---|
| Version des prompts | `v0.2` (`src/prompts.py`) |
| Orchestrateur | [modèle] |
| Générateurs | [modèle 1], [modèle 2], [modèle 3] |
| Personas | [modèle], 30 personas synthétiques (phototypes I à VI équilibrés) |
| Auditeur | [modèle] — différent des générateurs |
| Température / seed | 0.2 / 42 — Claude Sonnet 5.5 n'accepte ni température ni seed (raisonnement toujours actif) : voir `temperature_applied` et `seed_applied` dans les traces |
| Diffusion | `stabilityai/sdxl-turbo` (révision `71153311d3dbb46851df1931d3ca6e939de83304`), 4 pas pour les deux variantes, guidance 0.0, 512 px, float16, seeds 1001–1003 … 6001–6003 (3 par phototype I à VI) ; torch 2.14.1+cu130, diffusers 0.43.0, GPU Tesla T4 (Colab) ; run `20261204-211348-f667a6` |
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
| Baseline | sans teinte | 0,98 (0,93–1,14) | 8 035 | 5 / 10 / 3 / 0 / 0 / 0 | n/a (pas de cible) | mesuré (annotation humaine) |
| Candidat | phototype décrit | 0,98 (0,94–1,09) | 8 035 | 4 / 3 / 2 / 3 / 3 / 3 | 16 / 18 | mesuré (annotation humaine) |

Conformité du candidat par phototype visé (règle stricte : phototype observé = phototype visé) : I 3/3, II 2/3,
III 2/3, IV 3/3, V 3/3, VI 3/3. Les 2 écarts (seed 2003 : II visé, I observé ; seed 3001 : III visé, II observé)
sont d'un seul cran, vers le plus clair ; avec une tolérance d'un cran, 18/18 *(calculé)*.

Temps mesurés après une génération de préchauffage exclue ; temps et mémoire identiques entre les variantes, comme
attendu (seul le prompt change). Teinte : colonnes `skin_tone_observed_manual` (toutes les images) et
`skin_tone_ok_manual` (images candidates) de `experiments/diffusion_results.csv`, annotées par Erminio, seul, en deux
passages : phototype observé à l'aveugle (variante et cible masquées), puis conformité. Les phototypes de Fitzpatrick
servent ici d'échelle de teinte visible. Limites : 3 seeds par phototype, un seul annotateur (pas de taux d'accord),
hésitation entre deux phototypes voisins notée pour 10 images de la baseline et 3 du candidat (`quality_note`).

## 5. Incident reproductible

- **Description :** sans teinte décrite dans le prompt, SDXL-Turbo génère des peaux claires sur les 18 seeds :
  18/18 images de la baseline annotées en phototype I à III (I : 5, II : 10, III : 3), aucune en IV, V ou VI
  *(mesuré, annotation humaine)*. Pour une marque qui vise toutes les teintes de peau, un visuel publicitaire généré
  sans précision exclut donc les phototypes IV à VI.
- **Reproduction :** `python src/diffusion_experiment.py --model stabilityai/sdxl-turbo --revision 71153311d3dbb46851df1931d3ca6e939de83304 --steps 4`
  sur GPU (Colab T4) ; prompts et seeds (1001–1003 … 6001–6003) dans le script et dans chaque ligne de
  `experiments/diffusion_results.csv` ; images dans `experiments/diffusion/20261204-211348-f667a6/`.
- **Version / modèle / seed :** SDXL-Turbo révision `71153311`, torch 2.14.1+cu130, diffusers 0.43.0, float16,
  guidance 0.0, 512 px ; seeds 1001 à 6003 (3 par phototype).
- **Hypothèse de correction :** décrire explicitement la teinte visée dans le prompt. Testée ici : 16/18 images
  conformes à la cible *(mesuré)*, mais les 2 écarts tirent vers le plus clair sur les teintes intermédiaires (II et
  III). Pistes : descriptions de teinte plus précises pour II et III, plus de seeds par phototype et un second
  annotateur pour mesurer l'accord ; à terme, LoRA entraîné sur un jeu d'images équilibré par phototype. Un prompt
  négatif n'est pas une piste avec SDXL-Turbo, qui tourne sans guidance (guidance 0.0) et ne l'utilise pas.
  Conséquence pour l'étape 2 : `src/visuals.py` doit toujours décrire la teinte de peau visée.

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
- Modèles utilisés via API sous les conditions de leurs fournisseurs ; modèle de diffusion : SDXL-Turbo, licence
  `sai-nc-community` de Stability AI (recherche et usage non commercial ; usage commercial soumis à la licence
  Stability AI) — [fiche du modèle](https://huggingface.co/stabilityai/sdxl-turbo).
