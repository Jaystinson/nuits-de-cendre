#!/bin/bash
# Vérifie, au début d'une session Claude Code, que les accès aux outils de recherche de modèles
# et d'animations sont en place. N'affiche JAMAIS un jeton ni un identifiant.
# Lancé automatiquement par .claude/settings.json (hook SessionStart) ; sortie lue par Claude.

ok()  { echo "OK      $1"; }
ko()  { echo "MANQUE  $1"; MANQUE=1; }
MANQUE=0

code=$(curl -sS -m 8 -o /dev/null -w '%{http_code}' https://www.summerengine.com/ 2>/dev/null)
if [ -n "$code" ] && [ "$code" != "000" ]; then
  ok "réseau : summerengine.com joignable"
else
  ko "réseau : summerengine.com bloqué -> la session n'utilise pas l'environnement « cybernight-nuits-de-cendre » (voir README, étape 1)"
fi

if [ -s "$HOME/.summer/auth-token" ]; then
  ok "Summer Engine : connexion présente dans ce conteneur"
else
  ko "Summer Engine : pas de connexion -> faire l'étape 2 du README (lien à valider sur le téléphone de l'utilisateur)"
fi

if [ -d /home/user/nuits-de-cendre/.git ]; then
  ok "Sketchfab : dépôt nuits-de-cendre présent (c'est lui qui télécharge, avec ses secrets GitHub)"
else
  ko "Sketchfab : dépôt nuits-de-cendre absent -> add_repo (accès push) puis cloner dans /home/user/nuits-de-cendre (README, étape 3)"
fi

if [ "$MANQUE" = 1 ]; then
  echo ">> Il manque des accès : lire README.md (section « Accès aux outils ») et les rétablir AVANT de répondre à l'utilisateur."
  echo ">> Ne jamais demander ni afficher de mot de passe, jeton ou clé : tout passe par un lien validé par l'utilisateur."
else
  echo ">> Tous les accès sont en place."
fi
exit 0
