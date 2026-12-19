"""Вторая проверка перевода моделью (Codex): вердикты по сомнениям и замечания по смыслу.

`review` пишет промпт в `<книга>/astra/prompt.md`, запускает `codex exec` в папке книги и после прогона
проверяет: файлы `translation/` не изменились (контрольные суммы до и после), отчёты лежат в `astra/` с
нужными заголовками. Вердикты по сомнениям копируются в `сомнения-astra.tsv` рядом с `book.yaml` — их
показывает читалка, пока у сомнения нет `comment`. Имя Astra остаётся в рабочих файлах, получателю его не видно.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

REVIEW_DIR = "astra"
DOUBTS_FILE = "сомнения-astra.tsv"
REMARKS_FILE = "замечания.tsv"
SUMMARY_FILE = "итог.md"
DOUBTS_HEADER = "страница\tслово\tвердикт\tвариант_astra\tпояснение"
REMARKS_HEADER = "страница\tоригинал\tперевод_сейчас\tпроблема\tкак_исправить\tважность"
TIMEOUT_S = 3 * 3600

PROMPT = """Ты — второй переводчик и редактор. Проверь перевод: {heading}.
Язык оригинала — код {source_lang}, письмо {direction}; язык перевода — {target_lang}.

Перевод лежит в `translation/p-NNN.json`: поле `source` — оригинал (абзацы через пустую строку),
`translation` — перевод в той же разметке, абзац к абзацу и, где возможно, предложение к предложению.
`doubts` — слова, в которых переводчик не уверен: `word` (оригинал), `target` (перевод), `comment` или
`guess` (его заметка). Скан страницы — `pages/p-NNN.jpg`: по нему сверяй спорное место (огласовки, цифры,
буквы). Если пишешь, что на скане что-то напечатано, — назови страницу и опиши, что видно.

Файлы в `translation/` НЕ МЕНЯЙ. Пиши только в папку `{review_dir}/`.

Задача 1. Для каждого сомнения из `doubts` всех страниц дай вердикт. Запиши `{review_dir}/{doubts_file}` —
TSV с заголовком ровно:
{doubts_header}
- страница — id файла (p-006), слово — `word` ровно как в JSON;
- вердикт — одно из: «согласна», «частично», «не согласна», «не знаю»;
- вариант_astra — твой перевод, если он другой; иначе пусто;
- пояснение — коротко, почему, с источником (словарь, работа, страница). Не выдумывай: не знаешь — «не знаю».

Задача 2. Сверь перевод с оригиналом по смыслу, предложение за предложением, все страницы.
Ищи: искажение смысла, пропуск, добавление, неверное имя, топоним, дату, номер страницы или года в ссылке,
неверный термин, неверно понятую конструкцию. Стиль и вкусовые правки не нужны.
Запиши `{review_dir}/{remarks_file}` с заголовком ровно:
{remarks_header}
- оригинал и перевод_сейчас — точные фрагменты (короткие, но уникальные на странице);
- важность — «ошибка» (смысл искажён), «неточно», «мелочь».
Отдельно проверь передачу имён и названий по принятой традиции языка перевода, имена авторов в
библиографии (обратная транскрипция часто искажает европейские фамилии), календари дат и
единообразие терминов по всему тексту.

В конце напиши `{review_dir}/{summary_file}` в 5–10 строк: общее качество перевода, сколько замечаний
каждого уровня, самые важные три.
"""


def prompt(book) -> str:
    heading = (book.title or {}).get("heading", book.slug).replace("<br>", " ")
    return PROMPT.format(
        heading=heading,
        source_lang=book.ocr_lang,
        direction="справа налево" if book.source_dir == "rtl" else "слева направо",
        target_lang=book.target_lang,
        review_dir=REVIEW_DIR,
        doubts_file=DOUBTS_FILE,
        remarks_file=REMARKS_FILE,
        summary_file=SUMMARY_FILE,
        doubts_header=DOUBTS_HEADER,
        remarks_header=REMARKS_HEADER,
    )


def checksums(folder: Path) -> dict[str, str]:
    return {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(folder.glob("*.json"))
    }


def problems(workdir: Path, before: dict[str, str]) -> list[str]:
    """Что не так после прогона: изменённый перевод, нет отчёта, не тот заголовок."""
    out = []
    after = checksums(workdir / "translation")
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    if changed:
        out.append(f"перевод изменён проверкой: {', '.join(changed)}")
    review = workdir / REVIEW_DIR
    for name, header in ((DOUBTS_FILE, DOUBTS_HEADER), (REMARKS_FILE, REMARKS_HEADER)):
        path = review / name
        if not path.exists():
            out.append(f"нет {REVIEW_DIR}/{name}")
        elif path.read_text(encoding="utf-8").split("\n", 1)[0].strip() != header:
            out.append(f"{REVIEW_DIR}/{name}: заголовок не тот")
    if not (review / SUMMARY_FILE).exists():
        out.append(f"нет {REVIEW_DIR}/{SUMMARY_FILE}")
    return out


def run(book, dry_run: bool = False, runner=subprocess.run) -> list[str]:
    workdir = Path(book.workdir)
    if not (workdir / "translation").is_dir():
        raise FileNotFoundError(f"нет переводов в {workdir / 'translation'}")
    review = workdir / REVIEW_DIR
    review.mkdir(exist_ok=True)
    text = prompt(book)
    (review / "prompt.md").write_text(text, encoding="utf-8")
    if dry_run:
        return []
    before = checksums(workdir / "translation")
    with (review / "codex.log").open("w", encoding="utf-8") as log:
        result = runner(
            [
                "codex",
                "exec",
                "--skip-git-repo-check",
                "-s",
                "workspace-write",
                "-C",
                str(workdir),
                text,
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=TIMEOUT_S,
        )
    found = problems(workdir, before)
    if result.returncode:
        found.insert(
            0, f"codex завершился с кодом {result.returncode}, журнал — {REVIEW_DIR}/codex.log"
        )
    doubts = review / DOUBTS_FILE
    if doubts.exists() and not any("перевод изменён" in p for p in found):
        shutil.copyfile(doubts, workdir / DOUBTS_FILE)
    return found
