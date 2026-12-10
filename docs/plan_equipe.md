# Plan de travail de l'équipe — jusqu'à l'interface finale

Mis à jour le 4 décembre 2026. « Attendu » = les fichiers que chacun doit pousser et le critère « fini quand ».
Chacun travaille sur sa propre branche et ouvre une pull request **approuvée par son binôme sur GitHub avant d'être
fusionnée** ; personne ne pousse sur `main` ni ne fusionne sa propre PR sans cette approbation.

## 1. Ce qui est fait

| Élément | Où | État |
|---|---|---|
| Cadre du projet, 10 cas de test gelés, gabarit du rapport C3 | `CLAUDE.md`, `tests/cases.json`, `docs/03_preuve_technique.md` | fait |
| Chaîne multi-LLM : orchestrateur (Claude Sonnet 5.5), 3 générateurs (Claude, GPT-4o mini, Gemini) avec 3 styles, auditeur (Mistral), garde-fou `publish_ad` | `src/pipeline.py`, `src/prompts.py`, `src/tools.py` | fait, testé hors ligne seulement |
| Corrections : seed refusé par Anthropic, température refusée par Sonnet 5.5, conflit du cas C10, modèle retiré remplacé | `src/llm.py`, `src/prompts.py` | fait |
| Vérifications automatiques par cas (colonne `case_pass`) | `src/checks.py` | fait |
| 30 personas synthétiques, phototypes I à VI équilibrés | `data/personas.json`, `src/make_personas.py` | fait, encore hypothétiques |
| Bandit (Thompson « top-two » + arrêt anticipé), rejeu hors ligne, tests | `src/bandit.py`, `src/bandit_eval.py`, `tests/test_bandit.py` | fait, *calculé* sur données synthétiques |
| Comparaison équitable : baseline best-of-N, mêmes KPI pour tous les audits | `src/pipeline.py`, `src/run_eval.py` | fait |
| Vérification des clés API, arrêt d'une exécution s'il manque une clé | `src/check_keys.py` | fait (PR #3 fusionnée) |
| Correctifs de l'audit du 4 décembre : sorties `MOCK=1` isolées dans `experiments/mock/` (ignoré par git), champ `phototype` séparé pour chaque persona | `src/llm.py`, `src/run_eval.py`, `src/make_personas.py` | fait |
| Présentation de 6 diapositives (projet + analyse de marché sourcée) | `docs/presentation_projet.pptx` | fait, chiffres du projet à ajouter |
| Script de l'expérience diffusion corrigé : une seule variable (le prompt), 6 phototypes × 3 seeds, préchauffage exclu, versions notées | `src/diffusion_experiment.py` | fait (PR #7) |
| Expérience diffusion exécutée (Colab T4) et 36 images annotées à la main ; tableau « Diffusion » et section 5 du rapport remplis | `experiments/diffusion_results.csv`, `experiments/diffusion/`, `docs/03_preuve_technique.md` | fait (PR #14 et suivante), *mesuré* |
| Comptes API | Anthropic : mike-brady1 · Google : Joseph · OpenAI : Erminio · Mistral : Arthur | ouverts ; les 4 clés restent à réunir chez mike-brady1 |

**Pas encore fait :** aucune exécution réelle (donc aucun résultat *mesuré*), expérience diffusion, relecture humaine
de l'auditeur, fusion des scénarios, personas « vision », ancrage des personas sur des données de marché, interface
« Mini Netflix ».

## 2. Qui fait quoi

Chacun prend la partie de la chaîne que son fournisseur alimente.

| Personne | Rôle | Fournisseur | Binôme (relit ses PR) |
|---|---|---|---|
| mike-brady1 | Évaluation et chaîne LLM | Anthropic (orchestrateur) | Arthur |
| Erminio | Visuels, biais et personas « vision » | OpenAI (personas) | Joseph |
| Arthur | Qualité, conformité et données | Mistral (auditeur) | mike-brady1 |
| Joseph | Interface « Mini Netflix » et livrables | Google (générateur « marque ») | Erminio |

## 3. Ce que chacun doit pousser

Trois étapes, à caler sur les dates du cours :
- **Étape 1 — Preuve C3** : premiers résultats *mesurés*.
- **Étape 2 — Chaîne complète** : fusion, visuels par scénario, personas qui voient les visuels, format d'export pour l'interface.
- **Étape 3 — Interface finale** : « Mini Netflix » branchée sur une vraie exécution, démo.

### mike-brady1 — Évaluation et chaîne LLM

**Étape 1**
- Réunir les 4 clés dans son `.env` ; `python src/check_keys.py` affiche 4 × « ok ».
- Pousser une vraie exécution : `experiments/results.csv`, `experiments/outputs/<run_id>.json`, `experiments/traces/<run_id>.jsonl`.
- Pousser l'exécution exhaustive (`PERSONA_MODE=exhaustive python src/run_eval.py`) et son rejeu `experiments/bandit_<run_id>.csv`.
- Remplir les tableaux « LLM » et « Bandit » de `docs/03_preuve_technique.md`.
- *Fini quand* : tableaux remplis avec des chiffres *mesurés* ; la comparaison candidat vs best-of-N est lisible.

**Étape 2**
- Écrire `docs/format_ui.md` (format de l'export pour l'interface), **validé avec Joseph avant de coder**, puis
  `src/export_ui.py` → `experiments/ui/<run_id>.json` : scénarios classés, comment / qui / chiffres, scores,
  conformité, réactions des personas (avec leurs champs `phototype` et `age`, pour les regrouper), gagnant.
- Étape de fusion (`src/merge.py`, appelée par `pipeline.py`) : fusionner les 2 meilleurs scénarios conformes,
  ré-auditer et re-tester le résultat sur les personas, le comparer au meilleur scénario seul.
- *Fini quand* : `MOCK=1` et une vraie exécution produisent l'export ; l'effet de la fusion est *mesuré* (gagne, perd ou égal).

**Étape 3**
- Exécution finale (fusion, visuels, personas « vision ») et son export pour l'interface ; chiffres finaux dans le rapport et la présentation.

### Erminio — Visuels, biais et personas « vision »

**Étape 1**
- Correction de `src/diffusion_experiment.py` : fait (PR #7). Une seule variable change (le prompt, avec ou sans
  teinte décrite) ; 6 phototypes × 3 seeds = 36 images ; pas de teinte « cible » pour la baseline ; préchauffage
  exclu des temps ; versions de `torch`, `diffusers` et révision du modèle notées dans le CSV.
- Exécuter sur Colab (GPU T4) : `python src/diffusion_experiment.py --model stabilityai/sdxl-turbo --revision <hash>`.
- Annoter `experiments/diffusion_results.csv` : `skin_tone_observed_manual` (phototype vu, toutes les images),
  `skin_tone_ok_manual` (images du candidat) et `quality_note` ; pousser le CSV et les images
  `experiments/diffusion/<run_id>/`.
- Remplir le tableau « Diffusion » du rapport (déjà adapté au nouveau protocole) et rédiger la section 5
  (incident reproductible + hypothèse de correction).
- *Fini quand* : quelqu'un d'autre reproduit l'incident avec la commande et les seeds notées.

**Étape 2**
- `src/visuals.py` : un visuel par scénario retenu, avec la correction de teinte, enregistré sous
  `experiments/visuals/<run_id>/<case_id>_<n>.png`, avec la mention « image générée par IA » (règle d'Arthur).
  Script écrit (teinte toujours décrite, phototypes répartis de I à VI, bandeau et métadonnées PNG, refus des
  prompts avant / après) ; reste à l'exécuter sur Colab pour la dernière vraie exécution et à contrôler la teinte
  de chaque visuel à la main (colonnes de `visuals.csv`).
- Personas « vision » : option pour que les personas voient le visuel en plus du texte (modèle OpenAI qui lit les
  images) ; mesurer si l'intention d'achat change avec ou sans image.
  Script écrit (`src/vision_personas.py`) : chaque persona note le même scénario sans puis avec le visuel (même
  modèle, même température, même seed) ; écart apparié avec intervalle à 95 %, par cas et selon l'écart entre le
  phototype du persona et celui du visuel. Reste à l'exécuter sur `20261205-002827-cb1bf1` (480 appels).
- *Fini quand* : visuels générés pour une vraie exécution ; écart avec / sans image *mesuré* et documenté.

**Étape 3**
- Visuels finaux des scénarios affichés dans l'interface ; contrôle de la teinte de peau documenté sur ces visuels.

### Arthur — Qualité, conformité et données

**Étape 1**
- Relire 3 sorties de l'auditeur issues de l'exécution de mike-brady1 ; pousser `docs/relecture_humaine.md` (grille,
  verdicts, taux d'accord) et remplir la ligne « Accord auditeur / relecture humaine » du rapport.
- Faire dans le même document les revues manuelles listées par `run_eval.py` (C01, C05, C07, C08).
- Pousser `data/sources.md` : données de marché autorisées et citées pour ancrer les personas ; ajuster
  `src/make_personas.py` si les données le permettent.
- En attendant les sorties : commencer par les sources et la grille de relecture.
- *Fini quand* : taux d'accord calculé ; chaque persona est soit ancré sur une source, soit marqué *encore hypothétique*.

**Étape 2**
- Contrôle de la fusion avec mike-brady1 : le scénario fusionné doit rester cohérent et conforme.
- Nouveaux cas de test C11 et suivants (sans toucher aux cas gelés) pour la fusion et les visuels, par exemple un
  visuel « avant / après » à refuser, avec leurs vérifications dans `src/checks.py`.
- Règles d'étiquetage IA (AI Act, art. 50) pour les visuels et les textes affichés : `docs/conformite.md`.
- *Fini quand* : les nouveaux cas tournent dans `run_eval.py` ; les règles d'étiquetage sont écrites.

**Étape 3**
- Revue de conformité de l'interface finale : mentions « clients simulés » et « généré par IA », étiquettes
  *mesuré* / *calculé* / *hypothétique* ; dernière relecture humaine.

### Joseph — Interface « Mini Netflix » et livrables

**Étape 1**
- Relire les pull requests ouvertes de l'équipe et les fusionner avec un deuxième relecteur.
- Maquette de l'interface sur les sorties de `MOCK=1 python src/run_eval.py`, écrites dans `experiments/mock/`
  (ignoré par git, aucune clé nécessaire) : cartes
  *comment* / *qui* / *chiffre*, couronne pour le gagnant. Proposition : Streamlit (Python, même dépôt).
  Pousser `ui/app.py` et une capture d'écran.
- Rédiger les sections 6 à 8 du rapport C3 ; mettre à jour `docs/presentation_projet.pptx` avec les vrais chiffres.
- *Fini quand* : la maquette s'ouvre avec `streamlit run ui/app.py` ; le rapport C3 est complet.

**Étape 2**
- Valider avec mike-brady1 le format `docs/format_ui.md`, puis brancher l'interface sur `experiments/ui/<run_id>.json`.
- Écran de détail d'un scénario : réactions des personas par phototype et par âge, conformité, score KPI, étiquettes *mesuré* / *simulé*.
- *Fini quand* : l'interface affiche une vraie exécution sans retouche à la main.

**Étape 3 — interface finale**
- Design final (couleurs et typographie de la présentation), visuels d'Erminio sur les cartes, scénario fusionné, mentions d'Arthur.
- Scénario de démo et diapositives finales.
- *Fini quand* : démo de bout en bout, de l'objectif du client à la recommandation couronnée, sur une vraie exécution.

## 4. Points de passage entre les membres

| Quoi | De → vers | Quand |
|---|---|---|
| Sorties de la vraie exécution | mike-brady1 → Arthur (relecture), Joseph (chiffres) | début de l'étape 1 |
| Format de l'export `docs/format_ui.md` | mike-brady1 ↔ Joseph | début de l'étape 2, avant de coder |
| Visuels par scénario | Erminio → Joseph | étape 2 |
| Règles d'étiquetage IA | Arthur → Erminio, Joseph | étape 2 |

## 5. Règles communes

- Une branche par personne ; une PR n'est fusionnée qu'après l'approbation du binôme sur GitHub ; jamais de push direct sur `main`.
- Ne jamais pousser de clé API ni le fichier `.env`.
- Chaque chiffre porte l'étiquette *mesuré*, *calculé* ou *encore hypothétique* ; rien d'une exécution `MOCK=1`
  (ses sorties vont dans `experiments/mock/`, que git ignore).
- Une victoire du candidat se prouve contre la baseline best-of-N, pas seulement contre la baseline simple.
