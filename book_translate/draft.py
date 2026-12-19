"""Черновик оригинала из текстового слоя PDF: `draft/p-NNN.txt`, абзацы через пустую строку.

Черновик — опора для переводчика, а не готовый `source`: каждое место сверяется со сканом. Чистка общая для
всех языков (управляющие символы направления, NFKC, пробелы); для письма справа налево дополнительно
снимаются растяжки-кашиды и выправляются вывернутые скобки ссылок; для персидского — арабские ي/ك
меняются на персидские ی/ک и ставятся полупробелы в частых формах.
"""

from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path

from book_translate import tools

BIDI_CONTROLS = re.compile("[\u202a-\u202e\u200e\u200f]")
KASHIDA = re.compile("\u0640")
REVERSED_CITATION = re.compile(r"\)\s*([^()]+?)\s*\(\s*([\d/\-]+)\s*:\s*(\d{4})\s*،?\s*\)?")
SPACE_BEFORE_PUNCT = re.compile(r"\s+([،؛:.])(?=\S)")
FA_PLURAL = re.compile(r"ه(هایشان|هایش|هایی|های|ها)\b")
FA_MI = re.compile(
    r"\b(ن?می)(?=(کرد|شد|ساخت|رسید|داد|بود|گرد|کوش|نمود|نوشت|کن|ش|گذار|پوش|توان|آور|آمد|آی|دان|بافت|باف|"
    r"گفت|گوی|یافت|رفت|خواست|خوا|گرفت|گیر|برد|بر|ده|دید|افزود|افزای|نشست|زد|ماند|نام|داشت|دار|فروخت|فروش|"
    r"خرید|خر|یابد|پرداخت|پرداز|ورزید|انجامید|خواند)\w*)"
)
PARAGRAPH_INDENT = 12
ZWNJ = "\u200c"


def clean(text: str, rtl: bool, persian: bool) -> str:
    """Одна строка текстового слоя без служебных символов, с правками письма."""
    text = unicodedata.normalize("NFKC", BIDI_CONTROLS.sub("", text))
    if rtl:
        text = KASHIDA.sub("", text)
    if persian:
        text = text.replace("ي", "ی").replace("ك", "ک")
        text = FA_PLURAL.sub(lambda m: "ه" + ZWNJ + m[1], text)
        text = FA_MI.sub(lambda m: m[1] + ZWNJ, text)
    if rtl:
        text = REVERSED_CITATION.sub(lambda m: f"({m[1].strip()}، {m[3]}: {m[2]})", text)
        text = SPACE_BEFORE_PUNCT.sub(r"\1 ", text)
    return text


def paragraphs(layout_text: str, rtl: bool, persian: bool) -> list[str]:
    """Абзацы страницы из вывода `pdftotext -layout`: короткая последняя строка закрывает абзац."""
    lines = layout_text.split("\n")
    pads = sorted(len(row) - len(row.lstrip()) for row in lines if row.strip())
    base = pads[len(pads) // 4] if pads else 0
    out, cur = [], []
    for line in lines:
        text = re.sub(r"\s+", " ", clean(line, rtl, persian)).strip()
        if not text:
            if cur:
                out.append(" ".join(cur))
                cur = []
            continue
        cur.append(text)
        if rtl and len(line) - len(line.lstrip()) > base + PARAGRAPH_INDENT:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def run(book, pdf: Path) -> list[Path]:
    rtl = book.source_dir == "rtl"
    persian = book.ocr_lang == "fas"
    pages = int(
        re.search(
            r"Pages:\s+(\d+)",
            subprocess.run(
                ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
            ).stdout,
        )[1]
    )
    out_dir = Path(book.workdir) / "draft"
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for n in range(1, pages + 1):
        raw = subprocess.run(
            ["pdftotext", "-layout", "-f", str(n), "-l", str(n), str(pdf), "-"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        path = tools.write_build_file(
            out_dir, f"p-{n:03d}.txt", "\n\n".join(paragraphs(raw, rtl, persian))
        )
        written.append(path)
    return written
