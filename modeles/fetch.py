#!/usr/bin/env python3
"""Cherche et télécharge des modèles 3D libres décrits dans modeles/demande.json.

Sources, par ordre de priorité :
1. Sketchfab (si le secret SKETCHFAB_TOKEN existe ; modèles téléchargeables sous CC0 ou CC BY) ;
2. Summer Engine, Asset Store (CC0 ou CC BY 4.0, gratuit) :
   - avec le secret SUMMER_TOKEN : recherche officielle de la bibliothèque (mots et sens), la même
     que le MCP et le CLI `summer-engine` (gratuite, limitée en nombre de recherches) ;
   - sans : collections publiques de l'Asset Store dont le thème correspond à la recherche ;
3. Poly Haven (CC0, sans compte), seulement pour compléter s'il manque des modèles.

demande.json : {"recherche": "...", "nombre": 5, "dossier": "...",
                "sources": ["sketchfab", "summer", "polyhaven"]}  (« sources » est facultatif)
"""
import io, json, os, re, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path

UA = {"User-Agent": "modeles-jaystinson/1.0 (usage personnel)"}
TOKEN = os.environ.get("SKETCHFAB_TOKEN", "").strip()
SUMMER_TOKEN = os.environ.get("SUMMER_TOKEN", "").strip()
SUMMER = "https://www.summerengine.com"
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


def _summer_auteur(page):
    """Auteur d'un asset Summer, lu dans les données structurées de sa page publique."""
    try:
        html = get(page).decode("utf-8", "replace")
        m = re.search(r'"creditText":"([^"]+)"', html)
        return m.group(1) if m else ""
    except Exception:
        return ""


def _summer_licence(valeur):
    v = (valeur or "").lower()
    if "by" in v or "attribution" in v:
        return "CC BY 4.0"
    if v in ("", "free", "cc0", "cc0-1.0", "public"):
        return "CC0"  # « Free » sur l'Asset Store = CC0 (docs Summer, Asset Licenses)
    return None  # privé ou inconnu : ignoré


def _summer_recherche_officielle(query):
    params = urllib.parse.urlencode({"query": query, "assetType": "3d_model", "limit": 20, "source": "library"})
    data = get_json(f"{SUMMER}/api/mcp/assets?{params}",
                    {"Authorization": f"Bearer {SUMMER_TOKEN}", "X-Summer-Client": "summer-cli"})
    items = data.get("assets") or data.get("items") or (data.get("result") or {}).get("items") or []
    out = []
    for a in items:
        out.append({"id": a.get("assetId") or a.get("id"), "slug": a.get("slug"), "titre": a.get("title", ""),
                    "type": a.get("type") or a.get("assetType"), "url": a.get("fileUrl"),
                    "licence": a.get("license") or a.get("licenseType"),
                    "auteur": a.get("creditText") or a.get("creator") or a.get("author") or ""})
    return out


# Les collections publiques de Summer sont par thèmes : on relie les mots courants à ces thèmes.
SUMMER_THEMES = {
    "bar": ["lights-lamps", "signs", "food-items", "crates-barrels", "doors"],
    "club": ["lights-lamps", "signs", "panels", "controls-gamepad"],
    "nightclub": ["lights-lamps", "signs", "panels"],
    "neon": ["signs", "lights-lamps", "panels"],
    "sign": ["signs", "flags-banners"],
    "lamp": ["lights-lamps"], "light": ["lights-lamps"],
    "room": ["doors", "windows", "lights-lamps", "stairs-ladders", "wood"],
    "bedroom": ["doors", "windows", "lights-lamps", "wood"],
    "furniture": ["doors", "windows", "lights-lamps", "wood", "crates-barrels"],
    "cyberpunk": ["buildings", "signs", "lights-lamps", "robots-mechs", "pipes", "panels"],
    "building": ["buildings", "windows", "doors", "towers"],
    "city": ["buildings", "vehicles-cars", "signs", "lights-lamps", "town-village"],
    "street": ["vehicles-cars", "lights-lamps", "signs", "fences", "buildings"],
    "car": ["vehicles-cars"], "vehicle": ["vehicles-cars"],
    "character": ["characters-npcs", "enemies"], "npc": ["characters-npcs"],
    "robot": ["robots-mechs"], "weapon": ["melee-weapons", "ammo-explosives"],
    "food": ["food-items"], "door": ["doors"], "window": ["windows"],
}


def _summer_collections(words):
    """Sans compte : collections publiques de l'Asset Store dont le thème correspond aux mots."""
    cat = get(f"{SUMMER}/llms-asset-store.txt").decode("utf-8", "replace")
    hubs = []
    for titre, url, desc in re.findall(r"- \[([^\]]+)\]\((https://www\.summerengine\.com/asset-store/c/[a-z0-9-]+)\):([^\n]*)", cat):
        texte = (titre + " " + desc).lower()
        score = sum(bool(re.search(r'\b' + re.escape(w) + r's?\b', texte)) for w in words)
        if score:
            hubs.append((score, url))
    theme = []
    for w in words:
        for sl in SUMMER_THEMES.get(w.rstrip("s") if w.rstrip("s") in SUMMER_THEMES else w, []):
            u = f"{SUMMER}/asset-store/c/{sl}"
            if u not in theme:
                theme.append(u)
    urls = theme[:6]
    for _, u in sorted(hubs, reverse=True):
        if u not in urls and len(urls) < 8:
            urls.append(u)
    urls.append(f"{SUMMER}/asset-store/3d-models")
    vus, out = set(), []
    motif = re.compile(r'"asset":\{"id":"([^"]+)","slug":"([^"]+)","title":"([^"]*)","assetType":"(\w+)",'
                       r'"fileUrl":"([^"]+)"[^}]*?"licenseType":"(\w+)"')
    for rang, url in enumerate(urls):
        try:
            html = get(url).decode("utf-8", "replace").replace('\\"', '"')
        except Exception as e:
            print(f"Summer : collection {url} ignorée : {e}")
            continue
        for aid, slug, titre, typ, furl, lic in motif.findall(html):
            if aid in vus:
                continue
            vus.add(aid)
            score = sum(bool(re.search(r'\b' + re.escape(w) + r's?\b', titre.lower())) for w in words)
            # Un asset d'une collection pertinente compte un peu même si son titre ne cite pas les mots.
            pertinence = score * 2 + (1 if rang < len(urls) - 1 else 0)
            if pertinence:
                out.append((pertinence, {"id": aid, "slug": slug, "titre": titre, "type": typ, "url": furl,
                                         "licence": lic, "auteur": ""}))
    return [a for _, a in sorted(out, key=lambda x: -x[0])]


def summer(query, words, limit, out):
    mode = "recherche officielle" if SUMMER_TOKEN else "collections publiques"
    candidats = _summer_recherche_officielle(query) if SUMMER_TOKEN else _summer_collections(words)
    print(f"Summer Engine ({mode}) : {len(candidats)} candidat(s)")
    done, refus = [], {}
    for a in candidats:
        if len(done) >= limit:
            break
        url = (a.get("url") or "").replace("\\u0026", "&").replace("\\/", "/")
        licence = _summer_licence(a.get("licence"))
        if a.get("type") not in (None, "3d_model") or not licence:
            refus[f"type/licence {a.get('type')}/{a.get('licence')}"] = refus.get(f"type/licence {a.get('type')}/{a.get('licence')}", 0) + 1
            continue
        try:
            data = get(url)
            if data[:4] != b"glTF":
                cle = f"pas un GLB ({data[:4]!r}) ex. {url[:90]}"
                refus[cle] = refus.get(cle, 0) + 1
                continue  # on ne garde que les GLB binaires
            page = f"{SUMMER}/asset-store/{a['slug']}" if a.get("slug") else f"{SUMMER}/asset-store"
            base = out / f"summer-{slug(a['titre'])}-{str(a['id'])[:6]}"
            base.mkdir(parents=True, exist_ok=True)
            save(base, "modele.glb", data)
            auteur = a.get("auteur") or (_summer_auteur(page) if a.get("slug") else "")
            done.append({"nom": a["titre"], "dossier": base.name, "licence": licence,
                         "auteur": auteur, "page": page, "source": "Summer Engine Asset Store"})
        except Exception as e:
            print(f"Summer {a.get('id')} ignoré : {e} ({url[:90]})")
    for cle, n in refus.items():
        print(f"Summer refusés : {n} × {cle}")
    return done


def main():
    req = json.loads(Path("modeles/demande.json").read_text(encoding="utf-8"))
    query = req["recherche"]
    limit = max(1, min(int(req.get("nombre", 5)), 10))
    voulues = [x.lower() for x in req.get("sources", ["sketchfab", "summer", "polyhaven"])]
    out = Path("modeles/bibliotheque") / slug(req.get("dossier", query))
    out.mkdir(parents=True, exist_ok=True)
    words = query.lower().split()
    found, notes = [], []
    # Sources prioritaires : Sketchfab et Summer Engine, chacune jusqu'à « nombre » modèles.
    prioritaires = []
    if "sketchfab" in voulues:
        if TOKEN:
            prioritaires.append(("Sketchfab", lambda: sketchfab(query, limit, out)))
        else:
            notes.append("Sketchfab non utilisé : secret SKETCHFAB_TOKEN absent.")
    if "summer" in voulues:
        prioritaires.append(("Summer Engine", lambda: summer(query, words, limit, out)))
        if not SUMMER_TOKEN:
            notes.append("Summer Engine sans SUMMER_TOKEN : collections publiques seulement (pas de recherche libre).")
    for name, run in prioritaires:
        try:
            result = run()
            found += result
            notes.append(f"{name} : {len(result)} modèle(s).")
        except Exception as e:
            notes.append(f"{name} en échec : {e}")
    # Poly Haven en complément seulement.
    manque = limit - len(found)
    if "polyhaven" in voulues and manque > 0:
        try:
            result = polyhaven(words, manque, out)
            found += result
            notes.append(f"Poly Haven (complément) : {len(result)} modèle(s).")
        except Exception as e:
            notes.append(f"Poly Haven en échec : {e}")
    (out / "resultat.json").write_text(
        json.dumps({"recherche": query, "notes": notes, "modeles": found}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("\n".join(notes))
    sys.exit(0)


if __name__ == "__main__":
    main()
