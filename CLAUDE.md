> # MIGRATION (17/12/2026) : on travaille dans `Jaystinson/mon-atelier`
> (ancien nom : `cybernight-mobile`). Valable pour Claude, Claude Code, Antigravity et toute autre IA.
> - Avant de travailler : pousser le travail en cours, puis passer sur l'atelier (un dossier par projet, voir son `CLAUDE.md`). Ne plus développer dans les anciens dépôts.
> - Si du travail d'ici n'est pas encore dans l'atelier (commits récents, autres branches), le copier dans le dossier du projet avant de continuer. Ne rien supprimer ici.
> - Builds Unity : sur la VM Google Cloud `unity` de l'utilisateur, en priorité. **Ne pas lancer de CI GitHub Actions** (l'utilisateur est facturé) sauf demande explicite. Ajouter `[skip ci]` aux commits qui n'ont pas besoin de CI.
> - Ne jamais faire dépenser d'argent à l'utilisateur.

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


## Kit commun à tous les dépôts (Sketchfab, Summer Engine, Ponytail)

Ces outils sont les mêmes dans tous les dépôts de l'utilisateur (Jaystinson). Les garder alignés.

1. **Accès aux outils** : au début de chaque session, le hook `outils/acces-session.sh` vérifie Summer Engine,
   Sketchfab et Drive. S'il affiche `MANQUE`, rétablir l'accès avec `docs/acces_outils.md`, sans rien demander
   d'autre à l'utilisateur que de valider un lien sur son téléphone. Ne jamais lire ni afficher un jeton ou une clé.
2. **Modèles 3D** : chercher et télécharger soi-même, de façon autonome (Summer Engine, Sketchfab, Poly Haven).
   Procédure : `docs/procedure_telechargement.md` ; outil : `tools/telecharger_modele.py`. Licences : CC0 ou CC BY
   seulement, crédit noté dans le fichier de crédits du projet. Le téléchargement Sketchfab passe par le dépôt
   `Jaystinson/nuits-de-cendre` (branche `bibliotheque-modeles`), qui porte les secrets et la bibliothèque (~2 Go) :
   ne pas le supprimer. Adapter les chemins de sortie du script au dossier d'assets du projet (`assets/` ou `Assets/`).
3. **Ponytail** : skill dans `.claude/skills/ponytail/`. Seulement pour les tâches de qualité secondaire
   (prototypes jetables, scripts d'outils, tests rapides, données répétitives, correctifs triviaux). Jamais sur le
   jeu lui-même (finition, gameplay, performances).
4. **Mode caveman** : réponses brèves, résultat d'abord, faits gardés ; désactivé seulement par « stop caveman ».

## Skill `/watch` : regarder des vidéos (ajouté le 01/01/2027, demande de l'utilisateur)
Dans `.claude/skills/watch/` (https://github.com/bradautomates/claude-video, commit 03ceb42, MIT). Tire d'une vidéo des images horodatées et le texte parlé, à lire avant de répondre.
- Fichier envoyé par l'utilisateur : `python3 .claude/skills/watch/scripts/watch.py <fichier> --engine local` (ffmpeg requis). Testé le 01/01/2027 : images OK ; sans sous-titres, transcription non testée avec le skill.
- Lien YouTube : moteur `gemini` (clé `GEMINI_API_KEY`) ; il envoie le lien à Google. Testé le 01/01/2027 en session cloud : OK avec `WATCH_GEMINI_MODEL=gemini-3.5-flash-lite` (le modèle par défaut `gemini-3.7-flash` a répondu 3 fois « surchargé », erreur 503). La réponse vient de Gemini : Claude ne voit pas les images.
- En session cloud, beaucoup de sites bloquent le téléchargement des vidéos.
