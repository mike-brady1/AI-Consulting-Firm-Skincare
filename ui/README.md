# Interface « Mini Netflix »

```bash
pip install -r requirements.txt
python -m streamlit run ui/app.py          # depuis la racine du dépôt
```

Optionnel, sans clé API : `MOCK=1 python src/run_eval.py` crée une exécution MOCK à afficher (sous `experiments/mock/`).

## Trois vues (barre latérale)

| Vue | Ce qu'elle montre | Données lues |
|---|---|---|
| **Votre objectif** | Le client saisit son objectif et lance l'analyse : la chaîne tourne **en direct** (orchestrateur, 3 générateurs, auditeur, clients simulés, sélection), l'écran suit chaque étape, puis affiche la rangée de scénarios et « Comment la chaîne a obtenu ce résultat ». Deux modes : analyse réelle (4 clés API dans `.env`, ≈ 2 à 3 min, ≈ 0,07 $) ou mode test MOCK (sans clé, réponses factices). Les demandes précédentes restent consultables. Bouton **Télécharger le rapport (PDF)** à remettre à l'entreprise. | lance `ui/run_objective.py` → `experiments/live/` (ou `experiments/mock/live/`), ignorés par git |
| **Exemples (jeu de test)** | Choisir un des 10 cas de test (ou tous) : une rangée par objectif ; une carte par scénario, épurée (titre, score, conformité, intention simulée ; le plan complet est dans le détail) ; couronne sur le meilleur scénario **conforme** ; **visuel publicitaire** en haut de la carte quand il existe, avec le contrôle de teinte ; « Voir le détail » : scores étiquetés, plan complet, réactions des clients simulés par phototype et par âge, problèmes de conformité, onglet « Visuel » (phototype visé et vu, modèle, seed, prompt) ; pour un exemple choisi : « Comment la chaîne a obtenu ce résultat » (KPI fixés, contradictions, avis demandés, garde-fou, coût) « Essayer cet objectif en direct » et « Télécharger le rapport (PDF) » (pour notre chaîne uniquement) | `experiments/outputs/<run_id>.json` (vraies exécutions, en premier), `experiments/mock/outputs/` (MOCK), `ui/demo_run.json` (démo fictive), `tests/cases.json`, `data/personas.json`, `experiments/visuals/<run_id>/visuals.csv` (visuels d'Erminio, `src/visuals.py`) |
| **Biais des visuels** | Expérience diffusion : teintes de peau observées avec et sans teinte décrite dans le prompt, et les 36 images, phototype par phototype, en deux panneaux bien séparés (gris : sans consigne ; terracotta : teinte décrite, avec le nombre de conformes), même seed de part et d'autre | `experiments/diffusion_results.csv`, `experiments/diffusion/<run_id>/` |

Systèmes comparables : notre chaîne multi-LLM, la même chaîne avec un seul LLM (`mono_llm`), best-of-N, référence simple.

## Une demande de client n'est pas une évaluation

`ui/run_objective.py` appelle `run_candidate` de `src/pipeline.py` sans la modifier : même chaîne que l'évaluation.
Mais ses sorties et ses traces vont sous `experiments/live/` (ignoré par git), jamais dans `experiments/results.csv` :
une demande n'a pas de résultat attendu, elle ne compte pas dans les chiffres du rapport. En analyse réelle, les clés
sont vérifiées avant tout appel (aucun coût si une clé manque). L'objectif est limité à 1 500 caractères ; l'écran
rappelle de ne pas saisir de données personnelles, puisqu'il est envoyé à quatre fournisseurs. Pas de visuel en direct :
`src/visuals.py` tourne à part, sur GPU.

## Le rapport PDF remis au client (`ui/report_pdf.py`)

Un rapport par objectif, en français, aux couleurs de la présentation : couverture (objectif, verdict, date, référence) ;
1. l'objectif compris (KPI et leur origine : objectif du client ou encore hypothétique ; points à arbitrer) ;
2. la recommandation couronnée (scores étiquetés, visuel s'il existe, comment, pour qui, canaux, chiffres étiquetés,
allégations, compromis, risques, points de conformité, réactions des clients simulés par phototype et par âge) ;
les autres options étudiées et pourquoi elles n'ont pas été retenues ; méthode et limites. Une demande refusée donne
un rapport court qui explique le refus ; sans scénario conforme, pas de recommandation.
Exemple sur la vraie exécution : `docs/exemples/Rapport_C02_20261205-002827-cb1bf1.pdf`.
Mentions : R3 en couverture et en pied de chaque page, R4 sur les clients simulés, R5 sur chaque chiffre, R1 dans le
visuel ; une exécution MOCK porte « MOCK — DONNÉES FACTICES » en filigrane. Pas de rapport pour les systèmes de
référence (il décrit notre chaîne). Polices PDF standard : ≥, ≤, ≈, → sont écrits >=, <=, ~, ->.

## Où modifier quoi

| Je veux changer… | Fichier |
|---|---|
| Les couleurs, les polices, l'aspect des cartes | `ui/theme.py` (`PALETTE`, alignée sur `docs/presentation_projet.pptx`) |
| Les couleurs des widgets Streamlit | `.streamlit/config.toml` |
| La lecture des résultats (ex. passage à `experiments/ui/<run_id>.json`) | `ui/data.py`, fonction `load_run` uniquement |
| La mise en page, les textes affichés | `ui/app.py` |
| Le lancement d'une analyse en direct | `ui/run_objective.py` (appelé par la vue « Votre objectif ») |
| Le rapport PDF remis au client | `ui/report_pdf.py` (`build_report`) |

## Conformité (`docs/conformite.md`)

- **R1** : « Image générée par IA » sous chaque image de la vue « Biais des visuels » ; les visuels publicitaires portent
  ce bandeau dans l'image elle-même (et dans leurs métadonnées), il reste visible sur les cartes et dans le détail.
- Contrôle de teinte des visuels (colonnes manuelles de `visuals.csv`) : « Teinte vérifiée ✓ », « Teinte non conforme »
  ou « Teinte à vérifier » ; les images factices d'une exécution MOCK sont marquées « Image factice (MOCK) ».
- **R3** : « Recommandation générée par IA — à valider par un humain avant toute utilisation » sur chaque carte et dans le détail.
- **R4** : « Client simulé — ce n'est pas un vrai client » sur les réactions des personas ; l'intention est dite « simulée ».
- **R5** : chaque chiffre d'un scénario porte « encore hypothétique », « objectif du client » ou « non étiqueté » (en rouge) ;
  chaque tuile dit si la valeur est mesurée (auditeur LLM), calculée ou simulée ; le bandeau dit si l'exécution est réelle, MOCK ou démo.
- **R6** : l'interface n'a aucun bouton « publier ».
- Un scénario non conforme n'est jamais couronné ; si aucun ne l'est, l'objectif n'a pas de recommandation.

Captures : `ui/captures/` (vraie exécution `20261205-002827-cb1bf1`) : `accueil.png`, `cartes.png`, `detail.png`,
`visuel.png`, `biais.png`, `biais-images.png`, `garde-fou.png`, `objectif.png`, `fonctionnement.png`, `rapport-pdf.png`.
