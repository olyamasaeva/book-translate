"""Перевод обычным текстом: PDF только с переводом, без сканов и оригинала.

Колонтитулы (абзац, который без цифр повторяется на нескольких страницах) убираются, абзац, разорванный
переходом страницы, склеивается, номер страницы оригинала стоит в тексте мелкой серой меткой. Примечания
переводчика собираются в конце.
"""

from __future__ import annotations

import glob
import html
import re
from collections import Counter
from pathlib import Path

from book_translate import page_json, tools

RUNNING_MIN_PAGES = 3
OPEN_END = re.compile(r"[^.!?…:;»\")\]]$")
CONTINUES = re.compile(r"^[a-zа-яё(«\"—–-]")

CSS = """
@page{size:A4;margin:22mm 24mm 22mm 24mm}
body{font:11.5pt/1.55 "Noto Serif","PT Serif",Georgia,serif;color:#1d1d1d}
h1{font-size:20pt;line-height:1.25;margin:0 0 18pt}
h2{font-size:13.5pt;margin:16pt 0 6pt;break-after:avoid}
p{margin:0 0 6pt;text-align:justify;hyphens:auto}
p.verse{margin:6pt 0 6pt 1.5em;text-align:left;font-style:italic}
.pg{font:7.5pt "Noto Sans","PT Sans",sans-serif;color:#8a8a8a;vertical-align:super;margin:0 2pt}
.notes{margin-top:22pt;border-top:1px solid #bbb;padding-top:8pt;font-size:9.5pt}
.notes p{text-align:left}
"""


def running_heads(pages: list[list[str]]) -> set[str]:
    """Абзацы-колонтитулы: без цифр совпадают на `RUNNING_MIN_PAGES` страницах и больше."""
    counts = Counter(
        key for paras in pages for key in {re.sub(r"\d+", "", p).strip() for p in paras}
    )
    return {k for k, n in counts.items() if n >= RUNNING_MIN_PAGES and k}


def blocks(paras_by_page: list[tuple[str, list[str]]]) -> list[tuple[str, str]]:
    """Абзацы книги по порядку: (вид, html); абзац, разорванный страницей, склеен."""
    out: list[list] = []
    for label, paras in paras_by_page:
        marker = f'<span class="pg">{html.escape(label)}</span>'
        for i, para in enumerate(paras):
            if para.startswith("# "):
                out.append(["h2", html.escape(para[2:].strip())])
                continue
            lines = para.split("\n")
            if len(lines) > 1:
                body = "<br>".join(html.escape(row) for row in lines)
                out.append(["verse", (marker if i == 0 else "") + body])
                continue
            text = html.escape(para)
            if (
                i == 0
                and out
                and out[-1][0] == "p"
                and OPEN_END.search(out[-1][2])
                and CONTINUES.match(para)
            ):
                out[-1][1] += f" {marker}{text}"
                out[-1][2] = para
                continue
            out.append(["p", (marker if i == 0 else "") + text, para])
    return [(b[0], b[1]) for b in out]


def document(lang: str, title_html: str, body_html: str) -> str:
    """HTML для печати: без скриптов, CSP запрещает сеть, файлы и любой скрипт."""
    return (
        f'<!doctype html><html lang="{html.escape(lang)}"><head><meta charset="utf-8">'
        f"{tools.csp_meta('')}<style>{CSS}</style></head><body><h1>{title_html}</h1>{body_html}</body></html>"
    )


def run(book, out: str | None = None, force: bool = False) -> Path:
    workdir = Path(book.workdir)
    target = Path(out) if out else Path(book.out_plain)
    files = sorted(
        f
        for f in glob.glob(str(workdir / "translation" / "p-*.json"))
        if tools.PAGE_ID.fullmatch(Path(f).stem)
    )
    if not files:
        raise FileNotFoundError(f"нет переводов в {workdir / 'translation'}")
    pages = []
    for f in files:
        t = page_json.read(f)
        if t.get("kind") == "blank":
            continue
        paras = [
            p.strip()
            for p in re.split(r"\n\s*\n", (t.get("translation") or "").strip())
            if p.strip()
        ]
        label = f"{book.label('page')} {t['printed']}" if t.get("printed") else Path(f).stem
        pages.append((label, paras, (t.get("notes") or "").strip()))
    heads = running_heads([p for _, p, _ in pages])
    cleaned = [
        (label, [p for p in paras if re.sub(r"\d+", "", p).strip() not in heads])
        for label, paras, _ in pages
    ]
    body = []
    for kind, text in blocks(cleaned):
        if kind == "h2":
            body.append(f"<h2>{text}</h2>")
        elif kind == "verse":
            body.append(f'<p class="verse">{text}</p>')
        else:
            body.append(f"<p>{text}</p>")
    notes = [(label, n) for label, _, n in pages if n]
    notes_html = (
        '<div class="notes"><h2>Примечания переводчика</h2>'
        + "".join(f"<p><b>{html.escape(label)}.</b> {html.escape(n)}</p>" for label, n in notes)
        + "</div>"
        if notes
        else ""
    )
    heading = (book.title or {}).get("heading", book.slug)
    title = "<br>".join(html.escape(part) for part in heading.split("<br>"))
    doc = document(book.target_lang, title, "".join(body) + notes_html)
    path = tools.write_build_file(Path(book.build), "plain.html", doc)
    result = tools.print_pdf(tools.find_chrome(book.chrome), path, target, force=force)
    print(
        f"{result}: страниц оригинала {len(pages)}, колонтитулов убрано {len(heads)}, примечаний {len(notes)}"
    )
    return result
