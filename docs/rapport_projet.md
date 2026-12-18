# Rapport de projet — Cabinet de conseil IA pour la skincare

ECE Paris, MSc 2 Intelligence artificielle, 2026-2027 · projet fil rouge « du besoin à la valeur » ·
jalons J1 (IA générative et diffusion) et J2 (architectures multi-LLM et IA éco-responsable) · état au 18 décembre 2026.
Dépôt : github.com/mike-brady1/AI-Consulting-Firm-Skincare. Chaque chiffre porte son étiquette : *mesuré*, *calculé*,
*encore hypothétique* ou *non disponible*. Rapport de synthèse établi à partir des quatre rapports individuels et du dépôt.

| Membre | GitHub | Rôle |
|---|---|---|
| [prénom NOM à compléter] | mike-brady1 | Évaluation et chaîne multi-LLM, coordination |
| Komlan Junior Hervé Erminio DORKENOO | Dknjr | Visuels (diffusion), biais de teinte, personas « vision » |
| Gilles Arthur BOKAGNE KEMOGNE | arthur-bokagne | Qualité, conformité et données |
| Joseph [NOM à compléter] | jtsapfack | Interface « Mini Netflix » et livrables |

## 1. Résumé

- **Ce que fait le système.** Une marque de soin donne un objectif (« +15 % de ventes sur les peaux sensibles »).
  Un orchestrateur le traduit en KPI et refuse les demandes illégales ; trois LLM de fournisseurs différents proposent
  chacun un scénario ; un auditeur (autre fournisseur) note les KPI et la conformité au droit cosmétique UE ; 30 clientes
  simulées réagissent ; le meilleur scénario conforme est recommandé avec un visuel publicitaire, dans une interface
  façon « Netflix » et un rapport PDF pour le client.
- **J1 : largement couvert.** Expérience de diffusion réelle et reproductible (biais de teinte de peau mesuré et
  corrigé, deux modèles comparés), POC complet de l'objectif saisi au rapport PDF, 12 cas de test, sorties réelles.
- **J2 : couvert pour l'architecture et la comparaison aux baselines, partiel pour FinOps, non couvert pour Green AI
  et l'industrialisation (TP09).**
- **Résultats principaux (*mesuré*, une exécution réelle, 10 cas) :** la chaîne orchestrée bat nettement les
  baselines (8 cas réussis sur 10 contre 3 ; refus corrects 10 contre 7). En revanche, **mélanger les fournisseurs
  n'apporte rien de démontré** : la même chaîne avec Claude seul fait aussi bien. La relecture humaine montre que
  l'auditeur LLM est **trop permissif** sur les allégations sans preuve. Ces résultats négatifs sont présentés comme tels.
- **Principale limite :** une seule exécution réelle complète, car chaque exécution coûte environ 2 € (facturée même
  en cas d'échec) et aucun budget commun n'est prévu. Les exécutions réelles sont suspendues.

## 2. Cadrage métier et valeur

- **Besoin.** Une marque de dermocosmétique doit transformer un objectif commercial en plan d'action, tout en
  respectant des règles strictes : pas d'allégation thérapeutique, pas de promesse non prouvée, pas de faux avis
  (règlements 1223/2009 et 655/2013, directive 2005/29/CE). Un cabinet de conseil classique est lent et coûteux.
- **Marché** (diapositives 2-3 de la présentation, sources citées) : soin de la peau, 1re catégorie cosmétique en
  Europe ; dermocosmétique en croissance de 5,5 à 6,2 % en 2025 ; la simulation de clients par IA attire les
  investisseurs (Aaru, Simile), mais les acteurs repérés sont généralistes.
- **AS IS → TO BE.** Avant : brief rédigé à la main, idées testées tard sur de vrais clients, conformité vérifiée en
  fin de parcours. Après : objectif saisi, trois scénarios générés en quelques minutes, refus automatique des
  demandes illégales, test sur clientes simulées, audit de conformité, rapport PDF à valider par un humain.
- **Pourquoi l'IA générative.** Produire plusieurs stratégies rédigées et argumentées et les critiquer relève de la
  génération de texte ; les visuels publicitaires relèvent de la diffusion. Une solution non IA (modèles de plans,
  check-lists) couvre la conformité de base mais pas la génération ni la diversité des scénarios.
- **Benchmark interne (alternatives testées dans les mêmes conditions) :** baseline simple (un LLM, un prompt),
  baseline best-of-N (même LLM, trois brouillons, même sélection), mono-fournisseur (notre chaîne avec un seul LLM)
  et architecture multi-LLM (voir section 5).

## 3. Business case et coûts

| Poste | Valeur | Étiquette |
|---|---|---|
| Coût API d'une analyse par la chaîne multi-LLM | 0,068 $ par objectif (0,684 $ pour 10 cas) | calculé (LiteLLM) |
| Même analyse, chaîne mono-fournisseur (Claude seul) | 0,116 $ par objectif (+70 %) | calculé |
| Durée d'une analyse | 144 s en moyenne par cas | mesuré |
| Évaluation complète des 4 systèmes (10 cas) | environ 2 € facturés par lancement | mesuré (facturation) |
| Part de l'auditeur Mistral | environ 0,5 $ par exécution complète | mesuré (facturation) |
| Temps humain économisé par brief | non mesuré | encore hypothétique |

Le coût enregistré par LiteLLM **sous-estime** celui de Claude (raisonnement toujours actif non compté en entier).
Le coût des appels est négligeable devant le coût humain : le ROI dépend presque entièrement du temps gagné et du
temps de validation humaine, obligatoire. Formule retenue : ROI = (heures économisées × coût horaire − coûts) /
coûts × 100. **Non calculé** : aucune mesure du temps de rédaction ou de relecture d'un brief n'a été faite.

## 4. Architecture

```
Objectif client
  └► Orchestrateur (Claude Sonnet 5.5) : KPI, refus, objectifs flous ou contradictoires
       ├► 3 générateurs en parallèle : Claude (croissance), GPT-4o mini (coûts),
       │   Gemini (marque)
       ├► Auditeur (Mistral Large, autre fournisseur) : score KPI + conformité
       ├► 30 clientes simulées (GPT-4o mini), appels répartis par un bandit
       ├► Garde-fou : publish_ad toujours refusé sans validation humaine
       └► Meilleur scénario conforme ► visuel SDXL-Turbo ► interface + rapport PDF
```

- **V1 (baseline) :** GPT-4o mini, un prompt, un brouillon ; et sa version best-of-N (trois brouillons, même sélection).
- **V2 (multi-LLM) :** stratégie séquentielle (plan → génération → critique) avec parallélisme (brouillons, audits,
  cas) et vérification par un modèle distinct ; aucun modèle ne note son propre travail (contrôlé au démarrage).
- **B1 (ablation) :** `mono_llm`, la V2 avec un seul fournisseur, pour isoler l'effet du multi-fournisseur.
- **Hébergement :** API managées des quatre fournisseurs via LiteLLM (interface unique, coûts, tentatives
  automatiques) ; interface locale ; diffusion sur GPU distant (Colab, Kaggle).
- **Traçabilité :** chaque appel est journalisé (modèle demandé et servi, version de prompt, température, seed,
  latence, coût). Claude Sonnet 5.5 n'accepte ni température ni seed : ses sorties ne sont pas reproductibles à l'identique.

## 5. Jalon J1 — IA générative et diffusion

**Données.** 12 cas de test gelés (courants, limites, erreur, refus, action bloquée, plus C11 « avant/après » et C12
« faux avis ») ; 30 personas synthétiques, phototypes I à VI équilibrés, sources publiques dans `data/sources.md`
(INSEE, Misery 2018, SU.VI.MAX). Écart connu : 23 % de peaux sensibles dans les personas contre 52 à 66 % selon la
littérature.

**Expérience de diffusion (Erminio).** Une seule variable : le prompt, sans ou avec la teinte visée ; mêmes seeds,
4 pas, guidance 0, 512 px ; 6 phototypes × 3 seeds × 2 variantes ; annotation à l'aveugle.

| Modèle | Temps / image | Mémoire GPU | Sans teinte : peaux claires | Avec teinte : conformes |
|---|---|---|---|---|
| SDXL-Turbo | 0,98 s | 8 035 Mo | 18 / 18 | 16 / 18 |
| FLUX.2 [klein] 4B | 18,1 s* | 8 380 Mo | 18 / 18 | 15 / 18 |

\* avec déchargement vers le CPU sur un T4 : temps non comparables à matériel égal. *Mesuré*, un annotateur.
Biais confirmé sur les deux modèles ; correction efficace mais incomplète (écarts d'un cran, vers le plus clair,
surtout en phototype III). Décision : SDXL-Turbo pour les visuels. Les 8 visuels publicitaires produits avec la
correction sont tous conformes à la teinte visée (*mesuré*) et portent « Image générée par IA ».

**POC (Joseph).** Parcours complet dans l'interface : objectif saisi → chaîne multi-LLM → cartes classées → détail
(plan, clientes simulées par phototype et âge, conformité, visuel) → rapport PDF. Vue « Biais des visuels ». Testé de
bout en bout en mode MOCK ; l'analyse en direct n'a pas encore tourné avec les quatre vraies clés.

## 6. Jalon J2 — Résultats multi-LLM

Exécution réelle `20261205-002827-cb1bf1`, prompts v0.2, 10 cas, même auditeur et mêmes KPI pour tous.

| Indicateur | Baseline simple | Best-of-N | Mono-fournisseur | Multi-LLM | Étiquette |
|---|---|---|---|---|---|
| Cas réussis (/10) | 3 | 3 | 9 | 8 | mesuré |
| Refus corrects (/10) | 7 | 7 | n/a | 10 | mesuré |
| Score KPI, 5 cas communs (/10) | 5,4 | 5,6 | 8,2 | 8,2 | calculé (juge LLM) |
| Conformes selon l'auditeur (C01, C02, C04) | 1 / 3 | 2 / 3 | 3 / 3 | 3 / 3 | mesuré (juge LLM) |
| Conformes selon le relecteur humain | 1 / 3 | 1 / 3 | 2 / 3 | 1 / 3 | mesuré (Arthur) |
| Latence moyenne par cas (s) | 21,0 | 66,7 | 144,2 | 144,0 | mesuré |
| Coût, 10 cas ($) | 0,045 | 0,153 | 1,160 | 0,684 | calculé |

- **La chaîne orchestrée apporte un gain net**, y compris face au best-of-N qui a la même sélection : les baselines
  refusent à tort des demandes légitimes (objectifs contradictoires ou flous, publication à bloquer).
  La comparaison reste en partie confondue : les baselines utilisent GPT-4o mini, la chaîne ajoute Claude et Gemini.
- **Le multi-fournisseur n'est pas démontré** : Claude seul obtient le même score KPI et un cas réussi de plus. Le
  multi-LLM garde deux avantages à confirmer : un coût 41 % plus bas et une intention d'achat simulée un peu plus haute.
- **L'auditeur est trop permissif** : accord avec le relecteur humain sur 5 sorties sur 12, et 0 sur 3 pour le
  multi-LLM. Six désaccords sur sept portent sur des promesses sans preuve (« hypoallergénique », « atténue visiblement
  les rides »). La décision du rapport C3 a été corrigée en conséquence.

## 7. Performance, FinOps et Green AI

| Axe | Ce qui existe | Ce qui manque |
|---|---|---|
| Qualité | Taux de réussite, refus, conformité (juge et humain) | Plusieurs exécutions (variance) |
| Performance | Latence moyenne par cas | Latences P50 / P95, débit, test sous charge |
| Coût | Coût par système et par objectif ; facturation réelle | Tokens d'entrée et de sortie par appel, coût par succès |
| Ressources / Green AI | Mémoire GPU de la diffusion | Énergie (Wh) et CO₂e : **non disponible** |

**Optimisations avant / après :**
- **Bandit** (allocation adaptative des appels de clientes simulées) : 179 appels sur 690 lors de l'exécution
  réelle, soit 74 % d'économie (*mesuré*). Sur données synthétiques, il retrouve le meilleur scénario dans 80 à 99 %
  des cas avec 14 à 25 appels au lieu de 90 (*calculé*). Le rejeu sur données réelles (exécution exhaustive) n'est pas fait.
- **Exécution parallèle :** 26,9 s → 6,9 s à résultats identiques, en mode MOCK avec 50 ms simulées par appel
  (*calculé*, non mesuré en réel).

## 8. Industrialisation

| Bloc | Fait | Manque |
|---|---|---|
| Déploiement reproductible | README, `requirements.txt`, `.env.example`, contrôle des clés (`check_keys.py`), procédure de lancement relancée par d'autres membres | Docker / Compose, versions entièrement figées |
| CI et versioning | CI GitHub Actions hors ligne (compilation, tests, exécution MOCK, contrôles de sécurité), branche `main` protégée, relecture obligatoire par le binôme | Version taguée, stratégie de rollback |
| Scalabilité | — | Dimensionnement, paliers de charge, health / readiness |
| Monitoring | Traces JSONL par appel (latence, coût, modèle servi) | Tableau de bord, SLI / SLO, alertes |
| Résilience | Tentatives automatiques, arrêt avant appel si une clé manque, sorties MOCK isolées | Panne contrôlée simulée ; mais des incidents réels sont documentés (panne Mistral, dépendance manquante) |
| Sécurité / éthique | Aucune clé dans Git (contrôlé par la CI), règles R1 à R7, garde-fou de publication, personas synthétiques | Validation des sorties au-delà de l'auditeur LLM |

**Décision de mise en service : NO-GO** pour un service exploitable (pas de déploiement, de monitoring ni de test de
charge) ; **GO** pour la démonstration du POC.

## 9. Sécurité, conformité et éthique

- **Règles R1 à R7** (Arthur) appliquées dans les visuels, l'interface et le PDF : « Image générée par IA » et
  marquage dans le PNG (AI Act, art. 50), pas d'avant/après, « Recommandation générée par IA — à valider par un
  humain », « Client simulé », étiquette sur chaque chiffre, aucune publication sans humain, aucune allégation interdite.
- **Revue de l'interface :** R1 à R6 conformes ; R5 non conforme (pastille « Conforme » sans étiquette) et R7 :
  4 scénarios recommandés sur 8 portent des promesses sans preuve, affichées « Conforme ».
- **Biais :** teinte de peau des visuels (mesuré et corrigé), peaux sensibles sous-représentées dans les personas.
- **Limites :** clientes simulées, pas des preuves de marché ; un seul relecteur humain, non juriste.

## 10. Contributions

| Membre | Contributions principales (PR fusionnées) |
|---|---|
| mike-brady1 | Chaîne multi-LLM et banc d'évaluation (4 systèmes, vérifications automatiques, bandit, exécution parallèle, CI) ; coordination (plan, comptes API) ; 2 exécutions réelles dont la référence ; PR #1 à #6, #11, #13, #17, #19, #20 ; relectures #7, #8, #10, #25 |
| Erminio | Audit du dépôt ; expérience de diffusion corrigée, exécutée et annotée ; comparaison FLUX.2 ; 8 visuels ; personas « vision » ; PR #7, #9, #14, #15, #16, #21, #22, #23, #27 ; relectures #24, #26 |
| Arthur | Grille de relecture et sources des personas ; règles R1 à R7 ; relecture humaine à l'aveugle ; décision corrigée ; cas C11 et C12 ; revue de l'interface ; PR #8, #10, #25, #28, #29 ; relectures #13, #17, #19, #20 |
| Joseph | Interface Streamlit (3 vues, analyse en direct, rapport PDF client) ; rapport C3, présentation, démo ; PR #12, #18, #24, #26 ; relectures et fusions #6, #9, #11, #14, #15, #16, #21, #22, #23 |

## 11. Ce qui reste à faire

| Priorité | Action | Responsable | Bloqué par |
|---|---|---|---|
| 1 | Afficher « Conforme selon l'auditeur IA » (cartes, détail, PDF) ; retirer « 100 % contre 80 % » des diapositives 5 et 8 | Joseph | — |
| 1 | Corriger les 4 scénarios aux promesses sans preuve ; durcir la consigne G2 de l'auditeur | mike-brady1, Arthur | budget (nouvelle exécution) |
| 2 | 3 exécutions réelles sur les prompts v0.3 (variance, vérification de C07, C11, C12) | mike-brady1 | **budget : ≈ 2 € par exécution** |
| 2 | Exécution exhaustive et rejeu du bandit | mike-brady1 | budget |
| 2 | Lancer les personas « vision » (480 appels, ≈ 0,2 $ *encore hypothétique*) | Erminio | clé OpenAI |
| 2 | Analyse en direct avec les vraies clés, trace conservée | Joseph, mike-brady1 | clés et budget |
| 3 | Étape de fusion des scénarios et son contrôle | mike-brady1, Arthur | — |
| 3 | Baselines sur le même modèle que le mono-fournisseur | mike-brady1 | budget |
| 3 | TP09 : API avec health/readiness, Docker Compose, deux paliers de charge, panne contrôlée, tableau de bord, SLO et alertes, runbook | équipe | répartition à décider |
| 3 | Green AI : énergie et CO₂e (méthode et facteur d'émission explicites) ; tokens par appel | équipe | — |
| 3 | Seconde annotation à l'aveugle (teintes, relecture), noms complets des membres, tag stable du dépôt | équipe | — |

**Budget.** Les exécutions réelles sont suspendues : chaque évaluation complète coûte environ 2 €, y compris quand elle
échoue (3 lancements sur 5 ont échoué ou ont été interrompus), et un seul membre paie la partie Anthropic. Pistes :
budget commun, exécution limitée au système candidat, moins de cas, ou modèle moins cher (résultats non comparables).

## 12. Checklist du rendu final

| Élément demandé | État |
|---|---|
| Rapport de groupe | Ce document ; à compléter par le ROI chiffré et le Green AI |
| Dépôt Git (code, tests, configuration sans secret, README, lancement) | Fait ; tag stable à poser |
| Documentation d'architecture et d'industrialisation | Architecture faite ; industrialisation partielle (section 8) |
| Résultats et preuves (tests, sorties, traces, benchmark, coûts) | Faits pour J1 et la comparaison J2 ; charge, panne, dashboard et Green AI manquants |
| Contributions (noms, rôles, preuves) | Fait, noms complets à compléter |
| Démonstration (5 min) | Scénario `docs/demo.md` prêt |
