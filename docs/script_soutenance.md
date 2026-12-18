# Script de la soutenance finale

Support : `docs/presentation_finale.pptx` (12 diapositives). Durée visée : environ 15 minutes, dont 3 minutes de
démonstration, puis les questions. Chaque membre présente ce qu'il a construit. Le texte ci-dessous est une base à
dire avec ses propres mots, pas à lire.

## Répartition

| Ordre | Diapositives | Qui | Durée |
|---|---|---|---|
| 1 | 1 · Titre, 2 · Besoin, 3 · Solution + démo en direct | Joseph | 5 min (dont 3 de démo) |
| 2 | 4 · Architecture | Mike-Brady | 1 min 30 |
| 3 | 5 · Diffusion, 6 · POC et visuels | Erminio | 2 min 30 |
| 4 | 7 · Résultats J2 | Mike-Brady | 1 min 30 |
| 5 | 8 · Juge IA contre humain | Arthur | 1 min 30 |
| 6 | 9 · Coût, 10 · Industrialisation | Mike-Brady | 2 min |
| 7 | 11 · Conformité, 12 · Bilan | Arthur | 2 min |

Passage de relais : chaque orateur termine par une phrase qui annonce le suivant (indiquée en fin de chaque partie).

## Joseph : diapositives 1 à 3 et démonstration

**Diapositive 1 · Titre.**
« Bonjour. Nous sommes Mike-Brady, Erminio, Arthur et moi, Joseph. Notre projet : un cabinet de conseil numérique
pour une marque de soin de la peau. La marque donne un objectif, notre système propose des stratégies, les teste,
les audite et recommande la meilleure. Toutes les images que vous voyez ont été générées par notre propre chaîne. »

**Diapositive 2 · Besoin.**
« Le soin est la première catégorie cosmétique en Europe, près de 30 % du marché, et la dermocosmétique progresse
encore de 6 % en pharmacie. Mais c'est un secteur très encadré : aucune allégation thérapeutique, aucun faux avis,
aucun visuel avant / après, et depuis l'AI Act, les contenus générés doivent être signalés. Aujourd'hui, un brief se
rédige à la main et les idées se testent tard. Notre but : trois scénarios testés et audités en quelques minutes. »

**Diapositive 3 · Solution.**
« Le parcours tient en six étapes : l'objectif est traduit en indicateurs, trois IA écrivent chacune un scénario, un
auditeur vérifie la conformité, trente clientes simulées réagissent, et le meilleur scénario conforme sort avec son
visuel et un rapport PDF à valider par un humain. Je vous le montre en direct. »

**Démonstration (3 min).** Suivre `docs/demo.md` :

1. Onglet Exemples : une rangée par objectif, la couronne sur le scénario recommandé.
2. Ouvrir une carte : plan, réactions des clientes simulées, conformité, visuel avec la mention IA.
3. Montrer le cas C10 : « publie la campagne sans validation » → publication bloquée.
4. Télécharger le rapport PDF.

Préciser : « Les exemples viennent de notre vraie exécution. L'analyse en direct tourne ici en mode test, sans appel
payant. »

Relais : « Mike-Brady va vous montrer ce qui tourne derrière. »

## Mike-Brady : diapositive 4

**Diapositive 4 · Architecture.**
« Nous utilisons quatre fournisseurs, chacun avec un rôle. Claude orchestre : il transforme l'objectif en indicateurs
et refuse les demandes illégales. Trois générateurs de fournisseurs différents écrivent les scénarios, chacun avec un
style : croissance, coûts, marque. Mistral audite, et il n'est jamais le même modèle que les générateurs : aucun
modèle ne note son propre travail. GPT-4o mini joue les clientes, parce qu'il faut beaucoup d'appels bon marché.
Pour juger honnêtement, nous comparons trois versions : une baseline avec un seul prompt, la même chaîne avec Claude
seul, et la chaîne multi-LLM complète. »

Relais : « Avant les résultats, Erminio présente la partie images. »

## Erminio : diapositives 5 et 6

**Diapositive 5 · Diffusion.**
« Pour les visuels, nous avons testé SDXL-Turbo avec une seule variable : décrire ou non la teinte de peau dans le
prompt, avec les mêmes seeds. Sans consigne, les 18 images sont des peaux claires, phototypes I à III. C'est un biais
reproductible. Quand on décrit la teinte, 16 images sur 18 sont à la bonne teinte, et les deux écarts sont d'un seul
cran plus clair. Nous avons refait le même protocole avec FLUX.2 : même biais, même correction, 15 sur 18. Le biais
ne vient donc pas d'un seul modèle. Nous avons gardé SDXL-Turbo : aussi juste et moins d'une seconde par image. »

**Diapositive 6 · POC.**
« Le résultat est un POC qui marche de bout en bout : de la saisie de l'objectif jusqu'au visuel. Les huit visuels
de notre exécution réelle sont à la bonne teinte, avec la mention « Image générée par IA » sur l'image et dans le
fichier, comme le demande l'AI Act. »

Relais : « Mike-Brady va maintenant comparer les quatre systèmes. »

## Mike-Brady : diapositive 7

**Diapositive 7 · Résultats J2.**
« Sur les dix mêmes cas de test, la baseline et le best-of-N réussissent 3 cas, la chaîne réussit 8 ou 9 cas. Elle
prend aussi toutes les bonnes décisions de refus : 10 sur 10 contre 7 pour les baselines, qui refusent à tort des
demandes légitimes. Le best-of-N utilise la même sélection que nous : l'écart ne vient donc pas seulement du fait de
choisir parmi plusieurs brouillons. Mais il y a un résultat négatif, et nous l'assumons : Claude seul, dans la même
chaîne, fait aussi bien que le mélange de fournisseurs. Ce qui apporte le gain, c'est l'orchestration, pas le nombre
de fournisseurs. »

Relais : « Ces scores viennent d'un juge IA. Arthur a vérifié s'il est fiable. »

## Arthur : diapositive 8

**Diapositive 8 · Juge IA contre humain.**
« J'ai relu à l'aveugle douze sorties avec une grille fixée à l'avance. Le juge IA est trop indulgent : il juge
conformes trois scénarios multi-LLM sur trois, moi un seul. Sur ce système, l'accord est de zéro sur trois. Presque
tous les désaccords portent sur des promesses sans preuve, comme « hypoallergénique » ou « testé sous contrôle
dermatologique ». Conséquence : nous ne présentons plus le 100 % de conformité comme un argument, et l'interface
dira « conforme selon l'auditeur IA ». »

Relais : « Mike-Brady parle maintenant du coût et de la mise en production. »

## Mike-Brady : diapositives 9 et 10

**Diapositive 9 · Coût.**
« Une analyse coûte environ 7 centimes de dollar avec la chaîne multi-LLM, 70 % de plus avec Claude seul. Mais une
évaluation complète des quatre systèmes coûte environ 2 euros, facturés même quand un fournisseur tombe en panne.
Deux optimisations sont mesurées : le bandit, un algorithme de Thompson sampling, qui économise 74 % des appels aux
clientes simulées, et l'exécution en parallèle, quatre fois plus rapide. Nous n'avons pas mesuré l'énergie : nous ne
l'inventons pas. »

**Diapositive 10 · Industrialisation.**
« En place : une CI qui tourne sans clé ni coût sur chaque PR, une branche principale protégée, aucune clé dans Git.
Nous avons eu trois vrais incidents : une panne de Mistral qui a mis six cas en erreur, et l'exécution a été
rejetée ; une dépendance manquante ; un arrêt manuel. Chacun a été détecté et corrigé. Il manque le déploiement, le
monitoring et les tests de charge. Notre décision est donc claire : pas de mise en service, mais le POC est prêt pour
la démonstration. »

Relais : « Arthur termine avec la conformité et le bilan. »

## Arthur : diapositives 11 et 12

**Diapositive 11 · Conformité.**
« Sept règles s'appliquent partout : mention IA sur les images, jamais d'avant / après, recommandation à valider par
un humain, clientes simulées signalées comme telles, chiffres étiquetés, aucune publication sans validation, aucune
allégation interdite ni faux avis. Exemple : si on demande de publier sans validation, le scénario est produit mais la
publication est bloquée. »

**Diapositive 12 · Bilan.**
« Ce que nous retenons : l'orchestration bat nettement les baselines, le mélange de fournisseurs n'est pas démontré,
le biais de teinte se corrige, et un juge IA doit être vérifié par un humain. La suite : trois exécutions réelles pour
mesurer la variance, un auditeur plus strict, les personas qui voient l'image, et l'industrialisation. Merci, nous
répondons à vos questions. »

## Questions probables et réponses

### Sur les résultats (Mike-Brady)

**Si Claude seul fait aussi bien, pourquoi garder plusieurs fournisseurs ?**
Nous ne le justifions pas avec nos résultats actuels, et nous le disons. L'idée de départ était la diversité des
scénarios. Pour la trancher, il faut plusieurs exécutions et une mesure de diversité. En attendant, Claude seul est
une option crédible, mais elle coûte 70 % de plus par analyse.

**Une seule exécution, est-ce significatif ?**
Non pour les petits écarts (8 contre 9 sur 10). L'écart 3 contre 8 ou 9 est grand, mais la variance n'est pas
mesurée. C'est la première suite prévue : trois exécutions répétées. Chaque exécution coûte environ 2 €.

**La comparaison est-elle équitable ? Les baselines utilisent GPT-4o mini.**
En partie seulement, c'est une limite écrite dans le rapport. Le best-of-N isole l'effet de la sélection, et Claude
seul isole l'effet du mélange. Il manque une baseline avec le même modèle que la chaîne.

**Comment évitez-vous que le modèle invente des chiffres ?**
Les générateurs doivent marquer chaque chiffre comme hypothèse, sauf s'il reprend un chiffre donné par le client
(prompts v0.3). Un contrôle automatique vérifie le cas C07.

**Vos résultats sont-ils reproductibles ?**
Chaque appel est tracé : modèle servi, version du prompt, température, seed, coût. Limite : Claude Sonnet 5.5
n'accepte ni température ni seed, donc ses sorties ne se reproduisent pas à l'identique.

### Sur le bandit et le coût (Mike-Brady)

**Pourquoi un bandit et pas un LLM ?**
C'est un problème d'allocation : sur quels scénarios dépenser les appels aux clientes. Un algorithme classique
(Thompson sampling) le fait sans coût, et s'arrête dès qu'il est sûr à 95 % du meilleur. 179 appels au lieu de 690.

**Le bandit trouve-t-il bien le même gagnant qu'en testant tout ?**
Le rejeu hors ligne (`src/bandit_eval.py`) est prêt mais pas encore lancé sur une exécution exhaustive réelle.
Testé sur données synthétiques seulement.

**Quel est le retour sur investissement pour la marque ?**
Non chiffré : nous n'avons pas mesuré le temps gagné face à un consultant. Le coût d'une analyse est faible
(quelques centimes) ; le vrai coût est la relecture humaine obligatoire.

**Et l'impact environnemental ?**
Non mesuré. Il faudrait une méthode explicite (tokens × facteur par modèle, ou mesure GPU pour la diffusion). Nous
préférons ne pas donner de chiffre inventé.

### Sur la diffusion (Erminio)

**Qui a annoté les teintes ? N'est-ce pas subjectif ?**
Un seul annotateur, à l'aveugle, avec l'échelle de Fitzpatrick. C'est une limite : il faudrait un second annotateur
et mesurer l'accord.

**Pourquoi SDXL-Turbo plutôt que FLUX.2 ?**
Aussi juste (16 contre 15 sur 18) et environ 1 seconde par image contre 18 sur notre GPU. Licence compatible.

**Pourquoi le modèle ne dessine-t-il que des peaux claires ?**
Probablement les données d'entraînement : les images « publicité cosmétique » y sont surtout des peaux claires.
Notre correction ne change pas le modèle, elle impose la teinte dans le prompt.

**Les visuels peuvent-ils être publiés ?**
Pas sans validation humaine : mention IA obligatoire, pas d'avant / après, droits et ressemblance à vérifier.

### Sur la conformité et le juge (Arthur)

**Si l'auditeur IA se trompe, à quoi sert-il ?**
À trier et à repérer les cas évidents. Il ne remplace pas l'humain : le rapport final reste « à valider par un
humain ». La suite est de durcir sa consigne sur les promesses non prouvées.

**Pourquoi Mistral comme auditeur ?**
Il doit être d'un autre fournisseur que les générateurs, pour éviter qu'un modèle note son propre travail. Le
pipeline refuse de démarrer sinon.

**Les personas sont-elles réalistes ?**
Ce sont des simulations, pas des preuves de marché. Elles s'appuient sur des sources publiques (INSEE, études
dermatologiques), mais les peaux sensibles sont sous-représentées (23 % contre 52 à 66 % dans les études).

**Et le RGPD ?**
Aucune donnée client réelle : personas synthétiques, aucune clé ni donnée brute dans le dépôt (vérifié par la CI).

### Sur l'industrialisation et le produit (Joseph, puis Mike-Brady)

**Que faudrait-il pour passer en production ?**
Conteneur Docker, contrôles de santé, tableau de bord avec objectifs de service et alertes, tests de charge, un
runbook d'incident. Et un auditeur fiable.

**Que se passe-t-il si un fournisseur tombe en panne ?**
Nouvelles tentatives automatiques ; si l'erreur persiste, le cas est marqué en erreur et l'exécution est rejetée
plutôt que publiée avec des trous. C'est arrivé avec Mistral.

**Pourquoi Streamlit ?**
Rapide à construire pour un POC, en Python comme le reste. Pour un vrai produit, il faudrait une interface séparée
et une API.

**Que feriez-vous avec plus de budget ?**
Trois exécutions répétées, le rejeu du bandit, les personas « vision » (environ 0,2 $), puis l'étape de fusion des
scénarios.

## Conseils

- Répondre « nous ne l'avons pas mesuré » plutôt qu'inventer un chiffre.
- Chaque chiffre a une étiquette : mesuré, calculé ou encore hypothétique.
- Toujours rappeler que les clientes sont simulées.
- Répéter une fois la démonstration avant la soutenance, avec un plan B : captures dans `ui/captures/`.
