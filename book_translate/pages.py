"""PDF книги → картинки страниц `pages/p-NNN.jpg`; разворот режется на `p-NNNa` (левая) и `p-NNNb` (правая)."""

from __future__ import annotations

import html
import json
import os
import re
import tempfile
from pathlib import Path

from PIL import Image

from book_translate import tools

SPREAD_ASPECT = 1.1
DPI = 200
JPEG_QUALITY = 88


def is_spread(im: Image.Image) -> bool:
    return im.width > SPREAD_ASPECT * im.height


def split(im: Image.Image, spreads: str = "auto") -> list[tuple[str, Image.Image]]:
    """Одиночная страница — как есть, разворот — две половины с суффиксами a и b.

    `spreads`: `auto` — разворот, если картинка шире своей высоты в 1,1 раза; `always` — каждая картинка
    разворот; `never` — ни одна.
    """
    if spreads == "never" or (spreads == "auto" and not is_spread(im)):
        return [("", im)]
    half = im.width // 2
    return [("a", im.crop((0, 0, half, im.height))), ("b", im.crop((half, 0, im.width, im.height)))]


def has_text_layer(pdf: Path) -> bool:
    """Есть ли в PDF текстовый слой: если нет, текст читается глазами по картинкам, а не из PDF."""
    out = tools.run_tool(["pdftotext", "-l", "5", str(Path(pdf).resolve()), "-"], text=True)
    return len(out.stdout.split()) > 20


WORD_TAG = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>'
)


def page_words(pdf: Path, number: int, scale: float) -> list[dict]:
    """Слова текстового слоя одной страницы PDF с рамками в пикселях картинки страницы."""
    out = tools.run_tool(
        [
            "pdftotext",
            "-bbox-layout",
            "-f",
            str(number),
            "-l",
            str(number),
            str(Path(pdf).resolve()),
            "-",
        ],
        text=True,
    )
    return [
        {
            "t": html.unescape(m[4]),
            "x0": int(float(m[0]) * scale),
            "y0": int(float(m[1]) * scale),
            "x1": int(float(m[2]) * scale) + 1,
            "y1": int(float(m[3]) * scale) + 1,
        }
        for m in WORD_TAG.findall(out.stdout)
        if html.unescape(m[4]).strip()
    ]


def split_words(words: list[dict], parts: list[tuple[str, Image.Image]]) -> dict[str, list[dict]]:
    if len(parts) == 1:
        return {parts[0][0]: words}
    half = parts[0][1].width
    left = [w for w in words if (w["x0"] + w["x1"]) / 2 < half]
    right = [
        {**w, "x0": w["x0"] - half, "x1": w["x1"] - half}
        for w in words
        if (w["x0"] + w["x1"]) / 2 >= half
    ]
    return {"a": left, "b": right}


def run(
    pdf: Path, pages_dir: Path, dpi: int = DPI, spreads: str = "auto", text_dir: Path | None = None
) -> list[str]:
    """Растеризовать PDF и разложить страницы; существующие файлы не перезаписываются.

    Если задан `text_dir`, туда пишутся слова каждой страницы с текстовым слоем вместе с рамками
    (`<page>.json`): раскладка берёт места строк из них, а не угадывает по чернилам. Страница без
    слов в слое файла не получает и раскладывается по чернилам.
    """
    if text_dir is not None:
        text_dir.mkdir(parents=True, exist_ok=True)
    pages_dir.mkdir(parents=True, exist_ok=True)
    made = []
    with tempfile.TemporaryDirectory() as tmp:
        tools.run_tool(
            ["pdftoppm", "-r", str(dpi), "-png", str(Path(pdf).resolve()), os.path.join(tmp, "p")]
        )
        for path in sorted(Path(tmp).glob("p-*.png")):
            number = int(path.stem.split("-")[-1])
            parts = split(Image.open(path).convert("RGB"), spreads)
            if text_dir is not None:
                words = split_words(page_words(pdf, number, dpi / 72), parts)
                for suffix, _ in parts:
                    if any(any(c.isalpha() for c in w["t"]) for w in words[suffix]):
                        (text_dir / f"p-{number:03d}{suffix}.json").write_text(
                            json.dumps(words[suffix], ensure_ascii=False), encoding="utf-8"
                        )
            for suffix, part in parts:
                target = pages_dir / f"p-{number:03d}{suffix}.jpg"
                if target.exists():
                    continue
                part.save(target, "JPEG", quality=JPEG_QUALITY)
                made.append(target.stem)
    return made
