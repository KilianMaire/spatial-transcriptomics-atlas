"""Métadonnées par échantillon : espèce (GSM), maladie -> MONDO (ou PATO normal), inclusion dans l'atlas humain.
Règles appliquées au texte de l'échantillon (titre GSM + caractéristiques + nom), puis repli sur la maladie de l'étude.
Identifiants vérifiés sur OLS (EBI) le 2026-11-14. Usage : sample_meta.py <pilot_dir>"""
import json, re, sqlite3, sys
import pandas as pd

ROOT = sys.argv[1]
DIS = [  # (motif, libellé, identifiant) : premier motif trouvé gagne, du plus spécifique au plus général
    (r"mesothelioma", "pleural mesothelioma", "MONDO:0003308"),
    (r"\bLUSC\b|squamous|\bSCC\b", "squamous cell lung carcinoma", "MONDO:0005097"),
    (r"\bLUAD\b|adenocarcinoma|\bIAC\b|\bMIA\b|\bAIS\b", "lung adenocarcinoma", "MONDO:0005061"),
    (r"NSCLC|non-small cell", "non-small cell lung carcinoma", "MONDO:0005233"),
    (r"lung tumou?r|lung cancer|primary lung cancer", "lung cancer", "MONDO:0008903"),
    (r"\bLAM\b|lymphangioleiomyomatosis", "lymphangioleiomyomatosis", "MONDO:0011705"),
    (r"\bIPF\b|idiopathic pulmonary fibrosis", "idiopathic pulmonary fibrosis", "MONDO:0800504"),
    (r"\bCOPD\b|chronic obstructive", "chronic obstructive pulmonary disease", "MONDO:0005002"),
    (r"COVID|SARS-CoV-2", "COVID-19", "MONDO:0100096"),
    (r"asthma", "asthma", "MONDO:0004979"),
    (r"trisomy 21|down syndrome", "Down syndrome", "MONDO:0008608"),
]
NORMAL = re.compile(r"(?<![a-z])(normal|control|healthy|no lung disease)(?![a-z])", re.I)

s = pd.read_csv(f"{ROOT}/harmonized/samples.tsv", sep="\t")
s = s[(s.status == "ok") & (s.spatial != "none")].copy()
inv = json.load(open(f"{ROOT}/inventory/inventory.json"))
g = {x["gsm"]: x for e in inv for r in e["repos"] for x in r["samples"]}
st = pd.read_sql("select key, disease_detail from atlas_papers", sqlite3.connect(f"{ROOT}/../data/spatial.db")).set_index("key").disease_detail

def meta(r):
    gsm = re.search(r"GSM\d+", r["sample"]); x = g.get(gsm.group(0), {}) if gsm else {}
    text = " ".join([x.get("title", ""), x.get("source_name_ch1", ""), *x.get("chars", []), r["sample"]])
    org = x.get("organism_ch1") or "Homo sapiens"  # sans GSM (Zenodo) : l'étude est humaine
    hits = [(l, i) for p, l, i in DIS if re.search(p, text, re.I)]
    normal = bool(NORMAL.search(text))
    if hits and normal: dis, mondo, src = f"{hits[0][0]}; normal", f"{hits[0][1]}; PATO:0000461", "sample_mixed"
    elif hits: (dis, mondo), src = hits[0], "sample"
    elif normal: dis, mondo, src = "normal", "PATO:0000461", "sample"
    else:
        sd = str(st.get(r["key"]) or "")
        h2 = [(l, i) for p, l, i in DIS if re.search(p, sd, re.I)]
        dis, mondo, src = (h2[0][0], h2[0][1], "study") if h2 else ("unknown", "", "none")
    organoid = bool(re.search(r"organoid", text, re.I))
    fetal = bool(re.search(r"fetal|foetal|gestation|\bGW\s?\d|pseudoglandular|canalicular|saccular|\d+\s?week", text, re.I))
    return pd.Series(dict(gsm=gsm.group(0) if gsm else "", organism=org, disease=dis, disease_ontology_term_id=mondo,
                          disease_source=src, organoid=organoid, fetal=fetal, sample_text=text[:300],
                          include=(org == "Homo sapiens") and not organoid))
out = pd.concat([s[["sample", "key", "platform", "n_obs"]], s.apply(meta, axis=1)], axis=1)
out.to_csv(f"{ROOT}/annotated/samples_meta.tsv", sep="\t", index=False)
print(out.groupby(["include", "organism", "organoid"]).agg(ech=("sample", "size"), obs=("n_obs", "sum")))
h = out[out.include]
print(h.groupby(["disease", "platform"]).agg(ech=("sample", "size"), obs=("n_obs", "sum")).to_string())
print(h.disease_source.value_counts().to_string())
