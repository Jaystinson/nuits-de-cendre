# Procédure : trouver, télécharger et importer un modèle 3D

À lire avant toute tâche qui a besoin d'un modèle. **Ne jamais répondre « je ne sais pas télécharger un modèle »** :
cette procédure a servi pour tous les modèles du jeu (véhicules, personnages, armes, bâtiments).

## 1. D'abord ce qui existe déjà

1. `docs/inventaire_ressources.md` : ressources déjà fournies et leur état (une ressource « écartée » peut être reprise
   si la raison ne tient plus).
2. `assets/` : modèles déjà convertis (`decor/`, `vehicules/`, `armes/`, `personnages/`).
3. Le **Google Drive de l'utilisateur** (outil MCP Google Drive : `search_files` puis `download_file_content`,
   ou téléchargement direct `https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t`).
   Dossiers : « CyberNight » (modèles Meshy R01 à R40), « New » (personnages riggés, véhicules, bâtiments),
   packs Synty (`.unitypackage`) et Unreal (`.uasset`, convertis par `outils/conversion/ue_*.py`).

Une ressource fournie par l'utilisateur est utilisable sans crédit (licence « fourni-utilisateur »).

## 2. Sinon, chercher en ligne (licences CC0 ou CC BY seulement)

```bash
python3 tools/telecharger_modele.py chercher "cyberpunk vending machine"
```

Le script interroge Sketchfab (modèles téléchargeables, triés par popularité, licence affichée) et Poly Haven (CC0).
Les lignes `[OK ]` sont utilisables, `[NON]` jamais (licences NC, ND, éditoriales, payantes).

**Summer Engine** : pas d'API publique utilisable depuis ce conteneur. Exporter le modèle en `.glb` depuis Summer
Engine (ou le déposer sur le Drive), puis passer à l'étape 4 avec `convertir`.

## 3. Télécharger et convertir en une commande

```bash
# Sketchfab (jeton requis : variable SKETCHFAB_TOKEN, compte gratuit, Paramètres > Password & API)
python3 tools/telecharger_modele.py telecharger sketchfab <uid> distributeur --taille 2.0 --dossier decor
# Poly Haven (aucun jeton)
python3 tools/telecharger_modele.py telecharger polyhaven <id> poubelle --taille 1.2 --dossier decor
```

Le script refuse toute licence autre que CC0 / CC BY, convertit, et ajoute la ligne de crédit à `assets/CREDITS.md`.

## 4. Fichier déjà sur le disque (Drive, Summer Engine, export manuel)

```bash
python3 tools/telecharger_modele.py convertir chemin/modele.glb distributeur --taille 2.0 --dossier decor \
    --auteur "Nom de l'auteur" --licence CC-BY-4.0 --source "https://..."
# ressource du Drive de l'utilisateur :
python3 tools/telecharger_modele.py convertir drive/R12.glb estrade --taille 6 --dossier decor \
    --auteur "Drive utilisateur" --licence fourni-utilisateur --source "Drive CyberNight R12"
```

Chaîne utilisée (Blender en module Python : `pip install bpy==5.1.2`, Python 3.13) :
- `outils/conversion/importer_modele.py source sortie taille_m triangles_max` : échelle en mètres, origine au centre
  du sol, objets fusionnés par matériau, décimation ;
- `outils/conversion/glb_tex.py sortie final px jpeg` : textures réduites (1024 px bâtiments, 512 px accessoires).

Cas particuliers (scripts dédiés, voir `outils/conversion/README.md`) :
- véhicule : `vehicule_drive.py` (avant vers -Z, longueur 4,5 m) puis `portiere.py` (portière conducteur
  séparée, nommée `Portiere_G`, charnière à l'avant, habitacle sombre) ;
- arme : `arme_drive.py` (tenue par l'os `prop_r`, canon vers -Y) ;
- personnage : `meshy_pnj.py` + `ual_retarget.py` (squelette et animations du jeu).

## 5. Vérifier dans le jeu

1. `godot --headless --import .`
2. Dimensions : un script `-s` qui charge le `.glb` et imprime son AABB (voir l'historique de `scripts/lieux.gd`).
3. Capture visuelle : `xvfb-run -a godot --rendering-method mobile -- --capture` (images dans
   `~/.local/share/godot/app_userdata/Cybernight/capture_*.png`, positions dans `scripts/capture.gd`).
4. Performances : `tools/banc_perf.sh` avant et après.
5. Mettre à jour `docs/inventaire_ressources.md`.

## Accès réseau de l'environnement cloud

Si le script affiche `403 … no rule or network setting allows this host`, l'environnement n'autorise pas l'hôte.
Hôtes nécessaires : `api.sketchfab.com`, `sketchfab.com`, `media.sketchfab.com` (fichiers), `api.polyhaven.com`,
`dl.polyhaven.org`. Les ajouter aux hôtes autorisés de l'environnement (réglages de l'environnement Claude Code,
ou outil `update_environment` avec l'accord de l'utilisateur), et enregistrer le jeton Sketchfab comme secret
réseau (outil `request_credential`, hôte `api.sketchfab.com`, en-tête `Authorization`, préfixe `Token`)
plutôt que dans une variable visible. Le Drive de l'utilisateur, lui, reste accessible par l'outil MCP.
