"""Signale toutes les adresses du sitemap à IndexNow (Bing, Yandex, Seznam, Naver). Après `npx wrangler deploy`.
Usage : /usr/bin/python3 -I scripts/indexnow.py"""
import json, re, urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent.parent
key = (root / "scripts/indexnow.key").read_text().strip()
urls = re.findall(r"<loc>(.*?)</loc>", (root / "site/sitemap.xml").read_text())
for i in range(0, len(urls), 10000):
    body = {"host": "spatial.kilianmaire.com", "key": key, "keyLocation": f"https://spatial.kilianmaire.com/{key}.txt", "urlList": urls[i:i + 10000]}
    req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(body).encode(), {"Content-Type": "application/json; charset=utf-8", "User-Agent": "spatial-atlas-indexnow"})
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.status, len(body["urlList"]), "adresses")
