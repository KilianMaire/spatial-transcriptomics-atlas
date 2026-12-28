"""Do the group differences in public data hold in subsets selected differently? Writes sensitivity.json.

Usage (from the project root): /usr/bin/python3 -I exports/preprint/sensitivity.py
'no_data_signal': journal articles for which the automatic data-availability detection had found no open repository,
i.e. papers whose inclusion did not depend on it. 'high_confidence': articles the reader rated high.
"""
import json, sqlite3
db = sqlite3.connect("file:data/spatial.db?mode=ro", uri=True)
S = json.load(open("site/data/atlas.json"))["studies"]
signal = {k for k, v in db.execute("select key, has_open_data from paper_data") if v}
art = [s for s in S if s["s"] not in ("not_used", "public_reuse") and not s["pre"]]
def share(g): return [round(100 * sum(s["s"] in ("raw", "processed") for s in g) / len(g), 1), len(g)] if g else [None, 0]
def table(g):
    out = {"all": share(g)}
    for name, f in {"human": lambda s: s["sp"] == ["human"], "mouse": lambda s: s["sp"] == ["mouse"],
                    **{f"y{y}": (lambda s, y=y: s["y"] == y) for y in range(2021, 2027)},
                    **{p: (lambda s, p=p: s["mp"] == p) for p in ("Visium", "Xenium", "GeoMx", "Stereo-seq", "MERFISH")}}.items():
        out[name] = share([s for s in g if f(s)])
    return out
res = {"all_articles": table(art), "no_data_signal": table([s for s in art if s["k"] not in signal]),
       "with_data_signal": table([s for s in art if s["k"] in signal]),
       "high_confidence": table([s for s in art if s["cf"] == "high"])}
json.dump(res, open("exports/preprint/sensitivity.json", "w"), indent=1)
for k, v in res.items(): print(k, v)
