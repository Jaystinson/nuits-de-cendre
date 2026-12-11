#!/usr/bin/env python3
"""Cherche, télécharge, vérifie la licence et convertit un modèle 3D pour Cybernight.

Sources prises en charge :
  - Sketchfab (API v3) : recherche publique ; téléchargement avec un jeton (variable SKETCHFAB_TOKEN) ;
  - Poly Haven (API publique, tout est CC0) ;
  - un fichier local (déjà téléchargé du Drive de l'utilisateur ou exporté de Summer Engine).

Licences acceptées : CC0 et CC BY (crédit ajouté automatiquement à assets/CREDITS.md). Tout le reste est refusé.

Exemples :
  python3 tools/telecharger_modele.py chercher "cyberpunk vending machine"
  python3 tools/telecharger_modele.py telecharger sketchfab <uid> distributeur --taille 2.0 --dossier decor
  python3 tools/telecharger_modele.py telecharger polyhaven <id> poubelle --taille 1.2 --dossier decor
  python3 tools/telecharger_modele.py convertir chemin/modele.glb distributeur --taille 2.0 --dossier decor \
      --auteur "Nom" --licence CC-BY-4.0 --source https://...

La conversion utilise la chaîne Blender du projet (bpy 5.1.2, Python 3.13) :
outils/conversion/importer_modele.py (échelle, origine au sol, fusion, décimation) puis glb_tex.py (textures).
Voir docs/procedure_telechargement.md.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONVERSION = os.path.join(RACINE, "outils", "conversion")
CREDITS = os.path.join(RACINE, "assets", "CREDITS.md")
LICENCES_OK = {"cc0": "CC0", "by": "CC-BY-4.0"}
AGENT = "Cybernight-outils/1.0"


def _json(url, jeton=None):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    if jeton:
        req.add_header("Authorization", "Token " + jeton)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"ERREUR HTTP {e.code} sur {url.split('?')[0]} : {e.read()[:300]!r}\n"
                 "403 du proxy = hôte non autorisé par l'environnement (voir docs/procedure_telechargement.md).")
    except urllib.error.URLError as e:
        sys.exit(f"ERREUR réseau sur {url.split('?')[0]} : {e.reason}")


def _telecharger_fichier(url, chemin):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=300) as r, open(chemin, "wb") as f:
        while True:
            bloc = r.read(1 << 20)
            if not bloc:
                break
            f.write(bloc)
    return chemin


# ---------------------------------------------------------------- Recherche

def chercher(requete, nombre):
    q = urllib.parse.urlencode({"type": "models", "q": requete, "downloadable": "true", "count": nombre,
                                "sort_by": "-likeCount"})
    res = _json("https://api.sketchfab.com/v3/search?" + q)
    print(f"Sketchfab — « {requete} » (seules CC0 et CC BY sont utilisables) :")
    for m in res.get("results", []):
        lic = (m.get("license") or {}).get("slug", "?")
        ok = "OK " if lic in LICENCES_OK else "NON"
        print(f"  [{ok}] {m['uid']}  {lic:8} {m.get('faceCount', 0):>7} faces  {m['name'][:50]}  "
              f"par {m['user']['username']}")
    try:
        ph = _json("https://api.polyhaven.com/assets?type=models")
        mots = requete.lower().split()
        trouves = [k for k, v in ph.items() if any(w in (k + " " + " ".join(v.get("tags", []))).lower() for w in mots)]
        print(f"Poly Haven (CC0) : {', '.join(trouves[:15]) or 'rien'}")
    except SystemExit as e:
        print(f"Poly Haven indisponible : {e}")


# ---------------------------------------------------------------- Téléchargement

def depuis_sketchfab(uid, dossier_tmp):
    info = _json(f"https://api.sketchfab.com/v3/models/{uid}")
    lic = (info.get("license") or {}).get("slug", "")
    if lic not in LICENCES_OK:
        sys.exit(f"REFUSÉ : licence « {lic} » (seules CC0 et CC BY sont acceptées).")
    jeton = os.environ.get("SKETCHFAB_TOKEN")
    if not jeton:
        sys.exit("Il faut un jeton Sketchfab : variable SKETCHFAB_TOKEN (compte gratuit, page Paramètres > Mot de passe et API).")
    liens = _json(f"https://api.sketchfab.com/v3/models/{uid}/download", jeton)
    if "glb" in liens:
        chemin = _telecharger_fichier(liens["glb"]["url"], os.path.join(dossier_tmp, "modele.glb"))
    else:
        archive = _telecharger_fichier(liens["gltf"]["url"], os.path.join(dossier_tmp, "modele.zip"))
        with zipfile.ZipFile(archive) as z:
            z.extractall(os.path.join(dossier_tmp, "gltf"))
        chemin = next(os.path.join(r, f) for r, _, fs in os.walk(os.path.join(dossier_tmp, "gltf"))
                      for f in fs if f.endswith(".gltf"))
    meta = {"auteur": info["user"]["username"], "licence": LICENCES_OK[lic],
            "source": info.get("viewerUrl", f"https://sketchfab.com/3d-models/{uid}"), "titre": info["name"]}
    return chemin, meta


def depuis_polyhaven(ident, dossier_tmp):
    fichiers = _json(f"https://api.polyhaven.com/files/{ident}")
    gltf = fichiers.get("gltf", {})
    resolution = "1k" if "1k" in gltf else sorted(gltf)[0]
    entree = gltf[resolution]["gltf"]
    base = os.path.join(dossier_tmp, "ph")
    os.makedirs(base, exist_ok=True)
    chemin = _telecharger_fichier(entree["url"], os.path.join(base, os.path.basename(entree["url"])))
    for rel, inc in entree.get("include", {}).items():
        dest = os.path.join(base, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        _telecharger_fichier(inc["url"], dest)
    meta = {"auteur": "Poly Haven", "licence": "CC0", "source": f"https://polyhaven.com/a/{ident}", "titre": ident}
    return chemin, meta


# ---------------------------------------------------------------- Conversion et crédits

def convertir(source, nom, taille, triangles, dossier, px, meta):
    dest_dir = os.path.join(RACINE, "assets", dossier)
    os.makedirs(dest_dir, exist_ok=True)
    final = os.path.join(dest_dir, nom + ".glb")
    with tempfile.TemporaryDirectory() as t:
        prep = os.path.join(t, "prep.glb")
        subprocess.run([sys.executable, os.path.join(CONVERSION, "importer_modele.py"), source, prep,
                        str(taille), str(triangles)], check=True)
        subprocess.run([sys.executable, os.path.join(CONVERSION, "glb_tex.py"), prep, final, str(px), "jpeg"], check=True)
    print(f"IMPORTÉ : res://assets/{dossier}/{nom}.glb")
    crediter(nom, dossier, meta)


def crediter(nom, dossier, meta):
    if meta["licence"] not in LICENCES_OK.values():
        sys.exit(f"REFUSÉ : licence « {meta['licence']} ».")
    ligne = (f"| `assets/{dossier}/{nom}.glb` | {meta.get('titre', nom)} | {meta['auteur']} | "
             f"{meta['licence']} | {meta['source']} |\n")
    if not os.path.exists(CREDITS):
        with open(CREDITS, "w", encoding="utf-8") as f:
            f.write("# Crédits\n\n| Fichier | Titre | Auteur | Licence | Source |\n|---|---|---|---|---|\n")
    with open(CREDITS, encoding="utf-8") as f:
        if f"`assets/{dossier}/{nom}.glb`" in f.read():
            return
    with open(CREDITS, "a", encoding="utf-8") as f:
        f.write(ligne)
    print("Crédit ajouté à assets/CREDITS.md")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("chercher")
    c.add_argument("requete")
    c.add_argument("--nombre", type=int, default=12)
    for nomcmd in ("telecharger", "convertir"):
        t = sp.add_parser(nomcmd)
        if nomcmd == "telecharger":
            t.add_argument("source", choices=["sketchfab", "polyhaven"])
            t.add_argument("ident")
        else:
            t.add_argument("fichier")
            t.add_argument("--auteur", required=True)
            t.add_argument("--licence", required=True, choices=["CC0", "CC-BY-4.0", "fourni-utilisateur"])
            t.add_argument("--source", required=True)
        t.add_argument("nom")
        t.add_argument("--taille", type=float, default=0.0, help="plus grande dimension en mètres (0 = garder)")
        t.add_argument("--triangles", type=int, default=8000)
        t.add_argument("--dossier", default="decor")
        t.add_argument("--px", type=int, default=1024, help="taille max des textures")
    a = p.parse_args()
    if a.cmd == "chercher":
        chercher(a.requete, a.nombre)
        return
    if a.cmd == "convertir":
        meta = {"auteur": a.auteur, "licence": a.licence, "source": a.source, "titre": a.nom}
        if a.licence == "fourni-utilisateur":
            # Ressource du Drive de l'utilisateur : pas de ligne de crédit obligatoire, mais on la trace.
            meta["licence"] = "CC0"
            meta["auteur"] = a.auteur + " (fourni par l'utilisateur)"
        convertir(a.fichier, a.nom, a.taille, a.triangles, a.dossier, a.px, meta)
        return
    with tempfile.TemporaryDirectory() as t:
        chemin, meta = depuis_sketchfab(a.ident, t) if a.source == "sketchfab" else depuis_polyhaven(a.ident, t)
        convertir(chemin, a.nom, a.taille, a.triangles, a.dossier, a.px, meta)


if __name__ == "__main__":
    main()
