"""Télécharge les fichiers 'direct' du manifeste dans raw/<clé>/ (curl, reprise -C -, 6 en parallèle)."""
import csv, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [r for r in csv.DictReader(open(f"{root}/inventory/manifest_v2.tsv"), delimiter="\t") if r["mode"] == "direct"]
def get(r):
    d = f"{root}/raw/{r['key'].replace(':', '_')}"; os.makedirs(d, exist_ok=True); f = f"{d}/{r['file']}"
    if os.path.exists(f) and os.path.getsize(f) >= int(r["size"]): return "SKIP"
    ok = subprocess.run(["curl", "-sS", "-f", "-L", "--retry", "4", "-C", "-", "-o", f, r["url"]]).returncode == 0
    print(("OK " if ok else "FAIL ") + r["url"], flush=True); return ok
res = list(ThreadPoolExecutor(6).map(get, rows))
print("DONE", sum(x is True for x in res), "ok,", sum(x is False for x in res), "échecs,", res.count("SKIP"), "déjà là")
