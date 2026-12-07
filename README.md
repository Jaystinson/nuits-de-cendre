# nuits-de-cendre
Nuits de Cendre : jeu de survie 1001 nuits base sur le moteur libre Flare (mod, patch moteur, compilation Android).

## Ce dépôt sert à télécharger des modèles 3D

Le dossier `modeles/` contient `fetch.py` et le workflow `.github/workflows/modeles.yml` : on écrit une
recherche dans `modeles/demande.json`, on pousse sur la branche `bibliotheque-modeles`, et GitHub télécharge les
modèles libres (Sketchfab, Summer Engine, Poly Haven) dans `modeles/bibliotheque/`. Le jeu qui les utilise est
`Jaystinson/cybernight-mobile`.

## Accès aux outils (Summer Engine, Sketchfab, Drive) : marche à suivre

> **Pour Claude Code : à faire au début de CHAQUE conversation, avant de répondre.**
> Le hook `outils/acces-session.sh` (lancé automatiquement) dit ce qui manque. Rétablis les accès
> manquants en suivant les étapes ci-dessous, sans rien demander d'autre à l'utilisateur que de
> **valider un lien sur son téléphone**. Ne demande, ne lis et n'affiche jamais un mot de passe,
> un jeton ou une clé (par exemple `~/.summer/auth-token`).

**Pourquoi ça marche dans une session et pas dans une autre.** Une session Claude Code tourne dans un
conteneur dont le réseau est filtré. Par défaut, `summerengine.com`, Sketchfab et Google Drive y sont
**bloqués** (erreur 403 du proxy). Et la connexion à Summer est enregistrée *dans le conteneur* : elle
disparaît avec lui. Chaque nouvelle session doit donc (1) tourner dans le bon environnement et
(2) refaire la connexion Summer.

### 1. Environnement : « cybernight-nuits-de-cendre »

C'est un environnement personnel de l'utilisateur qui autorise ces adresses (en plus des gestionnaires de
paquets) : `www.summerengine.com`, `mcp.summerengine.com`, `mcp.summer.games`,
`res.cloudinary.com`, `bjhcdenhsahdyirbbzlx.supabase.co`, `drive.google.com`, `drive.usercontent.google.com`.

- **L'utilisateur choisit cet environnement quand il démarre la session** (menu des environnements de
  l'application Claude). C'est la cause n°1 des sessions « sans accès » : elles ont démarré sur
  l'environnement par défaut.
- Si la session est sur un autre environnement, ou si un hôte manque : Claude lit `get_environment`,
  puis propose `update_environment` (ajout des hôtes ci-dessus) ou `create_environment`. L'utilisateur
  approuve la fenêtre qui s'affiche.

### 2. Summer Engine (recherche et téléchargement de modèles, animations, MCP)

1. Lancer la connexion en arrière-plan (le proxy impose `NODE_USE_ENV_PROXY=1`) :
   `NODE_USE_ENV_PROXY=1 nohup timeout 900 npx -y summer-engine@latest login > "$SCRATCH/login.out" 2>&1 &`
2. Lire le lien `https://www.summerengine.com/login?cli_session=…` dans `login.out` et le donner à
   l'utilisateur. Il l'ouvre **sur son téléphone**, **désactive « Spend credits »** et appuie sur
   **Yes, sign in**. Le lien vaut 15 minutes.
3. Attendre que `~/.summer/auth-token` existe (ne pas l'afficher), puis relier l'agent :
   `NODE_USE_ENV_PROXY=1 npx -y summer-engine@latest setup claude-code --yes`
4. Les outils `mcp__summer-engine__*` apparaissent (au besoin après un redémarrage de la session) :
   `ToolSearch` « select:mcp__summer-engine__summer_search ». La recherche de modèles gratuits :
   `summer_call` avec `op: "assets.search"` (239 000 modèles CC0 / CC BY).
5. N'utilise pas `login --store` : la connexion « boutique » ne marche pas depuis un téléphone et n'est pas utile.

### 3. Sketchfab (via le dépôt `nuits-de-cendre`)

Le conteneur ne peut pas ouvrir Sketchfab directement. C'est une **GitHub Action** du dépôt
`Jaystinson/nuits-de-cendre` qui télécharge, avec les secrets GitHub `SKETCHFAB_TOKEN` et `SUMMER_TOKEN`
(déjà enregistrés par l'utilisateur : ne jamais les demander).

1. Ce dépôt doit être attaché à la session : `add_repo` (owner `Jaystinson`, repo `nuits-de-cendre`,
   `access: "push"`), cloné dans `/home/user/nuits-de-cendre` puis `register_repo_root`. Branche `bibliotheque-modeles`.
2. Écrire `modeles/demande.json` : `{"recherche": "neon bar", "nombre": 8, "dossier": "mon-dossier", "sources": ["sketchfab","summer","polyhaven"]}`
   (`sources` facultatif ; Sketchfab : modèles téléchargeables CC0 / CC BY, 40 Mo max).
3. `git commit` + `git push origin bibliotheque-modeles` : le workflow `modeles.yml` se lance, télécharge
   dans `modeles/bibliotheque/<dossier>/` et recommit les fichiers. Attendre sa fin avec
   `gh api repos/Jaystinson/nuits-de-cendre/actions/runs?head_sha=<sha>`, puis `git pull --rebase`.
4. Les modèles CC BY obligent à **citer l'auteur** : noter chaque modèle utilisé dans `docs/bibliotheque/CATALOGUE.md` du dépôt du jeu (`Jaystinson/cybernight-mobile`).

### 4. Google Drive (packs d'animations partagés par l'utilisateur)

Les hôtes `drive.google.com` et `drive.usercontent.google.com` de l'étape 1 suffisent : télécharger le
lien partagé avec le connecteur Google Drive ou `curl`. Vérifier la licence du pack avant de l'utiliser.

### Vérifier

`./outils/acces-session.sh` affiche `OK` ou `MANQUE` pour chaque accès (réseau, connexion Summer,
dépôt `nuits-de-cendre`). Il ne montre jamais de secret.
