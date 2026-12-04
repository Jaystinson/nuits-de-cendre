#!/usr/bin/env python3
"""Cherche et télécharge des modèles 3D libres décrits dans modeles/demande.json.

Sources : Poly Haven (CC0, sans compte) et Sketchfab (si le secret
SKETCHFAB_TOKEN existe ; modèles téléchargeables sous CC0 ou CC BY seulement).
"""
import io, json, os, re, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path

UA = {"User-Agent": "modeles-jaystinson/1.0 (usage personnel)"}
TOKEN = os.environ.get("SKETCHFAB_TOKEN", "").strip()
MAX_BYTES = 40 * 1024 * 1024  # par modèle


def get(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("fichier trop gros")
    return data


def get_json(url, headers=None):
    return json.loads(get(url, headers))


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "modele"


def inside(base, rel):
    """Refuse tout chemin qui sortirait du dossier du modèle."""
    path = (base / rel).resolve()
    if base.resolve() not in path.parents:
        raise ValueError(f"chemin refusé : {rel}")
    return path


def save(base, rel, data):
    path = inside(base, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def polyhaven(words, limit, out):
    assets = get_json("https://api.polyhaven.com/assets?t=models")
    scored = []
    for aid, a in assets.items():
        text = " ".join([aid, a.get("name", ""), *a.get("tags", []), *a.get("categories", [])]).lower()
        score = sum(w in text for w in words)
        if score:
            scored.append((score, a.get("download_count", 0), aid, a))
    done = []
    for _, _, aid, a in sorted(scored, reverse=True, key=lambda x: x[:2]):
        if len(done) >= limit:
            break
        try:
            gltf = get_json(f"https://api.polyhaven.com/files/{aid}")["gltf"]["1k"]["gltf"]
            files = {f"{aid}.gltf": gltf, **gltf.get("include", {})}
            if sum(f.get("size", 0) for f in files.values()) > MAX_BYTES:
                continue
            base = out / f"polyhaven-{slug(aid)}"
            base.mkdir(parents=True, exist_ok=True)
            for rel, f in files.items():
                save(base, rel, get(f["url"]))
            done.append({"nom": a.get("name", aid), "dossier": base.name, "licence": "CC0",
                         "auteur": ", ".join(a.get("authors", {})),
                         "page": f"https://polyhaven.com/a/{aid}"})
        except Exception as e:
            print(f"Poly Haven {aid} ignoré : {e}")
    return done


def sketchfab(query, limit, out):
    done = []
    for lic in ("cc0", "by"):
        params = urllib.parse.urlencode({"type": "models", "q": query, "downloadable": "true",
                                         "license": lic, "count": 20})
        for m in get_json(f"https://api.sketchfab.com/v3/search?{params}")["results"]:
            if len(done) >= limit:
                return done
            try:
                links = get_json(f"https://api.sketchfab.com/v3/models/{m['uid']}/download",
                                 {"Authorization": f"Token {TOKEN}"})
                kind = "glb" if "glb" in links else "gltf"
                if links[kind].get("size", 0) > MAX_BYTES:
                    continue
                data = get(links[kind]["url"])
                base = out / f"sketchfab-{slug(m['name'])}-{m['uid'][:6]}"
                base.mkdir(parents=True, exist_ok=True)
                if kind == "glb":
                    save(base, "modele.glb", data)
                else:
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        if sum(i.file_size for i in z.infolist()) > 3 * MAX_BYTES:
                            continue
                        for i in z.infolist():
                            if not i.is_dir():
                                save(base, i.filename, z.read(i))
                done.append({"nom": m["name"], "dossier": base.name,
                             "licence": "CC0" if lic == "cc0" else "CC BY",
                             "auteur": m["user"]["displayName"], "page": m["viewerUrl"]})
            except Exception as e:
                print(f"Sketchfab {m.get('uid')} ignoré : {e}")
    return done


def main():
    req = json.loads(Path("modeles/demande.json").read_text(encoding="utf-8"))
    query = req["recherche"]
    limit = max(1, min(int(req.get("nombre", 5)), 10))
    out = Path("modeles/bibliotheque") / slug(req.get("dossier", query))
    out.mkdir(parents=True, exist_ok=True)
    words = query.lower().split()
    found, notes = [], []
    sources = [("Poly Haven", lambda: polyhaven(words, limit, out))]
    if TOKEN:
        sources.append(("Sketchfab", lambda: sketchfab(query, limit, out)))
    else:
        notes.append("Sketchfab non utilisé : secret SKETCHFAB_TOKEN absent.")
    for name, run in sources:
        try:
            result = run()
            found += result
            notes.append(f"{name} : {len(result)} modèle(s).")
        except Exception as e:
            notes.append(f"{name} en échec : {e}")
    (out / "resultat.json").write_text(
        json.dumps({"recherche": query, "notes": notes, "modeles": found}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("\n".join(notes))
    sys.exit(0)


if __name__ == "__main__":
    main()
