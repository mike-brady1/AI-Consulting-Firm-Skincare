# Interface « Mini Netflix »

```bash
pip install -r requirements.txt
python -m streamlit run ui/app.py          # depuis la racine du dépôt
```

Optionnel, sans clé API : `MOCK=1 python src/run_eval.py` crée une exécution MOCK à afficher (sous `experiments/mock/`).

## Deux vues (barre latérale)

| Vue | Ce qu'elle montre | Données lues |
|---|---|---|
| **Recommandations** | Une rangée par objectif client ; une carte par scénario (comment, qui, chiffres, score, conformité) ; couronne sur le meilleur scénario **conforme** ; **visuel publicitaire** en haut de la carte quand il existe, avec le contrôle de teinte ; « Voir le détail » : scores étiquetés, plan complet, réactions des clients simulés par phototype et par âge, problèmes de conformité, onglet « Visuel » (phototype visé et vu, modèle, seed, prompt) | `experiments/outputs/<run_id>.json` (vraies exécutions, en premier), `experiments/mock/outputs/` (MOCK), `ui/demo_run.json` (démo fictive), `tests/cases.json`, `data/personas.json`, `experiments/visuals/<run_id>/visuals.csv` (visuels d'Erminio, `src/visuals.py`) |
| **Biais des visuels** | Expérience diffusion : teintes de peau observées avec et sans teinte décrite dans le prompt, et les 36 images côte à côte, seed par seed | `experiments/diffusion_results.csv`, `experiments/diffusion/<run_id>/` |

Systèmes comparables : notre chaîne multi-LLM, la même chaîne avec un seul LLM (`mono_llm`), best-of-N, référence simple.

## Où modifier quoi

| Je veux changer… | Fichier |
|---|---|
| Les couleurs, les polices, l'aspect des cartes | `ui/theme.py` (`PALETTE`, alignée sur `docs/presentation_projet.pptx`) |
| Les couleurs des widgets Streamlit | `.streamlit/config.toml` |
| La lecture des résultats (ex. passage à `experiments/ui/<run_id>.json`) | `ui/data.py`, fonction `load_run` uniquement |
| La mise en page, les textes affichés | `ui/app.py` |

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
`visuel.png`, `biais.png`, `garde-fou.png`.
