"""Перевод фраза к фразе: `pairs/p-NNN.json` → `translation/p-NNN.json`.

Страница пишется парами (фраза оригинала, фраза перевода), поэтому читалка подсвечивает пары предложений,
а не абзацы. Формат `pairs/p-NNN.json`:

    {"printed": "54", "kind": "text",
     "paras": [[["фраза", "перевод"], ["фраза", "перевод"]],     абзац прозы
               {"verse": [["строка", "строка перевода"]]}],     стих: строки через перевод строки
     "captions": [{"source": "...", "translation": "..."}],
     "notes": "примечание переводчика",
     "doubts": [{"word": "слово оригинала", "target": "слово перевода", "comment": "заметка переводчика"}]}

Сборка проверяет: в абзаце из нескольких пар `reader.sentences` делит оригинал и перевод ровно на столько
же фраз; `word` сомнения есть в оригинале страницы, `target` — в переводе. Цифры оригинала можно вернуть
в письмо книги (`source_digits` в `book.yaml`). Перевод, записанный не из пар, не перезаписывается без `force`.
"""

from __future__ import annotations

import json
from pathlib import Path

from book_translate import tools
from book_translate.reader import sentences

ASCII_DIGITS = "0123456789"
MARK = "from_pairs"


def page(data: dict, digits: str | None) -> tuple[dict, list[str]]:
    """Перевод страницы в схеме `source`/`translation` и список найденных расхождений."""
    table = str.maketrans(ASCII_DIGITS, digits) if digits else None
    problems, src_paras, tr_paras = [], [], []
    for i, para in enumerate(data.get("paras") or []):
        if isinstance(para, dict):
            lines = para["verse"]
            src = "\n".join(p[0] for p in lines)
            src_paras.append(src.translate(table) if table else src)
            tr_paras.append("\n".join(p[1] for p in lines))
            continue
        src = " ".join(p[0] for p in para)
        tr = " ".join(p[1] for p in para)
        if len(para) > 1:
            ns, nt = len(sentences(src)), len(sentences(tr))
            if ns != len(para) or nt != len(para):
                problems.append(
                    f"абзац {i}: пар {len(para)}, фраз в оригинале {ns}, в переводе {nt}"
                )
        src_paras.append(src.translate(table) if table else src)
        tr_paras.append(tr)
    source = "\n\n".join(src_paras)
    translation = "\n\n".join(tr_paras)
    for d in data.get("doubts") or []:
        word = d.get("word", "")
        if word and (word.translate(table) if table else word) not in source:
            problems.append(f"сомнение «{word}» не найдено в оригинале")
        target = d.get("target")
        if target and target.lower() not in translation.lower():
            problems.append(f"слово перевода «{target}» не найдено в переводе")
    out = {
        "printed": data.get("printed"),
        "kind": data.get("kind", "text"),
        "source": source,
        "translation": translation,
        "captions": data.get("captions") or [],
        "notes": data.get("notes", ""),
        "doubts": data.get("doubts") or [],
        MARK: True,
    }
    return out, problems


def run(book, force: bool = False) -> dict[str, list[str]]:
    workdir = Path(book.workdir)
    src_dir, dst_dir = workdir / "pairs", workdir / "translation"
    files = sorted(f for f in src_dir.glob("p-*.json") if tools.PAGE_ID.fullmatch(f.stem))
    if not files:
        raise FileNotFoundError(f"нет пар в {src_dir}")
    dst_dir.mkdir(parents=True, exist_ok=True)
    report = {}
    for f in files:
        target = dst_dir / f.name
        if (
            target.exists()
            and not force
            and not json.loads(target.read_text(encoding="utf-8")).get(MARK)
        ):
            raise FileExistsError(f"{target} записан не из пар; перезаписать — --force")
        out, problems = page(json.loads(f.read_text(encoding="utf-8")), book.source_digits)
        out["page"] = f.stem
        target.unlink(missing_ok=True)
        tools.write_build_file(dst_dir, target.name, json.dumps(out, ensure_ascii=False, indent=1))
        if problems:
            report[f.stem] = problems
    return report
