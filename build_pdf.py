#!/usr/bin/env python3
"""Build printable A4 PDFs from YLE story markdown files.

Page 1: English text (bold = word-list words) + compact word grid with checkboxes.
Page 2: Chinese translation + fun-fact + handwritten record line.

Rendering: HTML -> PDF via headless Chrome (no native lib dependencies).

Usage:
  .venv/bin/python build_pdf.py --story 01          # single story -> pdf/01-*.pdf
  .venv/bin/python build_pdf.py --all               # every story, one PDF each
  .venv/bin/python build_pdf.py --combined          # one big volume PDF
"""
import argparse
import html
import re
import subprocess
import sys
from pathlib import Path

STORIES_DIR = Path(__file__).parent / "YLE-Stories"
OUT_DIR = Path(__file__).parent / "pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

LEVEL_COLORS = {
    "starters": ("#2e7d32", "#e8f5e9"),
    "movers": ("#1565c0", "#e3f2fd"),
    "flyers": ("#6a1b9a", "#f3e5f5"),
}

CSS = """
@page { size: A4; margin: 12mm 14mm; }

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: "PingFang SC", "Helvetica Neue", sans-serif;
  color: #222; font-size: 10.5pt; line-height: 1.65;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}

.page { page-break-after: always; }
.page:last-child { page-break-after: auto; }

/* ---------- Page 1 ---------- */
.head-num {
  display: inline-block; background: #ff6b35; color: #fff;
  font-size: 9pt; font-weight: 600; border-radius: 3mm;
  padding: 0.5mm 3mm; margin-right: 3mm; vertical-align: 2pt;
}
h1.title-en {
  font-family: Georgia, "Times New Roman", serif;
  font-size: 16pt; line-height: 1.25; display: inline;
}
.title-cn { font-size: 10pt; color: #666; margin-top: 1.5mm; }
.head-rule { border: none; border-top: 1.2pt solid #ff6b35; margin: 2.5mm 0 3mm; }

.usage { font-size: 8.5pt; color: #888; margin-bottom: 3.5mm; }
.usage b { color: #ff6b35; }

.en-text { font-family: Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.68; }
.en-text p { margin-bottom: 2.8mm; text-align: justify; }
.en-text b { color: #c2410c; }

.words-title {
  font-size: 10pt; font-weight: 600; margin: 3.5mm 0 2mm;
  border-left: 3pt solid #ff6b35; padding-left: 2.5mm;
}
.word-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.8mm 7mm; }
.word-item {
  display: flex; align-items: baseline; font-size: 8.5pt; line-height: 1.45;
  border-bottom: 0.4pt dotted #ddd; padding: 0.7mm 0;
}
.box {
  flex: none; width: 3mm; height: 3mm; border: 0.6pt solid #aaa;
  border-radius: 0.7mm; margin-right: 2mm; align-self: center;
}
.w-word { font-weight: 600; font-family: Georgia, serif; margin-right: 1.5mm; }
.w-ipa { color: #888; font-family: "Times New Roman", serif; margin-right: 1.5mm; }
.w-mean { color: #444; margin-right: 1.5mm; }
.w-level { font-size: 6.5pt; font-weight: 600; padding: 0 1.2mm; border-radius: 1mm; margin-left: auto; }

/* ---------- Page 2 ---------- */
.p2-head { font-size: 9pt; color: #999; margin-bottom: 3mm; }
h2.sec {
  font-size: 12pt; margin: 0 0 2.5mm;
  border-left: 3pt solid #1565c0; padding-left: 2.5mm;
}
.cn-text { line-height: 1.8; }
.cn-text p { margin-bottom: 2.8mm; text-align: justify; }

.fact {
  background: #fff8e1; border-radius: 2mm; padding: 3mm 4mm;
  margin-top: 4mm; line-height: 1.75;
}
.fact-title { font-weight: 600; margin-bottom: 1mm; }

.record {
  margin-top: 6mm; border: 0.7pt solid #ccc; border-radius: 2mm;
  padding: 4mm 5mm; font-size: 9.5pt; color: #555;
}
.record .line { border-bottom: 0.6pt solid #bbb; display: inline-block; min-width: 26mm; }
.record .gap { display: inline-block; width: 7mm; }
"""


def parse_story(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")

    def section(start_re: str, end_re: str = r"\Z") -> str:
        m = re.search(start_re, text)
        if not m:
            raise ValueError(f"{path.name}: section {start_re!r} not found")
        rest = text[m.end():]
        m2 = re.search(end_re, rest)
        return rest[:m2.start()] if m2 else rest

    m = re.search(r"^# (\d+) · (.+)$", text, re.M)
    num, title_en = m.group(1), m.group(2).strip()
    m = re.search(r"^## (.+)$", text, re.M)
    title_cn = m.group(1).strip()

    en_raw = section(r"### 英文课文\n+", r"\n---\n")
    en_paras = [p.strip() for p in en_raw.split("\n\n") if p.strip()]

    cn_raw = section(r"### 中文翻译\n+", r"\n---\n")
    cn_paras = [p.strip() for p in cn_raw.split("\n\n") if p.strip()]

    words_raw = section(r"### 本篇覆盖的词表单词[^\n]*\n+", r"\n### ")
    words = []
    for line in words_raw.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= {"|", "-", " "}:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) >= 4 and cells[0] != "单词":
            words.append(cells[:4])

    fact_raw = section(r"### 今天学到的小知识[^\n]*\n+", r"\n### |\Z")
    fact = next((p.strip() for p in fact_raw.split("\n\n") if p.strip()), "")

    return {
        "num": num, "title_en": title_en, "title_cn": title_cn,
        "en_paras": en_paras, "cn_paras": cn_paras,
        "words": words, "fact": fact,
    }


def inline_md(s: str) -> str:
    s = html.escape(s)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)


def word_item_html(cells) -> str:
    word, ipa, mean, level = cells[0], cells[1], cells[2], cells[3].lower()
    fg, bg = LEVEL_COLORS.get(level, ("#555", "#eee"))
    return (
        f'<div class="word-item"><span class="box"></span>'
        f'<span class="w-word">{html.escape(word)}</span>'
        f'<span class="w-ipa">{html.escape(ipa)}</span>'
        f'<span class="w-mean">{html.escape(mean)}</span>'
        f'<span class="w-level" style="color:{fg};background:{bg}">{level}</span></div>'
    )


def story_html(s: dict) -> str:
    n_words = len(s["words"])
    en = "".join(f"<p>{inline_md(p)}</p>" for p in s["en_paras"])
    cn = "".join(f"<p>{inline_md(p)}</p>" for p in s["cn_paras"])
    grid = "".join(word_item_html(w) for w in s["words"])
    fact = inline_md(s["fact"])
    return f"""
<section class="page">
  <div><span class="head-num">{s['num']}</span><h1 class="title-en">{html.escape(s['title_en'])}</h1></div>
  <div class="title-cn">{html.escape(s['title_cn'])}</div>
  <hr class="head-rule">
  <div class="usage"><b>①</b> 读英文，遇到加粗词查下方词表并勾选认识 &nbsp;<b>②</b> 翻页对照中文 &nbsp;<b>③</b> 合上书背诵</div>
  <div class="en-text">{en}</div>
  <div class="words-title">词表（{n_words} 词，按课文顺序）</div>
  <div class="word-grid">{grid}</div>
</section>
<section class="page">
  <div class="p2-head">YLE Stories · {s['num']} · {html.escape(s['title_cn'])}</div>
  <h2 class="sec">中文翻译</h2>
  <div class="cn-text">{cn}</div>
  <div class="fact"><div class="fact-title">今天学到的小知识</div>{fact}</div>
  <div class="record">背诵日期 <span class="line"></span><span class="gap"></span>词表掌握 <span class="line"></span> / {n_words}<span class="gap"></span>大人签名 <span class="line"></span></div>
</section>
"""


def render_html_to_pdf(html_path: Path, pdf_path: Path):
    subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
         "--print-to-pdf=" + str(pdf_path.resolve()), html_path.resolve().as_uri()],
        check=True, capture_output=True,
    )


def build(out_path: Path, stories: list[dict]):
    OUT_DIR.mkdir(exist_ok=True)
    body = "".join(story_html(s) for s in stories)
    doc = f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    tmp_html = OUT_DIR / ".tmp.html"
    tmp_html.write_text(doc, encoding="utf-8")
    render_html_to_pdf(tmp_html, out_path)
    tmp_html.unlink()
    print(f"wrote {out_path}  ({len(stories)} story/stories, {2 * len(stories)} pages)")


def dedupe(stories: list[dict], files: list[Path]):
    """Skip files whose (number, title) was already seen (e.g. the duplicated 01)."""
    seen, out_s, out_f = set(), [], []
    for s, p in zip(stories, files):
        key = (s["num"], s["title_en"])
        if key in seen:
            print(f"skip duplicate: {p.name}")
            continue
        seen.add(key)
        out_s.append(s)
        out_f.append(p)
    return out_s, out_f


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--story", help="story number, e.g. 01")
    g.add_argument("--all", action="store_true", help="one PDF per story")
    g.add_argument("--combined", action="store_true", help="single volume PDF")
    args = ap.parse_args()

    files = sorted(p for p in STORIES_DIR.glob("*.md")
                   if p.name[0].isdigit() and not p.name.startswith("00"))
    if not files:
        sys.exit("no story files found")

    if args.story:
        path = next((p for p in files if re.match(rf"^{args.story}-", p.name)), None)
        if not path:
            sys.exit(f"story {args.story} not found")
        s = parse_story(path)
        out = OUT_DIR / f"{s['num']}-{path.stem.split('-', 1)[1]}.pdf"
        build(out, [s])
    else:
        stories, files = dedupe([parse_story(p) for p in files], files)
        if args.combined:
            build(OUT_DIR / "YLE-Stories-Print.pdf", stories)
        else:
            for s, p in zip(stories, files):
                build(OUT_DIR / f"{s['num']}-{p.stem.split('-', 1)[1]}.pdf", [s])


if __name__ == "__main__":
    main()
