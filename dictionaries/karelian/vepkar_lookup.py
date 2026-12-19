"""Первый круг проверки сомнений перевода с карельского/вепсского по словарю VepKar.

Для каждого слова из `doubts` страниц ищет: точную словоформу (VepKar хранит формы
с привязкой к лемме), затем лемму, затем основу (слово без 1–4 последних букв, не короче
MIN_STEM). Печатает кандидатов с русскими значениями и диалектами; способ находки
указан — совпадение по основе слабое и подтверждением не считается.

    python3 vepkar_lookup.py vepkar.sqlite <книга>/translation [--json out.json]
"""

import argparse
import json
import re
import sqlite3
from pathlib import Path

KARELIAN_LANGS = (4, 5, 6)
RUSSIAN = 2
MIN_STEM = 4
MAX_CUT = 4
MAX_CANDIDATES = 6
APOSTROPHES = re.compile(r"[ʹ’'`´]")
SPLIT = re.compile(r"[\s/…‿,;:!?«»\"()—–-]+")
STRONG = ("словоформа", "лемма")


def norm(word: str) -> str:
    return APOSTROPHES.sub("", word.lower()).strip(".")


class Dictionary:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.create_function("norm", 1, norm, deterministic=True)
        langs = ",".join(map(str, KARELIAN_LANGS))
        self.db.execute(
            f"CREATE TEMP TABLE k AS SELECT id, lemma, norm(lemma) AS n, lang_id, pos_id "
            f"FROM lemmas WHERE lang_id IN ({langs})"
        )
        self.db.execute("CREATE INDEX temp.k_n ON k(n)")
        self.db.execute(
            "CREATE TEMP TABLE wf AS SELECT DISTINCT norm(w.wordform) AS n, lw.lemma_id "
            "FROM wordforms w JOIN lemma_wordform lw ON lw.wordform_id = w.id "
            "JOIN k ON k.id = lw.lemma_id"
        )
        self.db.execute("CREATE INDEX temp.wf_n ON wf(n)")
        self.lang = dict(self.db.execute("SELECT id, name_ru FROM langs"))
        self.pos = dict(self.db.execute("SELECT id, name_ru FROM parts_of_speech"))

    def meanings(self, lemma_id: int) -> list[str]:
        out = []
        for mid, n in self.db.execute(
            "SELECT id, meaning_n FROM meanings WHERE lemma_id = ? ORDER BY meaning_n", (lemma_id,)
        ):
            text = self.db.execute(
                "SELECT meaning_text FROM meaning_texts WHERE meaning_id = ? AND lang_id = ?",
                (mid, RUSSIAN),
            ).fetchone()
            if text and text[0]:
                out.append(text[0])
        return out

    def describe(self, lemma_id: int, how: str) -> dict:
        lemma, lang, pos = self.db.execute(
            "SELECT lemma, lang_id, pos_id FROM k WHERE id = ?", (lemma_id,)
        ).fetchone()
        return {
            "lemma": lemma,
            "lang": self.lang.get(lang, ""),
            "pos": self.pos.get(pos, ""),
            "how": how,
            "meanings": self.meanings(lemma_id),
            "url": f"http://dictorpus.krc.karelia.ru/ru/dict/lemma/{lemma_id}",
        }

    def token(self, token: str) -> list[dict]:
        n = norm(token)
        if len(n) < 2:
            return []
        ids = [r[0] for r in self.db.execute("SELECT DISTINCT lemma_id FROM wf WHERE n = ?", (n,))]
        if ids:
            return [self.describe(i, "словоформа") for i in ids[:MAX_CANDIDATES]]
        ids = [r[0] for r in self.db.execute("SELECT id FROM k WHERE n = ?", (n,))]
        if ids:
            return [self.describe(i, "лемма") for i in ids[:MAX_CANDIDATES]]
        for cut in range(1, MAX_CUT + 1):
            stem = n[:-cut]
            if len(stem) < MIN_STEM:
                break
            ids = [
                r[0]
                for r in self.db.execute(
                    "SELECT id FROM k WHERE n LIKE ? ORDER BY length(n) LIMIT ?",
                    (stem + "%", MAX_CANDIDATES),
                )
            ]
            if ids:
                return [self.describe(i, f"основа {stem}-") for i in ids]
        return []


def doubts(translation: Path):
    for f in sorted(translation.glob("p-*.json")):
        t = json.loads(f.read_text())
        for d in t.get("doubts") or []:
            yield t["page"], d


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("sqlite")
    ap.add_argument("translation", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--lang", default="krl", help="брать только сомнения с этим lang (пусто — все)")
    args = ap.parse_args()
    dic = Dictionary(args.sqlite)
    result, seen = [], {}
    for pid, d in doubts(args.translation):
        if args.lang and d.get("lang") != args.lang:
            continue
        word = d.get("word", "")
        if word not in seen:
            seen[word] = {tok: dic.token(tok) for tok in SPLIT.split(word) if tok}
        found = seen[word]
        strong = any(c["how"] in STRONG for cands in found.values() for c in cands)
        weak = any(found.values())
        result.append(
            {
                "page": pid,
                "word": word,
                "context": d.get("context", ""),
                "guess": d.get("guess", ""),
                "checked": d.get("checked", ""),
                "strength": "сильная" if strong else "слабая" if weak else "нет",
                "found": found,
            }
        )
    total = len(result)
    by = {k: sum(r["strength"] == k for r in result) for k in ("сильная", "слабая", "нет")}
    print(
        f"сомнений {total}: находка по форме или лемме {by['сильная']}, только по основе {by['слабая']}, нет {by['нет']}"
    )
    if args.json:
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
