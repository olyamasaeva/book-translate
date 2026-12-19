"""Параллели строк песен, причитаний и заговоров в SKVR (Suomen Kansan Vanhat Runot, SKS).

Поиск идёт через API TEI Publisher собрания; правописание записей старое, обычно без
háček: šoajannaińi → soajannainen, peäšše → peässe. Подстановка `*` работает
(`liitel*`). Запросы по одному с паузой.

    python3 skvr_search.py "liitelekse" "pysty pilven" "vaskivaippa"
"""

import html
import re
import sys
import time
import urllib.parse
import urllib.request

API = "https://aineistot.finlit.fi/exist/apps/skvr/api/search"
PAUSE_S = 1.0
MAX_HITS = 4
MAX_MATCHES = 2


def plain(s: str) -> list[str]:
    return [
        row.strip() for row in html.unescape(re.sub(r"<[^>]+>", "\n", s)).split("\n") if row.strip()
    ]


def search(query: str) -> list[dict]:
    url = API + "?" + urllib.parse.urlencode({"query": query})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (book-translate)"})
    body = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    out = []
    for card in body.split("<paper-card>")[1:]:
        place = re.search(r'standardized_municipality">([^<]*)', card)
        date = re.search(r'type="standardized">([^<]*)', card)
        ref = re.search(
            r'class="part">([^<]*)</span><a class="breadcrumb" href="([^"]*)"><idno type="id">([^<]*)',
            card,
        )
        out.append(
            {
                "ref": f"{ref.group(1)} {ref.group(3).strip()}" if ref else "",
                "url": f"https://aineistot.finlit.fi/exist/apps/skvr/{ref.group(2)}" if ref else "",
                "place": place.group(1) if place else "",
                "year": date.group(1) if date else "",
                "lines": [
                    " / ".join(plain(m))
                    for m in re.findall(r'<p><span class="previous">(.*?)</p>', card, re.S)
                ][:MAX_MATCHES],
            }
        )
    return out


if __name__ == "__main__":
    for q in sys.argv[1:]:
        time.sleep(PAUSE_S)
        hits = search(q)
        print(f"### {q}: на первой странице {len(hits)}")
        for h in hits[:MAX_HITS]:
            print(f"-- {h['ref']} | {h['place']} {h['year']} | {h['url']}")
            for line in h["lines"]:
                print("   " + line[:400])
