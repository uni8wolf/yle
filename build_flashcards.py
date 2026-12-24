#!/usr/bin/env python3
"""Build printable A4 flashcards (6 per page, 2x3) from the YLE dictionary.

Front: word (large) + IPA + POS & Chinese + fun example sentence.
Back:  big emoji picture, mirrored horizontally so duplex printing
       (flip on long edge) lines up with the front.

Word data:   YLE-Flyers-儿童英语词典.md  (### word /IPA/ pos. 中文)
Extras:      flashcards-extras.json  {word: {emoji, sentence}}
             — missing sentence falls back to the COBUILD line,
               missing emoji falls back to no picture.

Usage:
  python3 build_flashcards.py --sample                  # 6 demo words -> 2 pages
  python3 build_flashcards.py --words rocket,penguin    # chosen words
  python3 build_flashcards.py --level movers            # all movers cards
  python3 build_flashcards.py --all-levels              # starters+movers+flyers
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
DICT_MD = ROOT / "YLE-Flyers-儿童英语词典.md"
EXTRAS = ROOT / "flashcards-extras.json"
IMG_DIR = ROOT / "flashcard-images"
OUT_DIR = ROOT / "pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

TWEMOJI_URL = "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/svg/{code}.svg"

LEVEL_COLORS = {
    "starters": ("#2e7d32", "#e8f5e9"),
    "movers": ("#1565c0", "#e3f2fd"),
    "flyers": ("#6a1b9a", "#f3e5f5"),
}

SAMPLE = ["elephant", "penguin", "rainbow", "clown", "rocket", "octopus"]

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "PingFang SC", "Helvetica Neue", sans-serif; color: #222;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; }

.page { width: 210mm; height: 297mm; page-break-after: always;
        display: grid; grid-template-columns: 105mm 105mm; grid-template-rows: 99mm 99mm 99mm; }
.page:last-child { page-break-after: auto; }

.card { position: relative; padding: 5mm 6mm; display: flex; flex-direction: column;
        justify-content: center; overflow: hidden; }
.card .cut { position: absolute; border: 0; }
/* dashed cut guides: right edge of col 1, bottom edges of rows 1-2 */
.card:nth-child(2n+1) { border-right: 0.4pt dashed #bbb; }
.card:nth-child(-n+4) { border-bottom: 0.4pt dashed #bbb; }

.badge { position: absolute; top: 3mm; right: 4mm; font-size: 7pt; font-weight: 600;
         padding: 0.5mm 2mm; border-radius: 1.5mm; letter-spacing: 0.3pt; }

/* ---------- front ---------- */
.word { font-family: Georgia, "Times New Roman", serif; font-weight: 700;
        font-size: 34pt; line-height: 1.15; color: #1a1a1a; }
.ipa { font-family: "Times New Roman", serif; font-size: 15pt; color: #777; margin-top: 1.5mm; }
.pos-cn { font-size: 15pt; font-weight: 600; color: #c2410c; margin-top: 3mm; }
.sentence { font-family: Georgia, serif; font-style: italic; font-size: 13pt;
            line-height: 1.5; color: #333; margin-top: 4mm; padding-top: 3mm;
            border-top: 0.5pt solid #ddd; }
.sentence-cn { font-size: 10.5pt; color: #888; margin-top: 1.2mm; }

/* ---------- back ---------- */
.back { align-items: center; text-align: center; }
.emoji { width: 55mm; height: 55mm; }
.word-hint { font-family: Georgia, serif; font-size: 9pt; color: #bbb; margin-top: 4mm;
             letter-spacing: 1pt; }
.credit { position: absolute; bottom: 1.5mm; left: 2mm; right: 2mm;
          font-family: "Helvetica Neue", sans-serif; font-size: 5.5pt;
          line-height: 1.2; color: #999; text-align: center; }
.credit a { color: inherit; text-decoration: none; }
"""

HTML_DOC = """<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>"""


def parse_dict() -> dict:
    """word -> {ipa, pos, cn, defn, level}"""
    text = DICT_MD.read_text(encoding="utf-8")
    entries = {}
    pat = re.compile(
        r"^### (.+?) /(.+?)/ (\S+) (.+?)\n\n\*(.+?)\*\n\n> (\w+)", re.M)
    for m in pat.finditer(text):
        word, ipa, pos, cn, defn, level = m.groups()
        entries[word.strip()] = {
            "ipa": ipa, "pos": pos, "cn": cn.strip(),
            "defn": defn.strip(), "level": level.lower(),
        }
    return entries


def emoji_svg(emoji: str) -> str:
    """Inline Twemoji SVG (vector, sharp at any print size). Downloads and caches."""
    if not emoji:
        return ""
    # Twemoji keeps FE0F inside ZWJ sequences but drops it for standalone
    # emoji, so try the full sequence first, then the FE0F-stripped one.
    names = [
        "-".join(f"{ord(c):x}" for c in emoji if c != "‍" or True),
        "-".join(f"{ord(c):x}" for c in emoji if c != "‍" and ord(c) != 0xFE0F),
    ]
    IMG_DIR.mkdir(exist_ok=True)
    for name in dict.fromkeys(names):
        path = IMG_DIR / f"{name}.svg"
        if path.exists():
            svg = path.read_text(encoding="utf-8")
            return svg.replace("<svg ", '<svg width="100%" height="100%" ', 1)
        try:
            import urllib.request
            urllib.request.urlretrieve(TWEMOJI_URL.format(code=name), path)
        except Exception:
            continue
        svg = path.read_text(encoding="utf-8")
        return svg.replace("<svg ", '<svg width="100%" height="100%" ', 1)
    raise FileNotFoundError(f"no twemoji for {emoji!r} (tried {names})")


def badge(level: str) -> str:
    fg, bg = LEVEL_COLORS.get(level, ("#555", "#eee"))
    return f'<div class="badge" style="color:{fg};background:{bg}">{level}</div>'


def card_front(w: dict, extra: dict) -> str:
    sentence = extra.get("sentence", w["defn"])
    cn = extra.get("cn", "")
    cn_html = f'<div class="sentence-cn">{cn}</div>' if cn else ""
    # shrink very long words so they stay on one line
    n = len(w["word"])
    size = "34pt" if n <= 9 else ("30pt" if n <= 12 else "24pt")
    return f"""
<div class="card">
  {badge(w['level'])}
  <div class="word" style="font-size:{size}">{w['word']}</div>
  <div class="ipa">/{w['ipa']}/</div>
  <div class="pos-cn">{w['pos_label']} {w['cn']}</div>
  <div class="sentence">“{sentence}”{cn_html}</div>
</div>"""


def card_back(w: dict, extra: dict) -> str:
    svg = emoji_svg(extra.get("emoji", ""))
    pic = f'<div class="emoji">{svg}</div>' if svg else ""
    return f"""
<div class="card back">
  {badge(w['level'])}
  {pic}
  <div class="word-hint">{w['word']}</div>
  <div class="credit">Images: <a href="https://github.com/twitter/twemoji">Twemoji</a> v14.0.2 © 2020 Twitter, Inc. &amp; contributors · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · SVG inlined &amp; resized</div>
</div>"""


def pages(words: list[dict], extras: dict) -> str:
    """Front page + mirrored back page per sheet of 6."""
    body = []
    for i in range(0, len(words), 6):
        six = words[i:i + 6]
        six = six + [None] * (6 - len(six))          # pad to full sheet
        front = "".join(card_front(w, extras.get(w["word"], {})) if w else '<div class="card"></div>'
                         for w in six)
        # duplex, flip on long edge: rows stay, columns swap left-right
        back = "".join(card_back(w, extras.get(w["word"], {})) if w else '<div class="card"></div>'
                       for r in range(3) for w in reversed(six[r * 2:r * 2 + 2]))
        body.append(f'<div class="page">{front}</div><div class="page">{back}</div>')
    return "".join(body)


def render(words: list[dict], extras: dict, out: Path):
    OUT_DIR.mkdir(exist_ok=True)
    html = HTML_DOC.format(css=CSS, body=pages(words, extras))
    tmp = OUT_DIR / ".tmp-cards.html"
    tmp.write_text(html, encoding="utf-8")
    subprocess.run(
        [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
         "--print-to-pdf=" + str(out.resolve()), tmp.resolve().as_uri()],
        check=True, capture_output=True)
    tmp.unlink()
    print(f"wrote {out}  ({len(words)} cards, {2 * ((len(words) + 5) // 6)} pages)")


def load_words(entries: dict, keys: list[str]) -> list[dict]:
    out = []
    for k in keys:
        if k not in entries:
            raise SystemExit(f"word not in dictionary: {k}")
        e = dict(entries[k])
        e["word"] = k
        e["pos_label"] = {"n.": "n.", "v.": "v.", "adj.": "adj.", "adv.": "adv.",
                          "det.": "det.", "prep.": "prep.", "pron.": "pron.",
                          "conj.": "conj.", "excl.": "excl.", "num.": "num.",
                          "phrase": "phr.", "int.": "excl."}.get(e["pos"], e["pos"])
        out.append(e)
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--sample", action="store_true")
    g.add_argument("--words", help="comma-separated dictionary words")
    g.add_argument("--level", choices=["starters", "movers", "flyers"])
    g.add_argument("--all-levels", action="store_true")
    args = ap.parse_args()

    entries = parse_dict()
    extras = json.loads(EXTRAS.read_text(encoding="utf-8")) if EXTRAS.exists() else {}

    if args.sample:
        render(load_words(entries, SAMPLE), extras, OUT_DIR / "flashcards-sample.pdf")
        return
    if args.words:
        keys = [w.strip() for w in args.words.split(",")]
        render(load_words(entries, keys), extras, OUT_DIR / "flashcards-custom.pdf")
        return

    # batch mode: only words with curated extras, grouped by level
    by_level = {}
    for w, e in sorted(extras.items()):
        if w in entries and e.get("emoji"):
            by_level.setdefault(entries[w]["level"], []).append(w)
    levels = [args.level] if args.level else ["starters", "movers", "flyers"]
    for lv in levels:
        words = by_level.get(lv, [])
        if not words:
            print(f"skip {lv}: no curated words")
            continue
        render(load_words(entries, words), extras, OUT_DIR / f"flashcards-{lv}.pdf")


if __name__ == "__main__":
    main()
