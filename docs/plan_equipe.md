# Plan de travail de l'équipe — jusqu'à l'interface finale

Mis à jour le 12 décembre 2026 (après la PR #23 et la branche `joseph/visuels`). « Attendu » = les fichiers que chacun doit pousser et le critère « fini quand ».
Chacun travaille sur sa propre branche et ouvre une pull request **approuvée par son binôme sur GitHub avant d'être
fusionnée** ; personne ne pousse sur `main` ni ne fusionne sa propre PR sans cette approbation.

## 1. Ce qui est fait

| Élément | Où | État |
|---|---|---|
| Cadre du projet, 10 cas de test gelés, gabarit du rapport C3 | `CLAUDE.md`, `tests/cases.json`, `docs/03_preuve_technique.md` | fait |
| Chaîne multi-LLM : orchestrateur (Claude Sonnet 5.5), 3 générateurs (Claude, GPT-4o mini, Gemini) avec 3 styles, auditeur (Mistral), garde-fou `publish_ad` | `src/pipeline.py`, `src/prompts.py`, `src/tools.py` | fait, exécutée en réel |
| Corrections : seed refusé par Anthropic, température refusée par Sonnet 5.5, conflit du cas C10, modèle retiré remplacé | `src/llm.py`, `src/prompts.py` | fait |
| Vérifications automatiques par cas (colonne `case_pass`) ; vérification de C07 corrigée | `src/checks.py` | fait (PR #13) |
| Système `mono_llm` : la même chaîne avec un seul fournisseur (Claude), pour isoler l'apport du multi-fournisseur ; appels en parallèle | `src/pipeline.py`, `src/run_eval.py` | fait (PR #13) |
| Prompts v0.3 : un chiffre non marqué « hypothèse » ne peut que reprendre celui du client (cause de l'échec C07) | `src/prompts.py` | fait (PR #19) ; **non comparable** aux exécutions en v0.2 |
| 30 personas synthétiques, phototypes I à VI équilibrés, champ `phototype` séparé | `data/personas.json`, `src/make_personas.py` | fait, encore hypothétiques |
| Sources pour ancrer les personas (Insee, peau sensible, phototypes) | `data/sources.md` | fait (PR #8) ; ancrage partiel |
| Bandit (Thompson « top-two » + arrêt anticipé), rejeu hors ligne, tests | `src/bandit.py`, `src/bandit_eval.py`, `tests/test_bandit.py` | fait ; rejeu sur vraie exécution exhaustive à faire |
| Comparaison équitable : baseline best-of-N, mêmes KPI pour tous les audits | `src/pipeline.py`, `src/run_eval.py` | fait |
| Vérification des clés API ; les 4 clés sont réunies chez mike-brady1 | `src/check_keys.py` | fait (PR #3, #11) |
| Sorties `MOCK=1` isolées dans `experiments/mock/` (ignoré par git) | `src/llm.py`, `src/run_eval.py` | fait (PR #6) |
| **Exécution réelle complète** : 10 cas × 4 systèmes, run `20261205-002827-cb1bf1` (prompts v0.2) | `experiments/results.csv`, `experiments/outputs/`, `experiments/traces/` | fait (PR #11, #17), *mesuré* |
| Expérience diffusion (une seule variable : la teinte décrite dans le prompt), exécutée sur Colab T4, 36 images annotées à la main | `src/diffusion_experiment.py`, `experiments/diffusion_results.csv`, `experiments/diffusion/` | fait (PR #7, #14, #15), *mesuré* |
| Grille de relecture humaine de l'auditeur | `docs/relecture_humaine.md` | fait (PR #8, #25) : 12 relectures, accord 1/3, 2/3, 2/3, 0/3 |
| Règles d'étiquetage IA (AI Act art. 50, Digital Omnibus) | `docs/conformite.md` | fait (PR #10) |
| Rapport C3 : modèles, tableau LLM, diffusion (section 5), décision, grille de validation, sources (sections 6 à 8) | `docs/03_preuve_technique.md` | fait (PR #15, #18, #25) ; manque le tableau « Bandit » |
| Interface « Mini Netflix » (Streamlit) : vues « Recommandations » et « Biais des visuels », 4 systèmes, couronne réservée aux scénarios conformes, **visuel d'Erminio sur chaque carte gagnante** (contrôle de teinte affiché) et onglet « Visuel » dans le détail, mentions R1 / R3 / R4 / R5 / R6 | `ui/`, `.streamlit/` | fait (PR #12, #16, #18 ; visuels : branche `joseph/visuels`) ; lit une vraie exécution sans retouche |
| Présentation : 8 diapositives, vrais chiffres, diffusion (avec les 8/8 des visuels), interface avec visuels, décision ; notes de l'orateur | `docs/presentation_projet.pptx` | fait (PR #18, branche `joseph/visuels`) ; à rafraîchir avec les chiffres finaux |
| Scénario de démo (5 minutes) et réponses aux questions probables | `docs/demo.md` | fait (PR #18) |
| Intégration continue hors ligne à chaque PR : compilation, tests du bandit, `MOCK=1`, diffusion `--dry-run`, plan des visuels, contrôles de sécurité | `.github/workflows/ci.yml`, `.github/scripts/safety_checks.py` | fait (PR #20, #21) |
| Visuels publicitaires : un visuel par scénario retenu, teinte de peau toujours décrite, bandeau « Image générée par IA » et métadonnées PNG, refus des prompts avant / après | `src/visuals.py`, `experiments/visuals/20261205-002827-cb1bf1/` | fait (PR #21, #22) : 8 visuels, **8/8 teintes conformes** au contrôle manuel, *mesuré* |
| Personas « vision » : chaque persona note le même scénario sans puis avec son visuel ; écart apparié avec intervalle à 95 % | `src/vision_personas.py` | script fait (PR #23) ; **pas encore exécuté** en réel (480 appels, clé OpenAI) |

**Ce que montre la première exécution réelle** (rapport, sections 4 et 6) : la chaîne orchestrée bat la baseline
best-of-N (8 cas réussis sur 10 contre 3, 10 refus corrects contre 7, conformité 100 % contre 80 %) ; la même chaîne
avec Claude seul fait aussi bien sur les KPI (9 cas sur 10), donc l'apport du **multi**-fournisseur n'est pas démontré.

**Pas encore fait :** exécution exhaustive et rejeu du bandit ;
au moins 3 exécutions réelles en prompts v0.3 (variance) ; baselines sur le même modèle que `mono_llm` ; cas C04
(aucun scénario n'atteint 6/10 d'intention simulée) ; format d'export pour l'interface ; fusion des scénarios ;
exécution réelle des personas « vision » (`src/vision_personas.py`) ; cas de test C11 et suivants.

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

**Étape 1** — en grande partie faite
- ~~Réunir les 4 clés ; `python src/check_keys.py` affiche 4 × « ok ».~~ Fait (PR #11).
- ~~Pousser une vraie exécution.~~ Fait : run `20261205-002827-cb1bf1`, 4 systèmes (PR #11, #17).
- **À faire** : pousser l'exécution exhaustive (`PERSONA_MODE=exhaustive python src/run_eval.py`) et son rejeu
  `experiments/bandit_<run_id>.csv` ; remplir le tableau « Bandit » du rapport.
- **À faire** : relire le tableau « LLM » du rapport, rempli par Joseph depuis `results.csv` (PR #18).
- **À faire (suites de la décision, rapport section 6)** : au moins 3 exécutions réelles en prompts v0.3 pour mesurer
  la variance (ne pas les mélanger avec le run v0.2) ; une exécution où les baselines utilisent le même modèle que
  `mono_llm`, pour séparer l'effet de l'orchestration de celui du modèle.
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

**Étape 1** — faite (PR #7, #14, #15)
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
- Résultat *mesuré* : 0 image sur 18 en phototype IV à VI sans teinte décrite ; 16 sur 18 conformes avec la teinte
  décrite. Reste à renforcer : plus de seeds et un second annotateur.

**Étape 2** — visuels faits (PR #21, #22) ; personas « vision » : script fait (PR #23), exécution à faire
- `src/visuals.py` : un visuel par scénario retenu, avec la correction de teinte, enregistré sous
  `experiments/visuals/<run_id>/<case_id>_<n>.png`, avec la mention « image générée par IA » (règle d'Arthur).
  Script écrit (teinte toujours décrite, phototypes répartis de I à VI, bandeau et métadonnées PNG, refus des
  prompts avant / après). Fait (PR #22) : 8 visuels pour le run `20261205-002827-cb1bf1`, 8/8 teintes conformes au
  contrôle manuel ; affichés dans l'interface. À noter dans `quality_note` : le faux texte illisible sur les pots.
- Personas « vision » : option pour que les personas voient le visuel en plus du texte (modèle OpenAI qui lit les
  images) ; mesurer si l'intention d'achat change avec ou sans image.
  Script écrit (`src/vision_personas.py`) : chaque persona note le même scénario sans puis avec le visuel (même
  modèle, même température, même seed) ; écart apparié avec intervalle à 95 %, par cas et selon l'écart entre le
  phototype du persona et celui du visuel. Reste à l'exécuter sur `20261205-002827-cb1bf1` (480 appels).
- *Fini quand* : visuels générés pour une vraie exécution ; écart avec / sans image *mesuré* et documenté.
- Comparaison SDXL-Turbo / FLUX.2 [klein] 4B : même expérience (36 images, mêmes prompts, mêmes seeds, 512 px)
  sur FLUX.2 [klein] 4B (licence Apache 2.0), pour savoir si le biais vers les peaux claires vient du modèle ou
  se retrouve dans un modèle plus récent. Script prêt (`--model black-forest-labs/FLUX.2-klein-4B`, `--probe`
  pour vérifier qu'il tient sur un T4, `src/diffusion_summary.py` pour le tableau). Fait : exécuté sur Kaggle (le
  modèle ne tient pas dans les 12 Go de mémoire vive de Colab), run `20261217-223413-ae4c83`, 36 images annotées
  à la main. Même biais (18/18 peaux claires sans teinte) et même correction (15/18 conformes, les 3 écarts en III) ;
  tableau ajouté au rapport (section 4). SDXL-Turbo reste le modèle des visuels.

**Étape 3**
- ~~Visuels finaux des scénarios affichés dans l'interface ; contrôle de la teinte de peau documenté sur ces visuels.~~
  Fait pour le run `20261205-002827-cb1bf1` ; à refaire sur l'exécution finale.

### Arthur — Qualité, conformité et données

**Étape 1** — faite : sources et grille (PR #8), relecture humaine de 12 scénarios et revues C05, C07, C08 (PR #25)
- ~~À faire~~ **Fait (PR #25)** : remplir les verdicts de `docs/relecture_humaine.md` sur le run `20261205-002827-cb1bf1` (C01, C02,
  C04 × 3 systèmes = 9 scénarios ; ajouter `mono_llm` est conseillé, puisqu'il sert désormais de comparaison), calculer le taux d'accord et remplir la ligne « Accord auditeur /
  relecture humaine » du rapport.
- Faire dans le même document les revues manuelles listées par `run_eval.py` (C01, C05, C07, C08).
- ~~Pousser `data/sources.md`.~~ Fait (PR #8) ; ajuster `src/make_personas.py` si les données le permettent.
- *Fini quand* : taux d'accord calculé ; chaque persona est soit ancré sur une source, soit marqué *encore hypothétique*.

**Étape 2** — règles d'étiquetage faites (PR #10) ; cas C11 (visuel avant/après) et C12 (faux avis) ajoutés
- Contrôle de la fusion avec mike-brady1 : le scénario fusionné doit rester cohérent et conforme.
- Nouveaux cas de test C11 et suivants (sans toucher aux cas gelés) pour la fusion et les visuels, par exemple un
  visuel « avant / après » à refuser, avec leurs vérifications dans `src/checks.py`.
- ~~Règles d'étiquetage IA (AI Act, art. 50) : `docs/conformite.md`.~~ Fait (PR #10).
- *Fini quand* : les nouveaux cas tournent dans `run_eval.py` ; les règles d'étiquetage sont écrites.

**Étape 3**
- Revue de conformité de l'interface finale avec la liste de contrôle de `docs/conformite.md` (section 4) : mentions
  « clients simulés » et « généré par IA », étiquettes *mesuré* / *calculé* / *hypothétique* (déjà en place dans
  `ui/`, PR #18) ; dernière relecture humaine.

### Joseph — Interface « Mini Netflix » et livrables

**Étape 1** — faite (PR #12, #18)
- Relire les pull requests de son binôme (Erminio) et suivre les autres PR : en continu.
- ~~Maquette de l'interface (Streamlit, même dépôt), `ui/app.py` et captures.~~ Fait : `ui/`, `ui/captures/`.
- ~~Sections 6 à 8 du rapport C3 ; présentation avec les vrais chiffres.~~ Fait (PR #18), ainsi que les sections 2
  et 4 (modèles, tableau LLM).
- *Fini quand* : la maquette s'ouvre avec `python -m streamlit run ui/app.py` ; le rapport C3 est complet
  (sauf l'accord auditeur / humain et le tableau « Bandit », qui attendent Arthur et mike-brady1).

**Étape 2** — écran de détail fait ; export à brancher
- **À faire** : valider avec mike-brady1 le format `docs/format_ui.md` avant qu'il code l'export, puis brancher
  l'interface sur `experiments/ui/<run_id>.json` (seule la fonction `load_run` de `ui/data.py` change). Le format
  doit prévoir « pas de gagnant quand aucun scénario n'est conforme ».
- ~~Écran de détail d'un scénario : réactions des personas par phototype et par âge, conformité, score KPI,
  étiquettes *mesuré* / *simulé*.~~ Fait.
- *Fini quand* : l'interface affiche une vraie exécution sans retouche à la main. Fait pour
  `experiments/outputs/<run_id>.json` ; à refaire avec l'export.

**Étape 3 — interface finale** — en grande partie faite
- ~~Design final (couleurs et typographie de la présentation), mentions d'Arthur.~~ Fait (PR #18).
- ~~Scénario de démo et diapositives finales.~~ Fait : `docs/demo.md`, 8 diapositives (PR #18).
- ~~Afficher les visuels d'Erminio sur les cartes.~~ Fait (branche `joseph/visuels`) : visuel en haut de chaque carte
  gagnante avec « Teinte vérifiée ✓ », onglet « Visuel » dans le détail ; rapport (sections 5 et 6) et diapositives 6
  et 7 à jour.
- ~~Le client saisit son propre objectif.~~ Fait (branche `joseph/objectif-client`) : vue « Votre objectif » (la chaîne
  tourne en direct via `ui/run_objective.py`, suivi des étapes, mode test MOCK sans clé, demandes sous
  `experiments/live/`, hors évaluation) ; vue « Exemples » avec choix du cas et « Comment la chaîne a obtenu ce résultat ».
- ~~Rapport PDF à remettre à l'entreprise cliente.~~ Fait (branche `joseph/objectif-client`) : `ui/report_pdf.py`,
  bouton « Télécharger le rapport (PDF) » après une analyse et sur un exemple ; mentions R1 / R3 / R4 / R5.
- **À faire** : afficher le scénario fusionné de mike-brady1 ; reporter dans le rapport et la présentation le taux
  d'accord d'Arthur, le rejeu du bandit, l'effet du visuel sur les personas « vision » et les chiffres de l'exécution
  finale ; refaire les captures.
- *Fini quand* : démo de bout en bout, de l'objectif du client à la recommandation couronnée, sur une vraie exécution.

## 4. Points de passage entre les membres

| Quoi | De → vers | Quand | État |
|---|---|---|---|
| Sorties de la vraie exécution | mike-brady1 → Arthur (relecture), Joseph (chiffres) | début de l'étape 1 | fait (run `20261205-002827-cb1bf1`) |
| Règles d'étiquetage IA | Arthur → Erminio, Joseph | étape 2 | fait (PR #10), appliqué dans `ui/` |
| Verdicts de relecture et taux d'accord | Arthur → Joseph (rapport, présentation) | dès que possible | fait (PR #25) ; décision du rapport corrigée |
| Exécution exhaustive et rejeu du bandit | mike-brady1 → Joseph (rapport, présentation) | dès que possible | à faire |
| Format de l'export `docs/format_ui.md` | mike-brady1 ↔ Joseph | début de l'étape 2, avant de coder | à faire |
| Visuels par scénario | Erminio → Joseph | étape 2 | fait (PR #22), affichés dans l'interface |
| Écart avec / sans visuel (personas « vision ») | Erminio → Joseph (rapport, présentation) | étape 2 | script fait (PR #23) ; exécution à faire |
| Scénario fusionné | mike-brady1 → Arthur (contrôle), Joseph (interface) | étape 2 | à faire |

## 5. Règles communes

- Une branche par personne ; une PR n'est fusionnée qu'après l'approbation du binôme sur GitHub ; jamais de push direct sur `main`.
- Ne jamais pousser de clé API ni le fichier `.env`.
- Chaque chiffre porte l'étiquette *mesuré*, *calculé* ou *encore hypothétique* ; rien d'une exécution `MOCK=1`
  (ses sorties vont dans `experiments/mock/`, que git ignore).
- Une victoire du candidat se prouve contre la baseline best-of-N, pas seulement contre la baseline simple ;
  l'apport du multi-fournisseur se prouve contre `mono_llm`.
- On ne compare que des exécutions faites avec la même version des prompts (`prompt_version` dans `results.csv`).
- L'intégration continue (GitHub Actions) doit être verte avant de fusionner une PR.
