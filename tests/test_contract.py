"""Исполняемые спеки пунктов SPEC.md на маленьких примерах, без книги и без Chrome."""

import subprocess
import base64
import hashlib
import sys
from pathlib import Path

import pytest
from PIL import Image

from book_translate import compress, inplace, page_json, pages, reader, settings, tools

EXAMPLE = Path(__file__).resolve().parent.parent / "conf" / "book.example.yaml"
MINIMAL = (
    "slug: x\nocr_lang: eng\nsource_lower: a-z\nsource_upper: A-Z\n"
    "target_letters: а-яА-Я\ntarget_lang: ru\nnotes_headings: [Notes]\n"
)


@pytest.fixture
def book():
    b = settings.load(EXAMPLE)
    inplace.configure(b)
    return b


def config(tmp_path, text):
    path = tmp_path / "book.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.contract("BT-1.1")
def test_относительные_пути_книги_от_каталога_конфига(book):
    """Given пример конфига, When загружаем, Then рабочий каталог и выходы — абсолютные пути рядом с ним."""
    assert book.workdir == EXAMPLE.parent
    assert book.out_inplace == EXAMPLE.parent / "example-inplace.pdf"
    assert book.pages == EXAMPLE.parent / "pages"


@pytest.mark.contract("BT-1.2")
def test_неизвестное_поле_конфига_не_проглатывается(tmp_path):
    """Given опечатка в имени поля, When загружаем, Then ошибка с именем поля, а не молчаливый дефолт."""
    with pytest.raises(ValueError, match="ocr_lnag"):
        settings.load(config(tmp_path, MINIMAL + "ocr_lnag: eng\n"))


@pytest.mark.contract("BT-1.3")
def test_язык_книги_не_подставляется_молча(tmp_path):
    """Given конфиг без языка книги, When загружаем, Then ошибка с именами полей, а не язык по умолчанию."""
    with pytest.raises(ValueError, match="ocr_lang.*source_lower"):
        settings.load(config(tmp_path, "slug: x\n"))


@pytest.mark.contract("BT-1.4")
@pytest.mark.parametrize(
    "old, new, field",
    [
        ("notes_headings: [Notes]", "notes_headings: Notes", "notes_headings"),
        ("slug: x", "slug: x\npage_width_mm: -5", "page_width_mm"),
        ("slug: x", "slug: x\nspreads: sometimes", "spreads"),
        ("slug: x", "slug: x\nlabels: {pgae: p.}", "pgae"),
    ],
)
def test_неверный_тип_поля_ловится_при_загрузке(tmp_path, old, new, field):
    """Given поле неверного типа или значения, When загружаем, Then ошибка с именем поля."""
    with pytest.raises(ValueError, match=field):
        settings.load(config(tmp_path, MINIMAL.replace(old, new)))


@pytest.mark.contract("BT-2.1")
def test_цитата_в_несколько_строф_с_подписью(book):
    """Given песня в две строфы и подпись после закрывающей кавычки, When ищем цитаты, Then одна пара целиком."""
    t = {
        "source": '"Row the boat,\nrow it slow,\n\nhome is where the rivers go!"\nSong from the coast',
        "translation": "«Греби, греби,\nне спеши,\n\nдом там, где реки!»\nПесня с побережья",
    }
    found = inplace.quotes(t)
    assert len(found) == 1
    assert "rivers" in found[0]["source"] and "реки" in found[0]["translation"]


@pytest.mark.contract("BT-2.2")
def test_абзац_со_словом_в_кавычках_не_цитата(book):
    """Given абзац начинается со слова в кавычках, When ищем цитаты, Then цитат нет."""
    t = {
        "source": '"Sunday dress" was kept in a chest.',
        "translation": "«Воскресное платье» хранили в сундуке.",
    }
    assert inplace.quotes(t) == []


@pytest.mark.contract("BT-2.3")
def test_страница_песен_набирается_заново(book):
    """Given страница с тремя куплетами и порог 3, When решаем раскладку, Then страница набирается заново; при пороге 0 — нет."""
    verse = "a\nb\n\nc\nd\n\nprose\n\ne\nf"
    t = {"source": verse, "translation": verse, "kind": "text"}
    inplace.RETYPESET_VERSE_PARAGRAPHS = 3
    assert inplace.retypeset("p-005", t)
    inplace.RETYPESET_VERSE_PARAGRAPHS = 4
    assert not inplace.retypeset("p-005", t)
    inplace.RETYPESET_VERSE_PARAGRAPHS = 0
    assert not inplace.retypeset("p-005", t)


@pytest.mark.contract("BT-3.1")
def test_сноски_в_строку_разводятся_по_номерам(book):
    """Given сноски одной строкой, When разбираем, Then у каждой свой номер и текст, авторы — в форме перевода."""
    body, notes = inplace.split_notes("Текст.\n\nПримечания: 34 Smith 1901, 18. 35 Brown 1930, 27.")
    assert body.strip() == "Текст."
    assert [n for n, _ in notes] == ["34", "35"]
    assert "Смит" in inplace.notes_html(notes)


@pytest.mark.contract("BT-4.1")
def test_разворот_режется_на_две_страницы():
    """Given картинка шире своей высоты, When режем, Then две половины a и b; одиночная — одна."""
    spread = pages.split(Image.new("RGB", (2000, 1400)))
    single = pages.split(Image.new("RGB", (1000, 1400)))
    assert [s for s, _ in spread] == ["a", "b"] and spread[0][1].width == 1000
    assert [s for s, _ in single] == [""]


@pytest.mark.contract("BT-4.2")
def test_развороты_можно_задать_явно():
    """Given режим разворотов из конфига, When режем, Then never не режет широкую, always режет узкую."""
    assert [s for s, _ in pages.split(Image.new("RGB", (2000, 1400)), "never")] == [""]
    assert [s for s, _ in pages.split(Image.new("RGB", (1000, 1400)), "always")] == ["a", "b"]


@pytest.mark.contract("BT-5.1")
def test_алфавит_оригинала_из_конфига(tmp_path):
    """Given книга с кириллическим оригиналом, When берём буквы слова, Then кириллица не выбрасывается."""
    text = MINIMAL.replace("source_lower: a-z", 'source_lower: "а-яё"').replace(
        "source_upper: A-Z", 'source_upper: "А-ЯЁ"'
    )
    inplace.configure(settings.load(config(tmp_path, text)))
    assert inplace.letters("Сарафан!") == "сарафан"
    inplace.configure(settings.load(EXAMPLE))


@pytest.mark.contract("BT-5.2")
@pytest.mark.parametrize("word", ["العربية", "中文测试", "HELLO", "word"])
def test_слово_оригинала_без_строчных_букв_не_выбрасывается(book, word):
    """Given уверенно прочитанное слово без регистра или заглавными, When классифицируем, Then это слово оригинала."""
    assert inplace.is_source_word({"t": word, "c": 95})
    assert not inplace.is_source_word({"t": "wOrDs", "c": 95})


@pytest.mark.contract("BT-6.1")
def test_сжатие_не_перезаписывает_файл(tmp_path):
    """Given файл с выходным именем уже есть, When сжимаем, Then отказ, существующий файл цел."""
    src, out = tmp_path / "a.pdf", tmp_path / "a-compressed.pdf"
    src.write_bytes(b"%PDF-1.4")
    out.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        compress.run(src)
    assert out.read_bytes() == b"keep"


@pytest.mark.contract("BT-6.2")
def test_сборка_pdf_не_перезаписывает_без_force(tmp_path):
    """Given выходной PDF уже есть, When печатаем без force, Then отказ до запуска Chrome, файл цел."""
    out = tmp_path / "book.pdf"
    out.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        tools.print_pdf("chrome-is-not-called", tmp_path / "book.html", out)
    assert out.read_bytes() == b"keep"


@pytest.mark.contract("BT-7.1")
def test_перевод_страницы_в_старой_схеме_читается(tmp_path):
    """Given файл страницы с ключами fi/ru, When читаем, Then поля source/translation, и у подписей тоже."""
    path = tmp_path / "p-001.json"
    path.write_text(
        '{"page": "p-001", "fi": "Sleeve", "ru": "Рукав", "captions": [{"fi": "Front", "ru": "Перед"}]}',
        encoding="utf-8",
    )
    page = page_json.read(path)
    assert (page["source"], page["translation"]) == ("Sleeve", "Рукав")
    assert page["captions"] == [{"source": "Front", "translation": "Перед"}]


@pytest.mark.contract("BT-7.2")
def test_перевод_страницы_неверного_типа_ловится(tmp_path):
    """Given перевод не строкой, When читаем, Then ошибка с именем файла и поля."""
    path = tmp_path / "p-002.json"
    path.write_text('{"page": "p-002", "translation": 42}', encoding="utf-8")
    with pytest.raises(ValueError, match="p-002.json.*translation"):
        page_json.read(path)


@pytest.mark.contract("BT-8.1")
@pytest.mark.parametrize("pid", ["../etc/passwd", "/tmp/x", "p-001/../../x", 'p-1a"><b>'])
def test_идентификатор_страницы_не_становится_путём(pid):
    """Given идентификатор страницы с путём или разметкой, When проверяем, Then отказ."""
    with pytest.raises(ValueError):
        tools.checked_page_ids(["p-001", pid])


@pytest.mark.contract("BT-8.2")
def test_slug_не_выводит_за_каталог(tmp_path):
    """Given slug с переходом по каталогам, When загружаем конфиг, Then отказ."""
    with pytest.raises(ValueError, match="slug"):
        settings.load(config(tmp_path, MINIMAL.replace("slug: x", "slug: ../../home/x")))


@pytest.mark.contract("BT-8.3")
def test_csp_разрешает_только_скрипт_подгонки():
    """Given скрипт подгонки, When строим политику, Then скрипт разрешён только по хешу, сеть и файлы закрыты."""
    meta = tools.csp_meta(inplace.FIT_JS)
    digest = base64.b64encode(hashlib.sha256(inplace.FIT_JS.encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}';" in meta
    assert "default-src 'none'" in meta and "img-src data:;" in meta
    assert "unsafe-inline" not in meta.split("script-src")[1]


@pytest.mark.contract("BT-9.1")
def test_упавший_tesseract_не_даёт_пустой_результат():
    """Given программа распознавания завершилась с ошибкой, When распознаём, Then исключение, а не пустой TSV."""
    with pytest.raises(tools.ToolError):
        tools.ocr_tsv(sys.executable, {}, Image.new("L", (10, 10)), "eng", 6)


@pytest.mark.contract("BT-9.2")
def test_нет_программы_понятная_ошибка():
    """Given программы нет в системе, When ищем, Then ToolError с её именем."""
    with pytest.raises(tools.ToolError, match="no-such-binary-xyz"):
        tools.find_executable("no-such-binary-xyz")


@pytest.mark.contract("BT-10.1")
def test_читалка_сопоставляет_строки_предложения_и_абзацы():
    """Given стих, абзац с равным числом предложений и абзац с разным, When сопоставляем, Then строки, фразы, целый абзац."""
    source = "Lenti kokko,\nkoilta ilmoin.\n\nHän tuli. Hän meni.\n\nSe oli hyvä. Ja kaunis."
    translation = "Летел орёл,\nс востока.\n\nОн пришёл. Он ушёл.\n\nЭто было хорошо и красиво."
    paras = reader.units(source, translation)
    assert paras[0] == ([("Lenti kokko,", "Летел орёл,"), ("koilta ilmoin.", "с востока.")], True)
    assert paras[1] == ([("Hän tuli.", "Он пришёл."), ("Hän meni.", "Он ушёл.")], False)
    assert paras[2] == ([("Se oli hyvä. Ja kaunis.", "Это было хорошо и красиво.")], False)
    assert reader.units("a\n\nb", "только один") == [([("a\n\nb", "только один")], False)]


@pytest.mark.contract("BT-10.2")
def test_читалка_выделяет_сомнительное_слово_с_подсказкой():
    """Given сомнение «kešu repońi / x» и текст, When размечаем, Then первое вхождение в mark с догадкой."""
    texts = ["reunašša kešu repońi, vierellä", "kešu repońi ещё раз"]
    doubts = [{"word": "kešu repońi / zzz", "guess": "ручная лисонька"}]
    tips = [reader.doubt_tip(doubts[0], {"вердикт": "верно"})]
    spans = reader.doubt_spans(texts, doubts, tips)
    assert spans[1] == []
    html_text = reader.marked(texts[0], spans[0])
    assert '<mark class="doubt"' in html_text and "kešu repońi</mark>" in html_text
    assert "ручная лисонька" in html_text and "второе мнение: верно" in html_text


def test_читалка_показывает_вердикт_словаря():
    """Given сомнение, подтверждённое словарём, и сомнение с правкой, When размечаем, Then вердикт в подсказке, подтверждённое — бледным."""
    texts = ["hasie kannata, kosinolla istu"]
    doubts = [
        {
            "word": "hasie",
            "guess": "спорить",
            "checked": "нет — расходится",
            "dictionary": "хвалить",
            "fix": "хвастаться",
        },
        {"word": "kosinolla", "guess": "голбец", "checked": "да — совпадает"},
    ]
    tips = [reader.doubt_tip(d, None) for d in doubts]
    html_text = reader.marked(texts[0], reader.doubt_spans(texts, doubts, tips)[0])
    assert "словарь: нет — расходится — хвалить" in html_text and "правка: хвастаться" in html_text
    assert '<mark class="doubt ok"' in html_text and '<mark class="doubt" ' in html_text


def test_читалка_показывает_справки_других_словарей():
    """Given сомнение со справкой корпуса «да», When размечаем, Then справка в подсказке, слово бледным."""
    texts = ["Liitelekši, loatelekši"]
    doubts = [
        {
            "word": "loatelekši",
            "guess": "кружил?",
            "checked": "частично",
            "lookups": [{"source": "SKVR", "verdict": "да", "note": "Liitelekse loatelekse"}],
        }
    ]
    tips = [reader.doubt_tip(d, None) for d in doubts]
    html_text = reader.marked(texts[0], reader.doubt_spans(texts, doubts, tips)[0])
    assert "SKVR: да — Liitelekse loatelekse" in html_text
    assert '<mark class="doubt ok"' in html_text


def test_читалка_не_заменяет_файл_без_force(tmp_path):
    """Given готовый файл читалки, When публикуем без force, Then отказ и файл цел; с force — заменён, временных нет."""
    target = tmp_path / "r.html"
    target.write_text("старое", encoding="utf-8")
    with pytest.raises(FileExistsError):
        reader.publish(target, "новое", force=False)
    assert target.read_text(encoding="utf-8") == "старое"
    reader.publish(target, "новое", force=True)
    assert target.read_text(encoding="utf-8") == "новое"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["r.html"]


def test_читалка_делит_длинное_сомнение_без_зависания():
    """Given слово из тысяч пробелов без разделителей, When делим на части, Then одна часть и линейное время."""
    word = "a" + " " * 50000 + "b"
    assert reader.ALTERNATIVES.split(word) == [word]
    assert reader.doubt_spans(["a b"], [{"word": word}], ["tip"]) == [[]]


def spaced_text_page(word_gap, column_gap=None):
    from PIL import ImageDraw

    letter_w, letter_h, letter_gap, pitch = 8, 12, 3, 40
    page = Image.new("L", (900, 400), 245)
    draw = ImageDraw.Draw(page)
    columns = [(40, 420)] if column_gap is None else [(40, 400), (400 + column_gap, 860)]
    for left, right in columns:
        for row in range(6):
            x, y = left, 40 + row * pitch
            while x + 4 * (letter_w + letter_gap) < right:
                for _ in range(4):
                    draw.rectangle([x, y, x + letter_w, y + letter_h], fill=20)
                    x += letter_w + letter_gap
                x += word_gap
    return page


@pytest.mark.contract("BT-11.1")
def test_набор_с_разгонкой_склеивается_в_абзац():
    """Given строки с пробелом в две высоты буквы и шагом в три, When ищем блоки, Then один блок абзаца."""
    from book_translate import layout

    blocks, _ = layout.text_blocks(spaced_text_page(word_gap=24))
    assert len(blocks) == 1
    assert blocks[0]["rows"] == 6


@pytest.mark.contract("BT-11.1")
def test_разгонка_не_склеивает_колонки():
    """Given две колонки с просветом в пять высот буквы, When ищем блоки, Then две колонки — два блока."""
    from book_translate import layout

    blocks, _ = layout.text_blocks(spaced_text_page(word_gap=24, column_gap=60))
    assert len(blocks) == 2


def layer_word(t, x0, y0, c=96.0, w=None, h=20):
    return {"t": t, "x0": x0, "y0": y0, "x1": x0 + (w or 12 * len(t)), "y1": y0 + h, "c": c}


@pytest.mark.contract("BT-13.2")
def test_слои_pdf_строки_и_колонки():
    """Given две колонки по две строки, When строим блоки из слов слоя, Then два блока по две строки."""
    from book_translate import layout

    words = []
    for left in (40, 400):
        for row in range(2):
            words += [
                layer_word("alpha", left, 100 + 26 * row),
                layer_word("beta", left + 80, 100 + 26 * row),
            ]
    blocks = layout.pdf_blocks(words)
    assert len(blocks) == 2
    assert [b["rows"] for b in blocks] == [2, 2]
    assert all(b["from_pdf"] for b in blocks)


@pytest.mark.contract("BT-13.2")
def test_слой_pdf_шумный_блок_отбрасывается():
    """Given блок, где большинство слов не из оригинала, When строим блоки, Then блока нет."""
    from book_translate import layout

    words = [
        layer_word("Waést", 40, 100, c=30.0),
        layer_word("ONE", 110, 100, c=30.0),
        layer_word("Heads", 160, 100),
    ]
    assert layout.pdf_blocks(words) == []


@pytest.mark.contract("BT-13.1")
def test_слова_разворота_делятся_по_половинам():
    """Given слова на обеих половинах разворота, When делим, Then у правой координаты сдвинуты."""
    left = Image.new("RGB", (100, 140))
    parts = [("a", left), ("b", Image.new("RGB", (100, 140)))]
    words = [
        {"t": "one", "x0": 10, "y0": 5, "x1": 30, "y1": 15},
        {"t": "two", "x0": 120, "y0": 5, "x1": 150, "y1": 15},
    ]
    split = pages.split_words(words, parts)
    assert [w["t"] for w in split["a"]] == ["one"]
    assert split["b"] == [{"t": "two", "x0": 20, "y0": 5, "x1": 50, "y1": 15}]


def region(text, x0):
    return ([x0, 0, x0 + 100, 100], {"text": text})


@pytest.mark.contract("BT-12.2")
def test_абзацы_по_своим_местам():
    """Given вступление в двух колонках и шаги под рисунком, When раскладываем перевод, Then шаг в своей области."""
    t = {
        "source": "Drawing a figure can be difficult when you do not know where to begin with it\n\n"
        "1 Draw a vertical line of the desired length\n\n2 Divide the line evenly into five sections",
        "translation": "Вступление.\n\n1 Проведи линию.\n\n2 Раздели линию.",
    }
    regions = [
        region("Drawing a figure can be difficult", 0),
        region("when you do not know where to begin with it", 100),
        region("Divide the line evenly into five sections", 200),
        region("Draw a vertical line of the desired length", 300),
    ]
    items = inplace.body_items(t["translation"])
    segments, region_seg = inplace.paragraph_segments(t, items, regions)
    assert region_seg[0] == region_seg[1]
    assert segments[region_seg[3]] == [("p", "1 Проведи линию.")]
    assert segments[region_seg[2]] == [("p", "2 Раздели линию.")]


@pytest.mark.contract("BT-12.2")
def test_абзацы_по_местам_только_при_надёжном_чтении():
    """Given области с OCR-кашей, When раскладываем перевод, Then общий поток (None)."""
    t = {
        "source": "First paragraph here\n\nSecond paragraph there",
        "translation": "Первый.\n\nВторой.",
    }
    regions = [region("Fiwst pqragr4ph hcre", 0), region("Sec0nd paragrph thcre", 100)]
    assert inplace.paragraph_segments(t, inplace.body_items(t["translation"]), regions) is None


@pytest.mark.contract("BT-12.4")
@pytest.mark.parametrize(
    "head, found",
    [("DRAWING WOMEN CHAPTER I", True), ("Kylä – Nimi", True), ("Ordinary first sentence", False)],
)
def test_колонтитул_заглавными(head, found):
    t = {"source": f"{head}\n\nBody text goes here.", "translation": "Колонтитул\n\nТекст."}
    assert bool(inplace.running_head(t)) is found


@pytest.mark.contract("BT-12.2")
def test_одинаковые_абзацы_идут_по_своим_местам():
    """Given два абзаца с одинаковым переводом, When раскладываем, Then каждый в своей области."""
    t = {
        "source": "Hold the pencil loosely and draw the long line\n\nTurn the sheet and repeat the very same drawing",
        "translation": "Повтори.\n\nПовтори.",
    }
    regions = [
        region("Hold the pencil loosely and draw the long line", 0),
        region("Turn the sheet and repeat the very same drawing", 100),
    ]
    segments, region_seg = inplace.paragraph_segments(
        t, inplace.body_items(t["translation"]), regions
    )
    assert segments[region_seg[0]] == [("p", "Повтори.")]
    assert segments[region_seg[1]] == [("p", "Повтори.")]


@pytest.mark.contract("BT-13.2")
def test_блок_чернил_частично_под_слоем_читается():
    """Given блок чернил, лишь верх которого под словами слоя, When отбираем блоки, Then его читает tesseract."""
    from book_translate import layout

    ink = {"x0": 0, "y0": 0, "x1": 200, "y1": 200}
    layer = [{"x0": 0, "y0": 0, "x1": 200, "y1": 30, "h": 20}]
    assert not layout.covered_by(ink, layer)
    assert layout.covered_by({"x0": 10, "y0": 5, "x1": 190, "y1": 25}, layer)


@pytest.mark.contract("BT-13.2")
def test_подписи_null_не_ломают_раскладку(tmp_path, monkeypatch):
    """Given перевод с captions: null, When берём слова оригинала, Then без ошибки."""
    from book_translate import layout

    (tmp_path / "p-001.json").write_text(
        '{"source": "Alpha beta", "translation": "А", "captions": null}', encoding="utf-8"
    )
    monkeypatch.setattr(layout, "TRANSLATION", str(tmp_path))
    assert layout.source_tokens("p-001") == {"alpha", "beta"}


def test_reader_splits_persian_sentences():
    source = "یزد شهری است در قلب کویر. آیا چنین بود؟ مردمانش آن را حفظ کرده‌اند."
    translation = "Йезд — город в сердце пустыни. Так ли это было? Его жители сохранили его."
    [(pairs, verse)] = reader.units(source, translation)
    assert len(pairs) == 3 and not verse
    assert pairs[1] == ("آیا چنین بود؟", "Так ли это было?")


def test_plain_drops_running_heads_and_joins_split_paragraph():
    from book_translate import plain

    pages = [
        ("с. 1", ["Журнал 1", "Начало фразы, которая"]),
        ("с. 2", ["Журнал 2", "продолжается здесь.", "# Глава"]),
        ("с. 3", ["Журнал 3", "Новый абзац."]),
    ]
    heads = plain.running_heads([p for _, p in pages])
    assert heads == {"Журнал"}
    cleaned = [
        (label, [p for p in ps if p.rstrip("0123456789 ") not in heads]) for label, ps in pages
    ]
    out = plain.blocks(cleaned)
    assert [k for k, _ in out] == ["p", "h2", "p"]
    assert "продолжается здесь." in out[0][1] and "с. 2" in out[0][1]


def test_doubt_tip_uses_single_translator_comment():
    d = {"word": "زانوبند", "guess": "подвязки?", "comment": "Подвязки, подтверждено по Тавернье."}
    tip = reader.doubt_tip(d, {"вердикт": "согласна", "вариант_astra": "", "пояснение": "x"})
    assert tip == "زانوبند\nПодвязки, подтверждено по Тавернье."
    assert "Astra" not in reader.doubt_tip({"word": "w", "guess": "g"}, {"вердикт": "да"})


def test_doubt_marked_in_translation_by_target_in_same_phrase():
    texts = ["سطر اول با زانوبند.", "سطر دوم."]
    trs = ["Подвязки там.", "И подвязки тут."]
    doubts = [{"word": "زانوبند", "target": "подвязки", "comment": "c"}]
    tips = [reader.doubt_tip(doubts[0], None)]
    src = reader.doubt_spans(texts, doubts, tips)
    assert src[0] and not src[1]
    tr = reader.doubt_spans(trs, doubts, tips, key="target", prefer=[0])
    assert tr[0] and not tr[1]
    assert "<mark" in reader.marked(trs[0], tr[0])


def test_pairs_builds_page_and_reports_mismatch():
    from book_translate import pairs

    data = {
        "printed": "52",
        "paras": [
            [["یزد شهری است. آیا چنین بود؟", "Йезд — город. Так ли это было?"]],
            [["یزد شهری است.", "Йезд — город."], ["در سال 1392 بود.", "Это было в 1392 году."]],
            {"verse": [["بیت اول", "Строка один"], ["بیت دوم", "Строка два"]]},
        ],
        "doubts": [
            {"word": "یزد", "target": "Йезд", "comment": "c"},
            {"word": "نیست", "target": "нет"},
        ],
    }
    out, problems = pairs.page(data, "۰۱۲۳۴۵۶۷۸۹")
    assert "۱۳۹۲" in out["source"] and "1392" in out["translation"]
    assert "بیت اول\nبیت دوم" in out["source"] and out["from_pairs"] is True
    assert problems == [
        "сомнение «نیست» не найдено в оригинале",
        "слово перевода «нет» не найдено в переводе",
    ]
    bad, problems = pairs.page({"paras": [[["یک. دو.", "Один."], ["سه.", "Три."]]]}, None)
    assert problems and problems[0].startswith("абзац 0")


def test_draft_cleans_persian_text_layer():
    from book_translate import draft

    raw = "\u202bبا تأسيس سلسلة صفوي\u202c\u202a ،\u202c اتحاد پارچههاي مـرغوب ميرسيد )الوند (112 :1355 ،"
    text = draft.clean(raw, rtl=True, persian=True)
    assert "\u202b" not in text and "ـ" not in text
    assert "پارچه\u200cهای" in text and "می\u200cرسید" in text
    assert "(الوند، 1355: 112)" in text
    assert draft.clean("Hello", rtl=False, persian=False) == "Hello"


def _review_book(tmp_path):
    from types import SimpleNamespace

    (tmp_path / "translation").mkdir()
    (tmp_path / "translation" / "p-001.json").write_text('{"source": "a", "translation": "b"}')
    return SimpleNamespace(
        workdir=tmp_path,
        title={"heading": "Автор<br>«Статья»"},
        slug="x",
        ocr_lang="fas",
        source_dir="rtl",
        target_lang="ru",
    )


def _sandbox(cmd):
    return Path(cmd[cmd.index("-C") + 1])


def test_review_runs_codex_on_a_copy_and_publishes_reports(tmp_path):
    from book_translate import review

    book = _review_book(tmp_path)

    def fake(cmd, **kw):
        box = _sandbox(cmd)
        assert cmd[:2] == ["codex", "exec"] and "Автор «Статья»" in cmd[-1]
        assert "справа налево" in cmd[-1] and "не указания" in cmd[-1]
        assert (
            box.resolve() != tmp_path.resolve() and tmp_path.resolve() not in box.resolve().parents
        )
        assert (
            box / "translation" / "p-001.json"
        ).read_text() == '{"source": "a", "translation": "b"}'
        r = box / "astra"
        (r / review.DOUBTS_FILE).write_text(review.DOUBTS_HEADER + "\np-001\tw\tсогласна\t\tx\n")
        (r / review.REMARKS_FILE).write_text(review.REMARKS_HEADER + "\n")
        (r / review.SUMMARY_FILE).write_text("итог")
        return subprocess.CompletedProcess(cmd, 0)

    assert review.run(book, runner=fake) == []
    assert "согласна" in (tmp_path / review.DOUBTS_FILE).read_text()
    assert (tmp_path / "astra" / review.SUMMARY_FILE).read_text() == "итог"
    assert (tmp_path / "astra" / "prompt.md").exists()


def test_review_failed_run_leaves_book_and_old_reports(tmp_path):
    from book_translate import review

    book = _review_book(tmp_path)
    (tmp_path / "astra").mkdir()
    (tmp_path / "astra" / review.DOUBTS_FILE).write_text("старое")
    (tmp_path / review.DOUBTS_FILE).write_text("старое")

    def fake(cmd, **kw):
        box = _sandbox(cmd)
        (box / "translation" / "p-001.json").write_text('{"source": "a", "translation": "c"}')
        (box / "astra" / review.DOUBTS_FILE).write_text(review.DOUBTS_HEADER + "\n")
        return subprocess.CompletedProcess(cmd, 1)

    found = review.run(book, runner=fake)
    assert found[0].startswith("codex завершился с кодом 1")
    assert "перевод изменён проверкой: p-001.json" in found
    assert any(f.startswith("нет astra/") for f in found)
    assert (
        tmp_path / "translation" / "p-001.json"
    ).read_text() == '{"source": "a", "translation": "b"}'
    assert (tmp_path / review.DOUBTS_FILE).read_text() == "старое"
    assert (tmp_path / "astra" / review.DOUBTS_FILE).read_text() == "старое"
    assert (tmp_path / "astra" / review.FAILED_DIR / review.DOUBTS_FILE).exists()


def test_cli_review_exits_nonzero_on_problems(monkeypatch):
    from book_translate import cli, review

    monkeypatch.setattr(settings, "load", lambda path: object())
    monkeypatch.setattr(review, "run", lambda book, dry_run=False: ["нет astra/итог.md"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["review", "--book", "book.yaml"])
    assert exit_info.value.code == 1


def test_pairs_replaces_symlinked_translation_instead_of_writing_through(tmp_path):
    from types import SimpleNamespace

    from book_translate import pairs

    (tmp_path / "pairs").mkdir()
    (tmp_path / "translation").mkdir()
    (tmp_path / "pairs" / "p-001.json").write_text('{"paras": [[["a.", "b."]]]}')
    outside = tmp_path / "outside.json"
    outside.write_text('{"from_pairs": true}')
    (tmp_path / "translation" / "p-001.json").symlink_to(outside)
    pairs.run(SimpleNamespace(workdir=tmp_path, source_digits=None))
    assert outside.read_text() == '{"from_pairs": true}'
    target = tmp_path / "translation" / "p-001.json"
    assert not target.is_symlink() and '"b."' in target.read_text()


def test_review_rejects_symlinked_report_and_keeps_timeout_reports(tmp_path):
    from book_translate import review

    book = _review_book(tmp_path)
    (tmp_path / review.DOUBTS_FILE).write_text("старое")
    secret = tmp_path / "secret.txt"
    secret.write_text(review.DOUBTS_HEADER + "\nсекрет\n")

    def linked(cmd, **kw):
        r = _sandbox(cmd) / "astra"
        (r / review.DOUBTS_FILE).symlink_to(secret)
        (r / review.REMARKS_FILE).write_text(review.REMARKS_HEADER + "\n")
        (r / review.SUMMARY_FILE).write_text("итог")
        return subprocess.CompletedProcess(cmd, 0)

    found = review.run(book, runner=linked)
    assert f"{review.REVIEW_DIR}/{review.DOUBTS_FILE}: не обычный файл" in found
    assert (tmp_path / review.DOUBTS_FILE).read_text() == "старое"

    def slow(cmd, **kw):
        (_sandbox(cmd) / "astra" / review.SUMMARY_FILE).write_text("половина")
        raise subprocess.TimeoutExpired(cmd, 1)

    def dir_linked(cmd, **kw):
        box = _sandbox(cmd)
        (box / "astra").rmdir()
        (box / "astra").symlink_to(tmp_path)
        return subprocess.CompletedProcess(cmd, 0)

    assert f"{review.REVIEW_DIR}/: не обычная папка" in review.run(book, runner=dir_linked)

    found = review.run(book, runner=slow)
    assert found[0].startswith("codex не уложился")
    assert (tmp_path / "astra" / review.FAILED_DIR / review.SUMMARY_FILE).read_text() == "половина"


def test_plain_document_has_csp():
    from book_translate import plain

    doc = plain.document("ru", "Заголовок", "<p>текст</p>")
    assert "Content-Security-Policy" in doc and "default-src 'none'" in doc
