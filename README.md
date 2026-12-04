# AI Consulting Firm — Skincare

Cabinet de conseil IA multi-LLM pour une marque de skincare : à partir des objectifs du client, le système
génère plusieurs scénarios stratégiques, les teste sur une base de clients simulés, les audite par rapport
aux KPI et recommande le meilleur scénario (ou une fusion de plusieurs).

**Dépôt :** https://github.com/mike-brady1/AI-Consulting-Firm-Skincare

## Architecture

Schéma complet (Whiteboard) : https://claude.ai/artifact/VgJqsrKfx9WbgWsxbmCYca — contexte pour Claude Code : `CLAUDE.md`.

```
Objectifs client ─► Orchestrateur (MT) ─► Générateurs (multi-LLM) ─► Auditeur (LLM différent : KPI + conformité UE)
                                                                                 │ scénarios conformes
          Base clients synthétique (30) ─► Personas simulés ◄── Bandit (Thompson) ◄─┘
                                                │ réactions
                    Mini Netflix ◄─ Fusion ◄─ Meilleur scénario          Visuels (diffusion) : expérience à part
```

| Rôle | Type | Statut C3 |
|---|---|---|
| Orchestrateur | LLM | implémenté (`src/pipeline.py`) |
| Générateurs de scénarios (2–3 LLM, styles différents) | Multi-LLM | implémenté |
| Personas clients simulés | LLM | implémenté (30 personas, phototypes I à VI équilibrés, `data/personas.json`) |
| Auditeur (KPI + allégations cosmétiques UE) | LLM | implémenté |
| Outil `publish_ad` (validation humaine obligatoire) | Agent / outil | implémenté (refus systématique) |
| Visuels publicitaires | Diffusion | script d'expérience (`src/diffusion_experiment.py`) |
| Bandit (Thompson sampling « top-two » + arrêt anticipé) | Algorithme classique | implémenté (`src/bandit.py`) |
| Fusion de scénarios, interface « Mini Netflix » | — | prochaines séances |

## Lancer la preuve technique (C3)

```bash
pip install -r requirements.txt
cp .env.example .env          # puis renseigner les clés API (ne jamais commiter .env)
python src/check_keys.py      # un appel minuscule par fournisseur : ok / manquante / erreur, pour chaque clé

MOCK=1 python src/run_eval.py # test de plomberie hors ligne : résultats NON valides
python src/run_eval.py        # vraie exécution : candidat, baseline simple et baseline best-of-N sur tests/cases.json

python src/diffusion_experiment.py --model stabilityai/sdxl-turbo   # GPU recommandé (Colab T4)
```

## Comparaison équitable : baseline best-of-N

Le candidat produit 3 scénarios et garde le meilleur. Face à un LLM unique qui ne produit qu'un brouillon, un meilleur
score pourrait venir de ce choix et non de l'approche multi-LLM. `run_eval.py` compare donc trois systèmes :

| Système | Brouillons | Sélection |
|---|---|---|
| `baseline` | 1 (un modèle, un prompt) | aucune |
| `baseline_bon` | 3 (même modèle et prompt, température 0,7, seeds 42 à 44) | **la même que le candidat** (audit, puis bandit sur les clients simulés) |
| `candidate` | 3 (3 fournisseurs, 3 styles, KPI de l'orchestrateur) | audit, puis bandit |

Tous les audits reçoivent les KPI de l'orchestrateur (même étalon). **La comparaison qui compte est `candidate` vs
`baseline_bon`** ; la colonne `kpi_mean_all` (score moyen de tous les brouillons, avant sélection) donne la même
comparaison sans aucun choix. Réglages : `BON_N`, `BON_TEMPERATURE` dans `.env`.

## Bandit : tester moins de clients, trouver le même gagnant

Chaque scénario conforme est un « bras » ; un tirage = un client simulé qui lit le scénario
(récompense = (score KPI de l'auditeur + intention d'achat) / 20). Le bandit (`src/bandit.py`) teste chaque
scénario sur 3 clients, puis envoie les clients suivants aux scénarios les plus prometteurs (Thompson sampling
« top-two ») et s'arrête dès que le gagnant est probable à 95 %, ou au bout de `PERSONA_BUDGET` appels (30 par défaut,
contre 90 pour tout tester : 3 scénarios × 30 clients). Les scénarios non conformes ne consomment aucun appel.

```bash
python tests/test_bandit.py                                   # tests sur données synthétiques (sans clé API)
PERSONA_MODE=exhaustive python src/run_eval.py                # référence : chaque scénario × chaque client
python src/bandit_eval.py experiments/outputs/<run_id>.json   # rejeu hors ligne : bandit vs répartition uniforme
```

Le rejeu mesure, sur les réactions enregistrées, combien de fois le bandit retrouve le gagnant du test exhaustif et
combien d'appels il économise, face à une répartition uniforme avec la même règle d'arrêt.
Sur données synthétiques (`tests/test_bandit.py`, *calculé*), les deux méthodes trouvent le gagnant dans 80 à 99 %
des cas avec 14 à 25 appels au lieu de 90 ; le bandit fait aussi bien ou un peu mieux (0 à 4 points). L'essentiel de
l'économie vient de l'arrêt anticipé. Résultat réel : *encore hypothétique* jusqu'au rejeu sur une vraie exécution.
Pour régénérer la base de clients : `python src/make_personas.py --n 30 --seed 2026`.

## Fournisseurs et clés API

Quatre fournisseurs, un compte (et une clé) par fournisseur : les crédits s'achètent par fournisseur, pas par modèle.

| Fournisseur | Modèle (`.env.example`) | Rôles | Clé | Compte détenu par |
|---|---|---|---|---|
| Anthropic | `claude-sonnet-5-5` | orchestrateur, générateur « croissance » | `ANTHROPIC_API_KEY` | mike-brady1 |
| OpenAI | `gpt-4o-mini` | générateur « coûts », personas, baseline | `OPENAI_API_KEY` | Erminio |
| Google | `gemini-flash-latest` | générateur « marque » | `GEMINI_API_KEY` | Joseph |
| Mistral | `mistral-large-latest` | auditeur (différent de tous les générateurs) | `MISTRAL_API_KEY` | Arthur |

**Une exécution réelle a besoin des quatre clés dans le même `.env`** : chaque cas appelle les quatre fournisseurs.
`run_eval.py` s'arrête avant tout appel s'il en manque une.

1. Chacun vérifie d'abord sa propre clé : mettre uniquement sa clé dans `.env`, lancer `python src/check_keys.py`,
   et obtenir « ok » sur sa ligne (les trois autres s'affichent « missing », c'est normal).
2. La personne qui lance les exécutions (Membre 1) réunit ensuite les quatre clés. Le plus sûr : chaque détenteur
   l'invite comme membre de son organisation ou projet sur la plateforme du fournisseur, et elle crée sa propre clé.
   Sinon, transmettre la clé par un gestionnaire de mots de passe, **jamais** par chat, e-mail, capture d'écran ou
   dans le dépôt. Fixer une limite de dépenses sur chaque compte quand la plateforme le permet.
3. `python src/check_keys.py` doit afficher « ok » sur les quatre lignes avant `python src/run_eval.py`.

Pour revenir à trois fournisseurs, retirer l'entrée `gemini/...` de `GENERATOR_MODELS`.
Les alias `...-latest` évoluent : la version réellement utilisée est notée dans les traces (`model_served`).

## Où sont les preuves

| Livrable demandé | Fichier |
|---|---|
| Cas de test gelés (10) | `tests/cases.json` |
| Résultats baseline vs candidat | `experiments/results.csv` |
| Vérifications automatiques par cas (colonnes `case_pass`, `checks`) | `src/checks.py` |
| Résultats diffusion (seed, steps, temps, mémoire) | `experiments/diffusion_results.csv`, images dans `experiments/diffusion/` |
| Traces (modèle, prompt, version, seed, latence, coût) | `experiments/traces/<run_id>.jsonl` |
| Sorties complètes | `experiments/outputs/<run_id>.json` |
| Rejeu du bandit (gagnant retrouvé, appels économisés) | `experiments/bandit_<run_id>.csv` |
| Document de preuve technique | `docs/03_preuve_technique.md` |

## Données et sécurité

- Personas et base clients : **synthétiques**, aucune donnée client réelle.
- Aucune clé API dans le dépôt (`.env` est ignoré par git).
- Chaque résultat est marqué « mesuré », « calculé » ou « encore hypothétique ».

## Répartition du travail (4 membres)

Remplacer « Membre 1 » à « Membre 4 » par les prénoms. Chacun travaille sur sa propre branche et ouvre une pull request
relue par son binôme (1 ↔ 3, 2 ↔ 4) ; personne ne pousse directement sur `main`.

| Membre | Rôle | Livrable C3 | Relu par |
|---|---|---|---|
| Membre 1 | Évaluation LLM | Tableaux « LLM » et « Bandit » du doc C3, remplis avec des chiffres *mesurés* | Membre 3 |
| Membre 2 | Diffusion et biais | Tableau « Diffusion » et section 5 « Incident reproductible » | Membre 4 |
| Membre 3 | Qualité et conformité | Ligne « Accord auditeur / relecture humaine » et revues manuelles | Membre 1 |
| Membre 4 | Produit et livrables | Doc C3 complet (sections 6 à 8), présentation à jour, maquette « Mini Netflix » | Membre 2 |

### Membre 1 — Évaluation LLM

- Créer un compte par fournisseur (Anthropic, OpenAI, Google, Mistral), y inviter l'équipe, gérer le budget
  (estimation : moins de 1 $ par exécution, *calculé*).
- `python src/run_eval.py` (candidat, baseline simple, baseline best-of-N), puis
  `PERSONA_MODE=exhaustive python src/run_eval.py` et `python src/bandit_eval.py experiments/outputs/<run_id>.json`.
- Remplir les tableaux « LLM » et « Bandit » de `docs/03_preuve_technique.md`. La comparaison qui compte est candidat
  vs baseline best-of-N.
- Ensuite : l'étape de fusion des scénarios (comparée au meilleur scénario seul, sur les mêmes audits).

### Membre 2 — Diffusion et biais

- Corriger l'expérience avant de l'exécuter : aujourd'hui, baseline et candidat diffèrent à la fois par le nombre de
  pas (1 vs 4) **et** par la teinte décrite dans le prompt, donc l'effet ne peut être attribué à aucun des deux.
  Ne changer qu'une variable à la fois (même nombre de pas, avec ou sans teinte), prévoir plusieurs seeds par
  phototype, et exclure la première image (préchauffage GPU) des temps mesurés.
- Exécuter sur Colab (GPU T4), annoter `skin_tone_ok_manual` et `quality_note` dans `experiments/diffusion_results.csv`.
- Remplir le tableau « Diffusion » et la section 5 (incident reproductible + hypothèse de correction).
- Ensuite : faire réagir des personas « vision » aux visuels générés.

### Membre 3 — Qualité et conformité

- Relire 3 sorties de l'auditeur (à partir de `experiments/outputs/<run_id>.json` de Membre 1) et calculer le taux
  d'accord avec le jugement humain.
- Faire les revues manuelles listées à la fin de `run_eval.py` (C01, C05, C07, C08).
- Trouver des données de marché autorisées pour ancrer les 30 personas (sinon, elles restent *encore hypothétiques*)
  et vérifier les règles : allégations UE (1223/2009, 655/2013), marquage des visuels générés par IA (AI Act, art. 50).
- Ensuite : le contrôle de cohérence et de conformité du scénario fusionné.
- En attendant les sorties de Membre 1, commencer par les sources de marché et la grille de relecture.

### Membre 4 — Produit et livrables

- Relire et fusionner dans `main` les branches en cours (pull request #1 et `claude/brave-cori-d39r4u`).
- Construire une maquette « Mini Netflix » (cartes *comment* / *qui* / *chiffre*, couronne pour le gagnant) à partir des
  sorties de `MOCK=1 python src/run_eval.py` : même format JSON que les vraies sorties, aucune clé API nécessaire.
- Rédiger les sections 6 à 8 du doc C3 et mettre à jour `docs/presentation_projet.pptx` avec les vrais chiffres.
- Ensuite : brancher l'interface sur les vraies sorties.

### Ordre de travail

1. Membre 1 lance les vraies exécutions en premier : Membre 3 relit ses sorties, Membre 4 reporte les chiffres.
2. Membre 2 (Colab) et la maquette de Membre 4 (mode MOCK) ne dépendent de personne et démarrent tout de suite.
3. La décision (section 6 du doc C3) se prend à quatre, à partir des tableaux remplis, pas des impressions.
