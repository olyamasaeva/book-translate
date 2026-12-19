"""Собрать словарь VepKar (CC BY 4.0) из дампа MySQL в SQLite: только словарные таблицы.

Дамп: http://dictorpus.krc.karelia.ru/ru/dumps (≈530 МБ gz). В дампе есть и таблицы
пользователей сайта — они не читаются и в базу не попадают.

    python3 vepkar_import.py vepkardb-YYYYMMDD.gz vepkar.sqlite
"""

import gzip
import re
import sqlite3
import sys

TABLES = {
    "langs",
    "dialects",
    "parts_of_speech",
    "lemmas",
    "meanings",
    "meaning_texts",
    "wordforms",
    "lemma_wordform",
    "dialect_meaning",
    "phrases",
    "lemma_phrase",
}
CREATE = re.compile(r"^CREATE TABLE `(\w+)`")
COLUMN = re.compile(r"^\s+`(\w+)`")
INSERT = re.compile(r"^INSERT INTO `(\w+)` VALUES ")
ESCAPES = {"0": "\0", "n": "\n", "r": "\r", "t": "\t", "Z": "\x1a", "b": "\b"}


INTEGER = re.compile(r"-?\d+")


def typed(value):
    return int(value) if value is not None and INTEGER.fullmatch(value) else value


def rows(values: str):
    """Строки значений `(a,'b',NULL),(…)` из INSERT; строковые литералы MySQL с экранированием."""
    i, n = 0, len(values)
    while i < n:
        if values[i] != "(":
            i += 1
            continue
        i += 1
        row, field, quoted = [], [], False
        while i < n:
            c = values[i]
            if quoted:
                if c == "\\":
                    nxt = values[i + 1]
                    field.append(ESCAPES.get(nxt, nxt))
                    i += 2
                    continue
                if c == "'":
                    if i + 1 < n and values[i + 1] == "'":
                        field.append("'")
                        i += 2
                        continue
                    quoted = False
                else:
                    field.append(c)
                i += 1
                continue
            if c == "'":
                quoted = True
                field = []
                i += 1
                continue
            if c in ",)":
                raw = "".join(field)
                row.append(None if raw == "NULL" else raw)
                field = []
                i += 1
                if c == ")":
                    yield row
                    break
                continue
            field.append(c)
            i += 1


def main(dump: str, target: str) -> None:
    db = sqlite3.connect(target)
    columns, table = {}, None
    counts = {}
    with gzip.open(dump, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = CREATE.match(line)
            if m:
                table = m.group(1)
                columns[table] = []
                continue
            if table and line.startswith(")"):
                if table in TABLES:
                    cols = ", ".join(f'"{c}"' for c in columns[table])
                    db.execute(f'DROP TABLE IF EXISTS "{table}"')
                    db.execute(f'CREATE TABLE "{table}" ({cols})')
                table = None
                continue
            if table:
                c = COLUMN.match(line)
                if c:
                    columns[table].append(c.group(1))
                continue
            m = INSERT.match(line)
            if m and m.group(1) in TABLES:
                name = m.group(1)
                width = len(columns[name])
                marks = ", ".join("?" * width)
                batch = [[typed(v) for v in r] for r in rows(line[m.end() :]) if len(r) == width]
                db.executemany(f'INSERT INTO "{name}" VALUES ({marks})', batch)
                counts[name] = counts.get(name, 0) + len(batch)
    db.execute("CREATE INDEX IF NOT EXISTS lemmas_lemma ON lemmas(lemma)")
    db.execute("CREATE INDEX IF NOT EXISTS wordforms_wordform ON wordforms(wordform)")
    db.execute("CREATE INDEX IF NOT EXISTS lw_wordform ON lemma_wordform(wordform_id)")
    db.execute("CREATE INDEX IF NOT EXISTS meanings_lemma ON meanings(lemma_id)")
    db.execute("CREATE INDEX IF NOT EXISTS mt_meaning ON meaning_texts(meaning_id)")
    db.commit()
    for name in sorted(counts):
        print(f"{name}: {counts[name]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
