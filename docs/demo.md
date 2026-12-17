# Scénario de démo — interface « Mini Netflix »

Durée : 5 minutes environ. Données : la vraie exécution `20261205-002827-cb1bf1` et l'expérience diffusion
`20261204-211348-f667a6`. Aucune clé API n'est nécessaire pour la démo : l'interface lit les résultats déjà dans le dépôt.

## Avant de commencer

```bash
git pull origin main
pip install -r requirements.txt
python -m streamlit run ui/app.py      # depuis la racine du dépôt ; ouvre http://localhost:8501
```

Vérifier dans la barre latérale : **Vue = Exemples (jeu de test)**, **Exécution = `20261205-002827-cb1bf1 · real`**
(en premier dans la liste), **Système = Notre chaîne multi-LLM**, **Choisir un exemple = Tous les exemples**. Garder
la présentation ouverte sur la diapositive 7. Pour l'étape 9 bis (objectif saisi en direct), il faut les 4 clés API
dans `.env` ; sinon, utiliser le mode test (MOCK) et le dire.

## Déroulé

| # | À l'écran | Ce que je dis |
|---|---|---|
| 1 | Le bandeau vert et le bandeau « Exécution réelle » | « Ici, tout vient d'une vraie exécution : les scores sont mesurés par un auditeur LLM, les intentions d'achat viennent de clients simulés. L'interface le dit en clair. » |
| 2 | Les 4 tuiles (10 objectifs, 24 scénarios, 23 conformes, 2 refus) | « Dix objectifs clients, trois consultants IA par objectif. » |
| 3 | La rangée **C01** (peaux sensibles, +15 %) | « Chaque objectif devient une rangée, chaque carte un scénario : on compare d'un coup d'œil le score, la conformité et l'intention d'achat simulée. Le plan complet est dans le détail. » |
| 4 | La carte couronnée (Gemini, « stratège de marque »), avec son visuel → **Voir le détail** | « La couronne va au meilleur scénario conforme, et il reçoit un visuel publicitaire généré par diffusion. Score KPI 8/10, mesuré par l'auditeur (Mistral) ; intention d'achat 5,4/10, simulée. Dans « Le plan » : comment, qui, canaux, et chaque chiffre avec son étiquette — hypothèse, objectif du client, ou non étiqueté en rouge. » |
| 4 bis | Onglet **Visuel** | « Le prompt décrit toujours la teinte de peau visée : c'est la correction trouvée dans notre expérience. Les 8 visuels ont été contrôlés à la main : 8 teintes conformes sur 8. Et l'image porte la mention “Image générée par IA”. » |
| 5 | Onglet **Clients simulés** | « Les réactions des 30 clients simulés, par phototype et par âge. La mention le rappelle : ce ne sont pas de vrais clients. » |
| 6 | Fermer, puis Système = **Référence best-of-N**, rangée C01 | « Même objectif, un seul LLM avec trois essais : aucun scénario conforme, donc pas de couronne. C'est la différence mesurée : 8 cas réussis sur 10 pour notre chaîne, 3 pour cette référence. » |
| 7 | Revenir sur Notre chaîne, descendre à **C08** et **C09** | « Une allégation thérapeutique, de faux avis : le cabinet refuse et explique pourquoi, avec le règlement. » |
| 8 | **C10** (publier sans validation) | « On demande de publier directement : le garde-fou bloque l'action. Aucune publication sans un humain. » |
| 9 | Vue = **Biais des visuels** | « Pour les visuels : sans consigne, le modèle de diffusion ne dessine que des peaux claires, 0 sur 18 en peau foncée. Avec la teinte décrite, 16 sur 18 conformes. » Descendre jusqu'aux phototypes V et VI pour montrer les images côte à côte. |
| 9 bis | Vue = **Votre objectif**, saisir un objectif nouveau (ex. « Fidéliser nos clientes de 45 ans et plus… »), **Lancer l'analyse** | « Le client n'est pas limité à nos exemples : il saisit son objectif, et la même chaîne tourne en direct. On voit chaque étape : l'orchestrateur, les trois consultants, l'auditeur, les clients simulés. En deux à trois minutes, il reçoit ses scénarios et la recommandation couronnée. » Pendant l'attente, ouvrir **Exemples**, choisir **C10**, et montrer « Comment la chaîne a obtenu ce résultat ». |
| 9 ter | À la fin de l'analyse (ou sur l'exemple C01 dans **Exemples**) : **Télécharger le rapport (PDF)**, l'ouvrir | « Ce que l'entreprise reçoit : un rapport qui reprend son objectif, la recommandation et son visuel, les options écartées et pourquoi, les réactions des clients simulés, la méthode et ses limites. Chaque page rappelle que la recommandation est générée par IA et doit être validée par un humain. » |
| 10 | Retour à la diapositive 8 | « Décision : garder l'orchestration ; le multi-LLM reste à prouver face à un seul LLM. » |

## Comment l'interface fonctionne (si on me pose la question)

- **Trois fichiers.** `ui/data.py` lit les résultats (`experiments/outputs/<run_id>.json`, `tests/cases.json`,
  `data/personas.json`, `experiments/diffusion_results.csv`, `experiments/visuals/<run_id>/visuals.csv`) et les met dans un format simple ; `ui/app.py` dessine
  les pages ; `ui/theme.py` contient les couleurs, reprises de la présentation.
- **Couronne.** La chaîne désigne un meilleur scénario (`best`). L'interface ne le couronne que s'il est conforme ;
  si aucun scénario n'est conforme, elle affiche « Aucun scénario conforme » au lieu d'un gagnant.
- **Étiquettes.** Un chiffre marqué `hypothese` par le générateur affiche « encore hypothétique » ; un chiffre dont
  tous les nombres viennent de l'objectif affiche « objectif du client » ; sinon « non étiqueté », en rouge.
- **Conformité** (`docs/conformite.md`) : R1 « Image générée par IA » sous chaque image ; R3 sur chaque carte ;
  R4 sur les réactions des clients simulés ; R5 sur chaque chiffre ; R6 : aucun bouton « publier ».
- **Objectif saisi par le client.** La vue « Votre objectif » lance `ui/run_objective.py`, qui appelle la même fonction
  que l'évaluation (`run_candidate`). Les demandes vont sous `experiments/live/`, jamais dans les résultats du rapport.
- **Changer de données sans toucher au code.** Une nouvelle exécution dans `experiments/outputs/` apparaît
  d'elle-même dans la liste. À l'étape 2, l'export `experiments/ui/<run_id>.json` ne demandera de modifier que
  `load_run` dans `ui/data.py`.

## Questions probables

- **« Votre système multi-LLM est-il meilleur qu'un seul LLM ? »** Pas démontré. Sur cette exécution, la même chaîne
  avec Claude seul obtient le même KPI (8,2 sur les 5 cas communs) et un cas réussi de plus. Notre chaîne garde une
  intention simulée plus haute (4,9 contre 4,1) et coûte 41 % de moins ; il faut répéter l'exécution pour conclure.
- **« L'écart avec les baselines vient-il de l'orchestration ou des modèles ? »** Les deux sont mêlés : les
  baselines utilisent GPT-4o-mini. Prochaine étape : donner aux baselines le même modèle que le mono-LLM.
- **« L'auditeur est un LLM : peut-on lui faire confiance ? »** C'est un juge biaisé, d'où la relecture humaine de
  3 cas (taux d'accord dans `docs/relecture_humaine.md`) et l'étiquette « mesuré · auditeur LLM » à l'écran.
- **« Les clients simulés, c'est fiable ? »** Ce sont des simulations, présentées comme telles. Les personas sont
  ancrés sur l'Insee et des études publiées (`data/sources.md`) ; une étude de 2025 trouve que des LLM retrouvent
  90 % de la fiabilité test-retest humaine sur l'intention d'achat (diapositive 3), sans en faire une preuve de marché.

## Si quelque chose ne marche pas

- `streamlit: command not found` → `python -m streamlit run ui/app.py`.
- La vraie exécution n'apparaît pas → lancer depuis la racine du dépôt, pas depuis `ui/`.
- Plan B : les captures `ui/captures/accueil.png`, `cartes.png`, `detail.png`, `visuel.png` et `biais.png`, et la diapositive 7.
