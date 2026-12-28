"""Render manuscript.md to manuscript.pdf (small Markdown subset to HTML, printed by headless Chrome).

Usage (from the project root): /usr/bin/python3 -I exports/preprint/build_pdf.py
"""
import html, re, subprocess, tempfile
from pathlib import Path
D = Path("exports/preprint").resolve()

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2">', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return re.sub(r"(https?://[^\s<]+?)(?=[.,;:)]?(\s|$))", r'<a href="\1">\1</a>', t)

out = []
for block in re.split(r"\n\s*\n", (D / "manuscript.md").read_text().strip()):
    lines = block.split("\n")
    if m := re.match(r"(#{1,3}) (.*)", lines[0]):
        out.append(f"<h{len(m[1])}>{inline(m[2])}</h{len(m[1])}>")
        lines = lines[1:]
        if not lines: continue
    if lines[0].startswith("|"):
        rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines if not re.match(r"\|[-| ]+\|$", l)]
        out.append("<table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inline(c)}</{'th' if i == 0 else 'td'}>"
                   for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table>")
    elif re.match(r"\d+\. ", lines[0]):
        start = int(lines[0].split(".")[0])
        items = "".join("<li>" + inline(re.sub(r"^\d+\. ", "", l)) + "</li>" for l in lines)
        out.append(f'<ol start="{start}">{items}</ol>')
    elif lines[0].startswith("!["):
        out.append(f"<figure>{inline(lines[0])}</figure>")
    else:
        out.append(f"<p>{inline(' '.join(lines))}</p>")

# a figure and its legend stay on the same page
body = re.sub(r"(<figure>.*?</figure>)\n(<p><b>Figure.*?</p>)", r'<div class="fig">\1\2</div>', "\n".join(out))
CSS = """@page{size:A4;margin:20mm 18mm;@bottom-center{content:counter(page);font-size:8pt}}
body{font:10.5pt/1.42 "Times New Roman",serif;color:#111}
h1{font-size:15pt;line-height:1.25}h2{font-size:12pt;margin:14pt 0 5pt}h3{font-size:10.5pt;margin:9pt 0 3pt}
h2,h3{break-after:avoid}p{margin:0 0 6pt}a{color:#0b4a99;text-decoration:none;overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;font-size:9pt;margin:4pt 0 8pt;break-inside:avoid}
th,td{border-bottom:0.5pt solid #999;padding:2.5pt 5pt;text-align:left;vertical-align:top}
.fig{break-inside:avoid;margin-bottom:12pt}figure{margin:0 0 4pt}img{width:100%}.fig p{font-size:9pt}"""
page = D / "_manuscript.html"
page.write_text(f"<!DOCTYPE html><html lang='en'><meta charset='utf-8'><style>{CSS}</style>\n{body}</html>")
with tempfile.TemporaryDirectory() as profile:
    subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
        f"--user-data-dir={profile}", "--no-pdf-header-footer", f"--print-to-pdf={D / 'manuscript.pdf'}",
        page.as_uri()], check=True, capture_output=True, timeout=120)
page.unlink()
