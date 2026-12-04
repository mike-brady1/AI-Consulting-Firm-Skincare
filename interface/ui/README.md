# Interface « Mini Netflix »

```bash
# depuis la racine du dépôt
MOCK=1 python src/run_eval.py   # optionnel : une exécution MOCK à afficher (aucune clé nécessaire)

cd interface                    # le dossier de l'interface : .streamlit/config.toml (thème) n'est lu que d'ici
pip install -r requirements.txt
streamlit run ui/app.py
```

L'interface lit les fichiers du dépôt à sa racine (`experiments/`, `tests/cases.json`, `data/personas.json`),
quel que soit le dossier d'où elle est lancée.

Dans la barre latérale, choisir l'exécution : les vraies exécutions de `experiments/outputs/`, les exécutions
`MOCK=1` de `experiments/mock/outputs/` (ignoré par git), ou **Démo maquette**
(`ui/demo_run.json`, contenus fictifs écrits pour montrer l'interface — ne jamais en citer les chiffres).

## Où modifier quoi

| Je veux changer… | Fichier |
|---|---|
| Les couleurs, les polices, l'aspect des cartes | `ui/theme.py` (`PALETTE`, `FONT_TITLE`, `FONT_BODY`, `STYLE_GRADIENTS`) |
| Les couleurs des widgets Streamlit | `.streamlit/config.toml` |
| La lecture des résultats (ex. passage à `experiments/ui/<run_id>.json`) | `ui/data.py`, fonction `load_run` uniquement |
| La mise en page, les textes affichés | `ui/app.py` |

## Étiquettes affichées

- Bandeau de mode : MOCK (chiffres non valides), Démo (fictif), Réel (mesuré).
- Chaque chiffre de scénario marqué `hypothese` porte la mention « hypothèse ».
- Mentions « généré par IA » sur les cartes et « clients simulés » sur les réactions des personas
  (à aligner sur les règles d'étiquetage d'Arthur, `docs/conformite.md`).
