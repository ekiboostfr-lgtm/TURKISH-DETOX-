#!/usr/bin/env python3
# encoding: utf-8
"""Petit client Shopify Theme (via proxy Theme Kit Access).
Usage:
  python3 shopify.py list                 -> liste les fichiers du thème actif
  python3 shopify.py pull [prefix]        -> télécharge (tout, ou filtré par prefix)
  python3 shopify.py get <key>            -> affiche un fichier
  python3 shopify.py put <key> <path>     -> envoie un fichier local vers le thème
"""
import sys, os, json, base64, urllib.request, urllib.parse

SHOP  = "8d1199-f5.myshopify.com"
TOKEN = "shptka_6e6d9ac085cebd995f97e5da239e660f"
BASE  = "https://theme-kit-access.shopifyapps.com/cli/admin/api/2024-10"
HERE  = os.path.dirname(os.path.abspath(__file__))
LOCAL = os.path.join(HERE, "src")
# Thème de travail = copie "Copie de Foodie Claude" (PAS le thème en ligne)
WORK_THEME = 199362150664

def api(path, method="GET", body=None):
    url = f"{BASE}/{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("X-Shopify-Access-Token", TOKEN)
    req.add_header("X-Shopify-Shop", SHOP)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())

def active_theme():
    themes = api("themes.json")["themes"]
    t = next((t for t in themes if t["role"] == "main"), None)
    return t

def list_assets(theme_id):
    return api(f"themes/{theme_id}/assets.json")["assets"]

def get_asset(theme_id, key):
    q = urllib.parse.urlencode({"asset[key]": key})
    return api(f"themes/{theme_id}/assets.json?{q}")["asset"]

def put_asset(theme_id, key, path):
    with open(path, "rb") as f:
        raw = f.read()
    # texte si décodable utf-8, sinon base64
    try:
        value = raw.decode("utf-8")
        asset = {"key": key, "value": value}
    except UnicodeDecodeError:
        asset = {"key": key, "attachment": base64.b64encode(raw).decode()}
    return api(f"themes/{theme_id}/assets.json", method="PUT", body={"asset": asset})

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    tid = WORK_THEME
    t = {"id": tid, "name": "Copie de Foodie Claude (travail)"}
    if cmd == "list":
        assets = list_assets(tid)
        print(f"Thème actif: {t['name']} ({tid}) — {len(assets)} fichiers")
        for a in sorted(assets, key=lambda x: x["key"]):
            print(" ", a["key"])
    elif cmd == "pull":
        prefix = sys.argv[2] if len(sys.argv) > 2 else ""
        assets = list_assets(tid)
        keys = [a["key"] for a in assets if a["key"].startswith(prefix)]
        print(f"Téléchargement de {len(keys)} fichiers (prefix='{prefix}')...")
        for i, key in enumerate(keys, 1):
            a = get_asset(tid, key)
            dest = os.path.join(LOCAL, key)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if a.get("value") is not None:
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(a["value"])
            elif a.get("attachment"):
                with open(dest, "wb") as f:
                    f.write(base64.b64decode(a["attachment"]))
            print(f"  [{i}/{len(keys)}] {key}")
        print("OK ->", LOCAL)
    elif cmd == "get":
        key = sys.argv[2]
        a = get_asset(tid, key)
        print(a.get("value", "(binaire)"))
    elif cmd == "put":
        key, path = sys.argv[2], sys.argv[3]
        put_asset(tid, key, path)
        print("Envoyé:", key)
    else:
        print(__doc__)

if __name__ == "__main__":
    main()
