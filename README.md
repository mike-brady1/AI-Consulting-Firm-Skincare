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
| Visuels publicitaires | Diffusion | expérience mesurée (`src/diffusion_experiment.py`, 36 images annotées) |
| Bandit (Thompson sampling « top-two » + arrêt anticipé) | Algorithme classique | implémenté (`src/bandit.py`) |
| Interface « Mini Netflix » | Streamlit | implémentée (`ui/app.py`) : `python -m streamlit run ui/app.py` ; le client saisit son objectif (analyse en direct) ou choisit un des 10 exemples, puis télécharge son rapport PDF ; démo : [`docs/demo.md`](docs/demo.md) |
| Fusion de scénarios | — | prochaines séances |

## Lancer la preuve technique (C3)

```bash
pip install -r requirements.txt
cp .env.example .env          # puis renseigner les clés API (ne jamais commiter .env)
python src/check_keys.py      # un appel minuscule par fournisseur : ok / manquante / erreur, pour chaque clé

MOCK=1 python src/run_eval.py # test de plomberie hors ligne : résultats NON valides, écrits dans experiments/mock/ (ignoré par git)
python src/run_eval.py        # vraie exécution des 4 systèmes sur tests/cases.json (4 cas en parallèle ;
                              # --workers 1 pour un cas après l'autre : mêmes résultats, plus lent)

python src/diffusion_experiment.py --model stabilityai/sdxl-turbo   # GPU recommandé (Colab T4)
```

## Comparaison équitable : baseline best-of-N

Le candidat produit 3 scénarios et garde le meilleur. Face à un LLM unique qui ne produit qu'un brouillon, un meilleur
score pourrait venir de ce choix et non de l'approche multi-LLM. `run_eval.py` compare donc trois systèmes :

| Système | Brouillons | Sélection |
|---|---|---|
| `baseline` | 1 (un modèle, un prompt) | aucune |
| `baseline_bon` | 3 (même modèle et prompt, température 0,7, seeds 42 à 44) | **la même que le candidat** (audit, puis bandit sur les clients simulés) |
| `mono_llm` | 3 (**un seul** fournisseur, mêmes plan, prompt, styles et KPI que le candidat) | la même que le candidat |
| `candidate` | 3 (3 fournisseurs, 3 styles, KPI de l'orchestrateur) | audit, puis bandit |

Tous les audits reçoivent les KPI de l'orchestrateur (même étalon). `baseline_bon` mesure l'effet de la sélection ;
`mono_llm` (modèle `MONO_MODEL`, Claude par défaut) mesure l'effet de **mélanger les fournisseurs** : c'est le candidat
moins la diversité des fournisseurs (même plan d'orchestrateur, donc mêmes refus : à ne pas comparer sur les refus).
**Les comparaisons qui comptent sont `candidate` vs `baseline_bon` et `candidate` vs `mono_llm`** ; la colonne `kpi_mean_all` (score moyen de tous les brouillons, avant sélection) donne la même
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

## Intégration continue

À chaque pull request et sur `main`, GitHub Actions (`.github/workflows/ci.yml`) lance des vérifications **hors ligne**
(aucune clé API, aucun appel payant, pas de GPU) : compilation, tests du bandit, exécution `MOCK=1` des 4 systèmes,
plan de l'expérience diffusion (`--dry-run`) et contrôles de sécurité (`.github/scripts/safety_checks.py` : aucun
`.env` ni clé API commités, aucune ligne `MOCK=1` dans `experiments/results.csv`).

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
2. mike-brady1, qui lance les exécutions, réunit ensuite les quatre clés. Le plus sûr : chaque détenteur invite
   mike-brady1 dans son organisation ou projet sur la plateforme du fournisseur, et mike-brady1 y crée sa propre clé.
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
| Rapport explicatif complet : le projet, chaque composant, chaque choix technique et ses alternatives | `docs/rapport_explicatif.md` (version PDF : `docs/rapport_explicatif.pdf`) |

## Données et sécurité

- Personas et base clients : **synthétiques**, aucune donnée client réelle.
- Aucune clé API dans le dépôt (`.env` est ignoré par git).
- Chaque résultat est marqué « mesuré », « calculé » ou « encore hypothétique ».

## Répartition du travail

Plan complet — ce qui est fait, et ce que chacun doit pousser jusqu'à l'interface finale : [`docs/plan_equipe.md`](docs/plan_equipe.md).
Version PDF à imprimer ou partager : [`docs/plan_equipe.pdf`](docs/plan_equipe.pdf) (générée à partir du fichier Markdown : à régénérer si le plan change).
Chacun prend la partie de la chaîne que son fournisseur alimente ; chaque pull request est relue par le binôme.

| Personne | Rôle | Binôme |
|---|---|---|
| mike-brady1 | Évaluation et chaîne LLM : exécutions réelles, bandit, fusion, export pour l'interface | Arthur |
| Erminio | Visuels, biais de teinte de peau, personas « vision » | Joseph |
| Arthur | Qualité, conformité et données : relecture humaine, sources des personas, AI Act | mike-brady1 |
| Joseph | Interface « Mini Netflix » et livrables : rapport, présentation, démo | Erminio |
