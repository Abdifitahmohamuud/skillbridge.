"""Convert docs/*.md into styled HTML and print them to PDF with headless Chrome.

Usage (from the project root, with `markdown` installed in the active venv):
    python docs/build_docs_pdf.py
Set CHROME_PATH if Chrome is installed somewhere else.
"""
import os
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
CHROME = os.environ.get("CHROME_PATH", r"C:\Program Files\Google\Chrome\Application\chrome.exe")

CSS = r"""
@font-face {
  font-family: "Bricolage Grotesque";
  src: url("../static/fonts/bricolage-grotesque-latin.woff2") format("woff2");
  font-weight: 400 800;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: "DM Sans";
  src: url("../static/fonts/dm-sans-latin.woff2") format("woff2");
  font-weight: 400 700;
  font-style: normal;
  font-display: swap;
}
@page { size: A4; margin: 14mm 14mm 15mm; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body {
  font-family: "DM Sans", "Segoe UI", sans-serif;
  font-size: 9.7pt;
  line-height: 1.5;
  color: #1d2435;
  margin: 0;
}
h1 {
  font-family: "Bricolage Grotesque", "Trebuchet MS", sans-serif;
  font-size: 25pt;
  font-weight: 760;
  letter-spacing: -0.025em;
  line-height: 1.05;
  color: #111827;
  margin: 0 0 2mm;
}
h1 + p {
  font-family: "Bricolage Grotesque", "Trebuchet MS", sans-serif;
  font-size: 12.5pt;
  font-weight: 500;
  color: #2447F5;
  margin: 0 0 4mm;
  padding-bottom: 4mm;
  border-bottom: 2.5px solid #111827;
}
h2 {
  font-family: "Bricolage Grotesque", "Trebuchet MS", sans-serif;
  font-size: 14.5pt;
  font-weight: 700;
  color: #2447F5;
  margin: 7mm 0 2.6mm;
  padding-bottom: 1.4mm;
  border-bottom: 1.6px solid #111827;
  break-after: avoid;
}
h3 {
  font-family: "Bricolage Grotesque", "Trebuchet MS", sans-serif;
  font-size: 11.4pt;
  font-weight: 650;
  color: #111827;
  margin: 5mm 0 1.6mm;
  break-after: avoid;
}
p { margin: 0 0 2.6mm; orphans: 3; widows: 3; }
a { color: #2447F5; text-decoration: none; }
strong { color: #111827; }
table {
  width: 100%;
  border-collapse: collapse;
  margin: 2mm 0 4.2mm;
  font-size: 8.7pt;
  line-height: 1.4;
}
thead { display: table-header-group; }
table thead:has(th:empty) { display: none; }
th {
  background: #111827;
  color: #fff;
  text-align: left;
  padding: 2mm 2.2mm;
  font-weight: 600;
  border: 1px solid #111827;
}
td {
  border: 1px solid #d7deef;
  padding: 1.8mm 2.2mm;
  vertical-align: top;
}
tbody tr:nth-child(even) td { background: #f4f7ff; }
tr { break-inside: avoid; }
blockquote {
  margin: 3mm 0 4.5mm;
  padding: 3.2mm 4.2mm;
  background: #EEF3FF;
  border-left: 3.5px solid #2447F5;
  border-radius: 0 6px 6px 0;
  font-size: 9.3pt;
}
blockquote p { margin: 0; }
blockquote strong { color: #2447F5; }
code {
  font-family: Consolas, "Cascadia Mono", monospace;
  font-size: 8.6pt;
  background: #e9efff;
  color: #172554;
  padding: 0.2mm 1.1mm;
  border-radius: 2.5px;
}
pre {
  background: #111827;
  color: #EEF3FF;
  padding: 3.2mm 4mm;
  border-radius: 6px;
  font-size: 8.2pt;
  line-height: 1.45;
  break-inside: avoid;
  white-space: pre-wrap;
  margin: 2mm 0 4mm;
}
pre code { background: none; color: inherit; padding: 0; font-size: 8.2pt; }
ul, ol { margin: 0 0 3mm; padding-left: 5.6mm; }
li { margin-bottom: 1.1mm; }
hr { border: 0; border-top: 1.5px solid #cbb8ff; margin: 5mm 0; }
.page-break { break-before: page; height: 0; }
.shot-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3.6mm 5mm;
  margin-top: 1mm;
  break-inside: avoid;
}
figure { margin: 0; break-inside: avoid; text-align: center; }
figure img {
  width: 100%;
  height: 50mm;
  object-fit: cover;
  object-position: top center;
  border: 1px solid #c7d1ec;
  border-radius: 5px;
  background: #fff;
  display: block;
}
figure.fit img { object-fit: contain; background: #eef3ff; }
.shots-mobile figure img { height: 86mm; }
.shots-mobile figure.fit img { object-fit: contain; background: #eef3ff; }
.shots-mobile figure.fit.wide img { height: 60mm; }
.shots-mobile { align-items: start; }
figure figcaption {
  font-size: 7.9pt;
  line-height: 1.35;
  color: #455066;
  margin-top: 1.4mm;
  text-align: left;
}
figure figcaption b { color: #2447F5; }
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""


def build(md_name: str, html_name: str, pdf_name: str, title: str) -> None:
    text = (DOCS / md_name).read_text(encoding="utf-8")
    body = markdown.markdown(
        text,
        extensions=["extra", "toc", "sane_lists"],
        output_format="html5",
    )
    html = TEMPLATE.format(title=title, css=CSS, body=body)
    html_path = DOCS / html_name
    html_path.write_text(html, encoding="utf-8")
    pdf_path = DOCS / pdf_name
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--allow-file-access-from-files",
        "--virtual-time-budget=8000",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    print(pdf_name, "->", result.returncode, pdf_path.stat().st_size if pdf_path.exists() else "MISSING")
    if result.returncode != 0:
        print(result.stderr[-2000:], file=sys.stderr)


if __name__ == "__main__":
    build("PROPOSAL.md", "proposal.html", "SkillBridge-Proposal.pdf", "SkillBridge — Project Proposal")
    build("REPORT.md", "report.html", "SkillBridge-Report.pdf", "SkillBridge — Project Report")
