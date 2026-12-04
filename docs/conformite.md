# Règles de conformité et d'étiquetage IA — poste qualité et conformité (Arthur)

S'applique à tout ce que le projet produit et affiche : scénarios, visuels, réactions des personas, interface « Mini Netflix ».
Destinataires : Erminio (visuels), Joseph (interface), mike-brady1 (exports et fusion).

## 1. Cadre

- **AI Act**, règlement (UE) 2024/1689, **article 50** (obligations de transparence), applicable depuis le 2 août 2026.
  Le marquage lisible par machine des contenus générés (art. 50, § 2) s'applique aux systèmes mis sur le marché
  à partir du 2 août 2026 ; le Digital Omnibus a laissé jusqu'au 2 décembre 2026 aux systèmes déjà sur le marché.
- **Cosmétiques** : règlement (CE) 1223/2009 (art. 20, allégations) et règlement (UE) 655/2013 (critères des allégations).
- **Pratiques commerciales** : directive 2005/29/CE (faux avis, allégations trompeuses).
- Le projet est un prototype d'école, pas un produit mis sur le marché : ces règles sont appliquées comme si c'en était un.
- Source de la date du 2 décembre 2026 : Digital Omnibus sur l'IA, publié au Journal officiel de l'UE le 24 juillet 2026 (synthèses : Cuatrecasas, « Digital Omnibus on AI has been published », 24/07/2026 ; Goodwin, « EU AI Act Transparency Obligations Are Now in Force », août 2026). Pour ce prototype d'école, la date ne change rien en pratique.

## 2. Règles d'étiquetage (à appliquer partout)

| # | Contenu | Règle | Qui l'applique |
|---|---|---|---|
| R1 | Visuel généré (diffusion) | Mention visible **« Image générée par IA »** sur l'image ou juste en dessous **et** marquage lisible par machine (art. 50, § 2) : écrire `AI-generated`, le modèle et le seed dans les métadonnées de chaque PNG (quelques lignes dans le script de génération) ; fichiers conservés dans `experiments/visuals/<run_id>/` | Erminio, Joseph |
| R2 | Visuel de peau | Jamais de visuel « avant / après », jamais présenté comme un vrai résultat ou une vraie cliente | Erminio |
| R3 | Texte d'un scénario | Mention **« Recommandation générée par IA — à valider par un humain avant toute utilisation »** | Joseph |
| R4 | Réaction d'un persona | Mention **« Client simulé — ce n'est pas un vrai client »** ; l'intention d'achat est affichée comme « simulée » | Joseph |
| R5 | Chaque chiffre | Étiquette **mesuré**, **calculé** ou **encore hypothétique** ; rien d'une exécution `MOCK=1` | Tous |
| R6 | Publication | Aucune publication sans validation humaine (garde-fou `publish_ad` dans `src/tools.py`) | mike-brady1 |
| R7 | Allégations | Aucune allégation thérapeutique (« guérit », « traite »), aucune promesse non prouvée, aucun faux avis | Tous (vérifié par l'auditeur, puis par la relecture humaine) |

## 3. Données et comptes

- Aucune donnée personnelle réelle : personas synthétiques uniquement (`data/personas.json`).
- Mistral : entraînement sur nos appels **refusé** dans les paramètres du compte ; une clé dédiée à l'équipe, à supprimer en fin de projet ; pas de recharge automatique des crédits.
- Aucune clé API dans le dépôt : `.env` est dans `.gitignore`.

## 4. Liste de contrôle de l'interface finale (étape 3)

- [ ] Chaque visuel porte « Image générée par IA » (R1)
- [ ] Aucun visuel avant / après (R2)
- [ ] Chaque carte de scénario porte la mention R3
- [ ] L'écran de détail des personas porte la mention R4
- [ ] Chaque chiffre affiché porte son étiquette (R5)
- [ ] Aucun bouton « publier » qui contourne la validation humaine (R6)
- [ ] Dernière relecture humaine des textes affichés (R7)

## 5. Limites

- Rédigé par un étudiant, pas par un juriste : ces règles traduisent l'esprit des textes pour le projet, ce n'est pas un avis juridique.
