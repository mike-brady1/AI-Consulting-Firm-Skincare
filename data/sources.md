# Sources de données pour ancrer les personas (poste qualité, conformité et données — Arthur)

Les 30 personas (`data/personas.json`, générés par `src/make_personas.py`) sont **synthétiques**.
Ce fichier liste, attribut par attribut, les données de marché publiques qui permettent de les ancrer,
et dit pour chacun s'il est **ancré**, **choix de conception** ou **encore hypothétique**.
Règle : on cite les chiffres avec leur source ; on ne copie pas les documents.

## 1. Sources retenues

| # | Source | Donnée utilisée | Accès / réutilisation |
|---|---|---|---|
| S1 | Insee, *Bilan démographique 2025*, Insee Première n° 2087, janvier 2026 — https://www.insee.fr/fr/statistiques/8719824 | 69,1 millions d'habitants au 1er janvier 2026 ; 22 % ont au moins 65 ans | Données publiques Insee, réutilisables avec mention de la source |
| S2 | Insee, *Pyramides des âges* (estimations au 1er janvier 2026, par sexe et âge) — https://www.insee.fr/fr/statistiques/8721456 | Répartition par âge et par sexe des adultes | Idem S1 |
| S3 | Misery L. et al., « Sensitive skin in France: a study on prevalence, relationship with age and skin type and impact on quality of life », *JEADV*, 2018, 32(5), p. 791-795 | Peau « assez » ou « très » sensible : 66,0 % des femmes, 51,9 % des hommes (échantillon de 5 000 personnes, méthode des quotas) | Article scientifique : citation du chiffre avec la référence |
| S4 | Guinot C. et al., « Sun-reactive Skin Type in 4912 French Adults Participating in the SU.VI.MAX Study », *Photochemistry and Photobiology*, 2005, 81(4), p. 934-940 | Phototype ≥ IV (classification de Césarini) : 37 % des femmes, 47 % des hommes ; adultes de 35 à 60 ans | Article scientifique : citation du chiffre avec la référence |
| S5 | Société française de dermatologie, fiche « Classification de Fitzpatrick » — https://www.sfdermato.org | Définition des phototypes I à VI | Référence de définition |
| S6 | Circana, données citées par *Premium Beauty News* (2025) — https://www.premiumbeautynews.com/fr/france-un-marche-de-la-beaute,25436 | La pharmacie est le circuit le plus dynamique du marché français de la beauté | Article de presse : donnée qualitative, pas de parts de marché complètes |

## 2. Attribut par attribut

| Attribut des personas | État actuel (30 personas) | Source | Statut | Action proposée |
|---|---|---|---|---|
| Phototype (I à VI) | 5 par phototype | S4, S5 | **Choix de conception** : équilibré exprès pour tester les biais à égalité, pas représentatif de la France (S4 : la majorité est en dessous de IV) | Ajouter un champ `phototype` séparé (point 4 de l'audit) ; ne pas présenter la répartition comme réaliste |
| Peau sensible | 7 / 30 (23 %), comme type de peau principal | S3 | **Sous-représentée** par rapport à S3 (52 à 66 % des Français se disent sensibles) | Ajouter un champ `peau_sensible: oui/non` indépendant du type de peau, tiré selon S3 (par sexe) |
| Âge | 18 à 67 ans ; 2 / 30 ont 65 ans ou plus | S1, S2 | **Partiellement ancré** : les 65 ans et plus semblent sous-représentés | Recalculer les 3 tranches d'âge à partir de S2 (adultes de 18 ans et plus) |
| Sexe | Implicite dans le libellé (« Étudiante », « Retraité »…) | S2 | **Encore hypothétique** (pas de champ) | Ajouter un champ `sexe` et l'équilibrer selon S2 |
| Canaux d'achat | 2 canaux tirés au hasard par tranche d'âge | S6 | **Encore hypothétique** (seulement qualitatif) | Garder ; signaler l'absence de parts de marché libres |
| Budget par produit | 3 tranches (< 15 €, 15-40 €, > 40 €) | — | **Encore hypothétique** | Chercher un panel de prix publics ; sinon garder l'étiquette |
| Préoccupations (rides, imperfections…) | Listes par tranche d'âge | — | **Encore hypothétique** | Garder l'étiquette |

## 3. Limites

- S3 et S4 sont des déclarations ou classifications sur des échantillons datés (2018, et cohorte SU.VI.MAX des années 1990) : ordres de grandeur, pas des valeurs exactes en 2026.
- Aucune source libre ne donne les budgets ni les parts de marché par circuit : ces attributs restent « encore hypothétiques ».
- Les personas restent des **clients simulés** : même ancrés, leurs réactions ne sont pas des preuves de marché.
- Décision (13/12/2026) : les personas sont gardés tels quels pour le run `20261205-002827-cb1bf1`, afin que les résultats restent comparables ; les attributs sans source restent *encore hypothétiques*.
