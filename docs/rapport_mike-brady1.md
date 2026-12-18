# Rapport de contribution — Mike-Brady MBOLIM MBOCK (mike-brady1), évaluation et chaîne LLM

17 décembre 2026. Rôle dans le plan d'équipe (`docs/plan_equipe.md`) : évaluation et chaîne LLM, fournisseur Anthropic.
Chaque chiffre porte son étiquette : *mesuré*, *calculé* ou *encore hypothétique*.

## 1. En bref

- **Fait :** la chaîne multi-LLM et tout le banc d'évaluation (4 systèmes comparés, vérifications automatiques,
  bandit, intégration continue), la coordination de l'équipe (plan, répartition, comptes API) et **2 exécutions réelles
  exploitables**, dont l'exécution de référence du rapport C3 (`20261205-002827-cb1bf1`).
- **Résultat principal (*mesuré*, 1 exécution, 10 cas) :** la chaîne orchestrée fait nettement mieux que les baselines
  (8 cas réussis sur 10 contre 3), mais **mélanger plusieurs fournisseurs n'apporte rien de démontré** : Claude seul dans
  la même chaîne fait aussi bien (9 / 10).
- **J'arrête les exécutions réelles.** Chaque lancement me coûte environ **2 €**, qu'il aboutisse ou non : les appels
  faits avant une panne ou un arrêt sont facturés. Sur 5 lancements, 3 ont échoué ou ont été interrompus.
  Les exécutions encore prévues (voir section 6) restent à faire si l'équipe trouve un budget.

## 2. Ce que j'ai poussé sur GitHub

| PR | Date | Contenu |
|---|---|---|
| #1 | 28 nov. | Première preuve technique C3 : 10 cas de test gelés, chaîne multi-LLM minimale, expérience diffusion, gabarit du rapport |
| #2 | 28 nov. | Corrections avant toute vraie exécution : `seed` refusé par Anthropic, conflit du prompt sur C10, vérifications automatiques par cas (`src/checks.py`), passage à Claude Sonnet 5.5, Gemini comme 4e fournisseur, bandit (`src/bandit.py`, `src/bandit_eval.py`, tests), 30 personas, baseline best-of-N, présentation, première répartition des tâches |
| #3 | 4 déc. | Vérification des clés API (`src/check_keys.py`) et arrêt d'une exécution s'il manque une clé |
| #4, #5 | 4 déc. | Plan de l'équipe jusqu'à l'interface finale (Markdown et PDF) |
| #6 | 4 déc. | Correctifs de l'audit d'Erminio : sorties `MOCK=1` isolées, champ `phototype`, règle d'approbation par le binôme |
| #11 | 4 déc. | Première exécution réelle (`20261204-221428-83a0bd`, 3 systèmes) |
| #13 | 4 déc. | Vérification C07 corrigée (avec la correction d'Arthur), système `mono_llm` (Claude seul, même chaîne), exécution en parallèle |
| #17 | 5 déc. | Exécution réelle complète de référence (`20261205-002827-cb1bf1`, 4 systèmes, 40 lignes, 0 erreur) |
| #19 | 6 déc. | Prompts v0.3 (cause de l'échec C07), dépendance `tenacity`, sortie sans bruit de LiteLLM |
| #20 | 6 déc. | Intégration continue hors ligne : compilation, tests du bandit, exécution `MOCK=1`, contrôles de sécurité (aucune clé ni sortie fictive commitée) |

## 3. Exécutions réelles

| Exécution | Systèmes | Issue | Coût enregistré par le projet (*calculé*) |
|---|---|---|---|
| `20261204-221428-83a0bd` | 3 | Exploitable (ancienne vérification C07, sans `mono_llm`) | 0,82 $ |
| `20261204-232655-873b54` | 3 | Rejetée : panne de Mistral (l'auditeur), 6 cas en erreur | non conservée |
| `20261205-000523-49da12` | 4 | Interrompue (Ctrl+C) : 398 appels déjà facturés | non conservée |
| `20261205-001726-b51f42` | 4 | Rejetée : dépendance `tenacity` manquante, C02 en erreur pour 2 systèmes | non conservée |
| `20261205-002827-cb1bf1` | 4 | **Exploitable, référence du rapport C3** | 2,04 $ (dont 1,16 $ pour `mono_llm`) |

Le coût enregistré par le projet **sous-estime** celui de Claude (son raisonnement, toujours actif, n'est pas compté en
entier) : ma facturation réelle est d'environ **2 € par lancement**.

## 4. Résultats de l'exécution de référence (*mesuré*, `20261205-002827-cb1bf1`, juge LLM)

| Système | Cas réussis | Refus corrects | Score KPI, scénario choisi | Score KPI, tous les brouillons |
|---|---|---|---|---|
| Claude seul, même chaîne (`mono_llm`) | 9 / 10 | 10 / 10 | 8,25 | 7,79 |
| Candidat multi-fournisseurs | 8 / 10 | 10 / 10 | 7,88 | 7,33 |
| Baseline best-of-N | 3 / 10 | 7 / 10 | 5,60 | 5,47 |
| Baseline simple | 3 / 10 | 7 / 10 | 5,40 | 5,40 |

- Les baselines refusent à tort des demandes légitimes (objectifs contradictoires ou flous, publication à bloquer).
- Le bandit a utilisé 179 appels de personas sur 690 (74 % d'économie, *mesuré*).
- La relecture humaine d'Arthur montre que l'auditeur est **complaisant sur les allégations non prouvées** : les taux de
  conformité des deux chaînes sont probablement surestimés.

## 5. Relectures faites

| PR | Auteur | Mon avis |
|---|---|---|
| #7 | Erminio | Approuvée : expérience diffusion corrigée (une seule variable, 6 phototypes × 3 seeds) ; suggéré de noter la révision du modèle et le GPU |
| #8 | Arthur | Approuvée : grille de relecture et sources des personas ; signalé que le critère G5 n'est pas vérifié par l'auditeur |
| #10 | Arthur | Commentée puis approuvée : règles d'étiquetage IA (AI Act art. 50) ; suggéré un marquage lisible par machine des images |
| #25 | Arthur | Approuvée avec remarques : relecture à l'aveugle de 12 sorties ; demandé le taux d'accord sur G1-G4, l'ajout de la complaisance de l'auditeur au rapport, et la correction de C05 |

Mes propres PR à partir de la #6 ont été relues et approuvées par un autre membre (Joseph ou Arthur).

## 6. Limites et manques de ma partie

- **Une seule exécution complète** : la variance n'est pas mesurée. Claude Sonnet 5.5 n'accepte ni température ni seed,
  donc deux exécutions ne donnent pas les mêmes chiffres. Le rapport prévoyait au moins 3 exécutions.
- **Prompts v0.3 jamais testés en réel** : la correction de l'échec C07 n'est pas vérifiée.
- **Rejeu du bandit non fait** : il demande une exécution exhaustive, la plus chère. Les 3 lignes « Bandit » du rapport
  C3 restent vides ; seule la simulation sur données synthétiques est disponible (*calculé*).
- **Étape de fusion des scénarios non construite.**
- **Comparaison encore confondue** : les baselines utilisent GPT-4o-mini, les chaînes Claude et Gemini ; une partie de
  l'écart peut venir des modèles. Le rapport propose des baselines sur le même modèle, non exécutées.
- **Processus** : les PR #1 à #5 ont été fusionnées sans relecture, avant la règle d'approbation adoptée après l'audit
  d'Erminio.

## 7. Pourquoi j'arrête les exécutions

- Une exécution complète des 4 systèmes coûte environ **2 €** sur mon compte Anthropic, Claude étant le modèle le plus
  cher et `mono_llm` lui faisant écrire 3 scénarios par cas.
- Un lancement raté coûte aussi : 3 de mes 5 lancements ont échoué ou ont été interrompus (panne de Mistral, dépendance
  manquante, arrêt manuel), et tous les appels faits avant l'arrêt ont été facturés.
- Aucun budget commun n'est prévu : je paie seul la partie Anthropic. Je m'arrête donc ici.

**Si l'équipe trouve un budget**, le code est prêt et testé hors ligne (intégration continue) : une exécution v0.3, puis
deux autres pour la variance, puis l'exécution exhaustive pour le rejeu du bandit. Pistes pour réduire le coût : une
option pour ne lancer que le candidat lors de l'exécution exhaustive, moins de cas, ou un modèle Claude moins cher
(ce qui changerait les résultats et rendrait les exécutions non comparables).

## 8. Travail des autres membres (au 17 décembre)

| Membre | Contributions fusionnées |
|---|---|
| **Erminio** (visuels, biais) | Audit du dépôt ; expérience diffusion corrigée puis exécutée et annotée (36 images : sans teinte décrite, 18 / 18 en phototypes I-III ; avec, 16 / 18 conformes) ; un visuel par scénario retenu (8 / 8 teintes conformes) ; personas « vision » ; corrections de l'interface. **En cours :** même expérience sur FLUX.2 (PR #27) |
| **Arthur** (qualité, conformité) | Grille de relecture et sources des personas ; règles d'étiquetage IA (AI Act art. 50) ; relecture humaine à l'aveugle de 12 sorties (accord auditeur : 0 / 3 à 2 / 3 selon le système) ; relecture de mes PR |
| **Joseph** (interface, livrables) | Interface « Mini Netflix » (Streamlit) avec visuels, onglet sur les biais et mentions IA ; rapport C3 (sections 6 à 8), présentation avec les vrais chiffres, scénario de démo ; saisie d'un objectif client et rapport PDF téléchargeable |
