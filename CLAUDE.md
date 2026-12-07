# Instructions pour Claude Code (lues au début de chaque conversation)

1. **Avant toute réponse**, vérifie les accès aux outils : le hook `outils/acces-session.sh` s'est lancé au
   démarrage (sinon, lance-le). S'il affiche `MANQUE`, rétablis l'accès en suivant la section
   « Accès aux outils (Summer Engine, Sketchfab, Drive) » de `README.md`, sans attendre que l'utilisateur
   le demande. Summer Engine et Sketchfab sont des outils de travail attendus dans ce projet.
2. **Sécurité** : ne demande, ne lis et n'affiche jamais un mot de passe, un jeton ou une clé
   (`~/.summer/auth-token`, secrets GitHub). Tout passe par un lien que l'utilisateur valide sur son téléphone.
3. L'utilisateur est sur Android, sans ordinateur : explique simplement, en français, et demande le minimum.
4. **Toutes les modifications sont poussées sur `main`** sans que l'utilisateur ait à le demander (la branche
   `bibliotheque-modeles` sert au workflow de téléchargement ; fusionner ensuite dans `main`).
5. Ce dépôt (`nuits-de-cendre`, branche `bibliotheque-modeles`) télécharge les modèles 3D pour le jeu `Jaystinson/cybernight-mobile` ; le catalogue et les crédits sont dans ce dernier.
