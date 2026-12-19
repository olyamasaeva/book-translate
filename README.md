<p align="center"><b>English</b> · <a href="README.ru.md">Русский</a></p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-dark.png">
    <img src="docs/img/banner-light.png" alt="book-translate: books and manuals, translated right on the page" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/olyamasaeva/book-translate/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/olyamasaeva/book-translate/tests.yml?branch=main&style=flat-square&logo=github&logoColor=white&label=tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-e0679a?style=flat-square" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-e0679a?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Claude%20Code-skill-e0679a?style=flat-square&logo=claude&logoColor=white" alt="Claude Code skill">
</p>

<p align="center"><a href="SKILL.md"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/btn-skill-dark.png"><img src="docs/img/btn-skill-light.png" height="34" alt="SKILL.md" /></picture></a>&nbsp;<a href="#quick-start"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/btn-start-dark.png"><img src="docs/img/btn-start-light.png" height="34" alt="Quick start" /></picture></a>&nbsp;<a href="#manual"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/btn-manual-dark.png"><img src="docs/img/btn-manual-light.png" height="34" alt="The manual" /></picture></a></p>

> [!NOTE]
> **The text is read from the page image, and the translation goes back onto the page without covering a single photo.** Works on any printed page you can scan or photograph: a book, the manual that came with a device, a leaflet from the box, an assembly or wiring diagram. Built on a 222-page Finnish book about folk costume with sewing patterns and a chapter of Finnish and Karelian wedding songs, both translated into Russian.

<h3 align="center">The book or the manual exists only on paper. Read it in your language anyway.</h3>

<p align="center"><b>book-translate</b> is a Claude Code skill and a command-line tool for printed pages that exist only as scans or phone photos:<br>books, instruction manuals, leaflets that came with a device, wiring and assembly diagrams.<br>Claude reads the page images and translates them; the tool lays the translation back onto the original pages.</p>

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#why">Why</a> · <a href="#what-you-get">What you get</a> · <a href="#not-yet">What it doesn't do yet</a> · <a href="#faq">Questions</a> · <a href="#manual">The manual</a></p>

<a id="quick-start"></a>

## 🚀 Running in two minutes

```bash
git clone https://github.com/olyamasaeva/book-translate ~/.claude/skills/book-translate
cd ~/.claude/skills/book-translate && uv sync
```

Then ask Claude Code, for example:

- "Translate book.pdf from German into English, keep the photos"
- "Make a bilingual PDF of this scanned chapter"
- "Here are phone photos of the manual for my German coffee machine, translate it into English right on the pages"
- "Переведи эту книгу с финского на русский прямо на странице"

or call the skill directly: `/book-translate`. The workflow Claude follows is in
[SKILL.md](SKILL.md). System dependencies are listed under [Usage without Claude Code](#cli).

<a id="why"></a>

## 💡 How it differs from existing PDF translators

Tools such as PDFMathTranslate and BabelDOC work best on PDFs that already have a text
layer, and they place the translation on a white background. This project targets a
different case:

- The text is read from the page image. OCR is used only to find where each text block
  sits, never as the source of the translation.
- A translation box never lands on a photo, including light colour photos such as silk or
  embroidery.
- On sewing patterns the boxes are transparent. The original letters are erased from the
  scan, and grid lines and long strokes are kept.
- A one-line caption on a skewed scan gets a rotated box at the same angle.
- Footnotes are split one per line ("number — text"), and quotes and songs spanning
  several stanzas are recognised as one block.
- The `check` step reads the final layout from Chrome and counts the defects: boxes on
  photos, overlapping boxes, empty boxes, text shrunk below 75%, text that did not fit,
  and confidently recognised words of the original that are still visible. The visible-word
  count comes from the OCR of the scan, so it works the same for any source language.

<a id="what-you-get"></a>

## 📚 Scans or photos in, PDFs and a reader out

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/shot-hero-dark.png"><img src="docs/img/shot-hero-light.png" width="100%" alt="A page of a 1903 Finnish photo album: the scan, and the same page with the caption translated into English in place" /></picture>

| | |
|---|---|
| 📄 **In-place PDF** | The original text on each page is replaced with the translation in the same layout. |
| 📖 **Bilingual PDF** | The page scan on the left, the translation on the right. |
| 🔦 **Reader** | One offline HTML file, original and translation side by side; hovering a sentence highlights its counterpart. |
| 📝 **Plain PDF** | The translation alone as running text: running heads dropped, paragraphs split by a page break joined, original page numbers as small marks, translator's notes at the end. |
| ❓ **Doubts** | Words the translator was unsure about are underlined in both columns of the reader and carry one translator's note: the guess, the second opinion and the sources checked. |
| 🔎 **Review** | A second model (Codex CLI) checks the translation against the original and writes doubts and remarks into tables; the translation itself is not touched. |
| ✅ **Check** | Counts boxes on photos, overlaps, shrunk or overflowing text and original words still visible. |
| 🗜️ **Compress** | Downsamples scans to 150 dpi for sending. |

<details>
<summary><b>See the reader and the bilingual PDF</b></summary>

<table>
<tr>
<td width="50%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/shot-reader-dark.png"><img src="docs/img/shot-reader-light.png" width="100%" alt="The reader: Finnish original on the left, English translation on the right, one sentence pair highlighted" /></picture><br><b>Reader</b> · <sub>Hover a sentence and its pair lights up.</sub></td>
<td width="50%" valign="top"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/img/shot-bilingual-dark.png"><img src="docs/img/shot-bilingual-light.png" width="100%" alt="A page of the bilingual PDF: the scan on the left, the English translation on the right" /></picture><br><b>Bilingual PDF</b> · <sub>Scan left, translation right.</sub></td>
</tr>
</table>

</details>

<sub>The pictures show a five-page Finnish → English demo built with this tool from <i>Suomi-albumi: kuvia tuhatjärvien maasta</i> (Hancock, Michigan, 1903), a public-domain album from the <a href="https://archive.org/details/suomialbumikuvia00unse">Internet Archive</a>. The reader's legend is in Russian in this build.</sub>

<a id="not-yet"></a>

## 🧭 What it doesn't do yet

- **Right-to-left scripts** work in the reader, the bilingual and the plain PDF
  (`source_dir: rtl`, tested on a 16-page Persian journal article). The in-place PDF is not
  usable for them yet: the original stays visible and running heads land in the wrong
  boxes. Spreads and columns are always ordered left to right. Vertical scripts are not
  supported.
- **Scripts without spaces** between words (Chinese, Japanese, Thai) cannot be shortened
  word by word: the fitting script splits text on spaces. Manuals in Chinese, Japanese or
  Korean have not been tested yet; if you try one, please open an issue with the result.
- **Caches don't know their inputs.** The OCR and layout caches do not record which scan,
  language or settings they were made with. Delete `layout/` after replacing scans or
  changing `ocr_lang`.
- **One book per process.** Module state is set per book with `configure()`.
- **Verse inside prose.** Wide word spacing and loose leading of old books are measured on
  each page, but a page where a centred verse quote sits inside prose is still laid out
  poorly. Typeset such pages from scratch with `retypeset_ranges`.
- **Hand-lettered labels** on drawings are often misread both by the PDF text layer and by
  Tesseract, and some of them stay untranslated.
- **The CLI does not translate.** Pages are translated by Claude through the skill, by
  another model or by a person.

<a id="faq"></a>

## ❓ Questions people ask first

**How do I translate a scanned PDF that has no text layer?**
Split it into page images with `book-translate pages`, translate each page from the image
(Claude does this when you use the skill), then build the PDFs. OCR is used only to locate
text on the page, so a poor scan does not spoil the translation.

**Can I keep the original layout and photos?**
Yes, this is what the in-place PDF is for. Translation boxes never cover photos or
drawings; on sewing patterns and grids the boxes are transparent and the grid lines stay.
If the translation is longer than the original, boxes grow into the white margins first.

**Does it work for a device manual or a diagram, not a book?**
Yes, the pipeline does not care what the pages are. Take phone photos of the pages, set
`spreads: never` and ask Claude to translate them. Labels and callouts on a diagram are
translated in place like photo captions, and the drawing stays visible. Dense schematics
with dozens of tiny labels have not been tested yet.

**Which languages are supported?**
Any source language that Tesseract can read for layout, into any left-to-right target
language. Right-to-left originals (Persian, Arabic, Hebrew) get the reader, the bilingual
and the plain PDF, not the in-place PDF yet. Translated so far: whole books Finnish →
Russian and Finnish with Karelian → Russian, a Persian journal article → Russian. The
pictures above are a five-page Finnish → English demo.

**Do I need an API key?**
No. With Claude Code the translation happens in your Claude Code session. The CLI runs
offline.

**Can I publish the translation?**
Translating a manual for your own use is fine. Publishing needs the rights: the book is in the public domain, it is your own text, or the
author agreed. Scans and translations are never committed to this repository.

<a id="manual"></a>

## 📖 The manual

### Pipeline

```
book.pdf ──pages──► pages/p-NNN[a|b].jpg
                         │
           translation by reading the page images
           (a multimodal model or a human)
                         ▼
   (or sentence pairs: pairs/p-NNN.json ──pairs──► translation/,
    with a draft of the original from the text layer: draft)
                         ▼
               translation/p-NNN.json ──bilingual──► bilingual PDF
                         │ ├──reader──► HTML reader
                         │ ├──plain───► plain-text PDF
                         │ └──review──► second opinion in astra/
                         │
       layout (text blocks, ink and photo masks, OCR per block)
                         ▼
               layout/blocks, layout/rotated ──inplace──► in-place PDF
                                                              │
                                                     check ◄──┘
```

<a id="cli"></a>

### Usage without Claude Code

The CLI does not call any translation service. The page translations can come from Claude
(see [SKILL.md](SKILL.md)), from another model or from a person; the tool only needs one
JSON file per page.

```bash
uv sync
cp conf/book.example.yaml data/<book>/book.yaml       # then edit it
uv run book-translate pages     --book data/<book>/book.yaml book.pdf
uv run book-translate draft     --book data/<book>/book.yaml book.pdf   # optional: original text from the PDF text layer → draft/
# translate the pages into data/<book>/translation/ (see below)
uv run book-translate pairs     --book data/<book>/book.yaml [--force]  # if you translated sentence by sentence into pairs/
uv run book-translate bilingual --book data/<book>/book.yaml [--force]
nice -n 19 uv run book-translate layout --book data/<book>/book.yaml --jobs 2
uv run book-translate inplace   --book data/<book>/book.yaml [--pages p-023a,p-041b --out sub.pdf] [--force]
uv run book-translate check     --book data/<book>/book.yaml
uv run book-translate reader    --book data/<book>/book.yaml [--force]   # offline HTML: original and translation side by side, hover highlights pairs
uv run book-translate plain     --book data/<book>/book.yaml [--out t.pdf] [--force]   # the translation alone, as running text
uv run book-translate review    --book data/<book>/book.yaml [--dry-run]  # second opinion by Codex CLI; --dry-run only writes the prompt
uv run book-translate compress  finished.pdf          # downsample scans to 150 dpi → finished-compressed.pdf
```

`pages` splits two-page spreads into `a` (left) and `b` (right) halves. If the PDF has a
text layer, it also saves every word with its box to `layout/pdftext/`, and `layout` takes
line positions from there instead of guessing them from ink. Translate the pages before
`layout`: words of the layer that do not occur in the original text are treated as OCR
noise, and such spots (hand-lettered labels, for example) are read by Tesseract as usual.
`layout` is slow, a few seconds per page, and caches its
results in `layout/`. Use `inplace --pages` to rebuild only the pages you are fixing.
An existing PDF is never overwritten unless you pass `--force`. The HTML that Chrome
prints is kept in `<workdir>/build/`, and `check` reads it from there.

System dependencies: poppler (`pdftoppm`, `pdftotext`), Tesseract 5 with the source
language installed, Chrome or Chromium, and Ghostscript. Chrome is looked up under the
usual names and install paths on Linux, macOS and Windows. Tesseract is taken from
`PATH` unless the config points elsewhere. If a program is missing or fails, the command
stops with its name and error output instead of producing an empty result.

### Book config

Everything specific to a book lives in `book.yaml`. Relative paths are resolved from the
file's own directory. The book's language has to be set explicitly, and the config will
not load without it:

| Field | Meaning |
|---|---|
| `ocr_lang` | Tesseract language code of the original (`eng`, `deu`, `rus`, …) |
| `source_lower`, `source_upper` | alphabet of the original, used to recognise its words on the scan |
| `target_letters` | alphabet of the translation |
| `target_lang` | language of the translation, used as the documents' `lang` |
| `notes_headings` | heading of the footnotes block in the translation |
| `page_width_mm`, `page_height_mm` | page size; the height defaults to the median aspect ratio of the scans |
| `spreads` | `auto` (split images wider than 1.1× their height), `always` or `never` |
| `quote_open`, `quote_close` | quotation marks of both languages |
| `attribution_source`, `attribution_target` | words that introduce a quote's attribution ("Riddle", "Song") |
| `source_names` | author names in footnotes and their spelling in the target language |
| `service_words`, `credit_words` | units and photo-credit words of the original |
| `retypeset_kinds`, `retypeset_ranges` | pages to typeset from scratch, such as the contents, glossaries and tables |
| `labels` | words printed in the PDFs ("p.", "not translated yet", page kinds); English by default |
| `editorial_patterns` | regexes removed from the translation, e.g. translator's markers like "[summary]" |
| `note_boilerplate` | fragments that drop service sentences from translator's notes |
| `source_dir` | `ltr` (default) or `rtl`: direction of the original script in the reader |
| `source_digits` | ten digits of the original script (`۰۱۲۳۴۵۶۷۸۹`); `pairs` puts them back into the source text |
| `output` | file names of the results: `bilingual`, `inplace`, `reader`, `plain` |
| `title` | title page of the bilingual PDF, as HTML |
| `tesseract`, `chrome` | which programs to run |

See `conf/book.example.yaml`.

### Page translation format

One JSON file per page:

```json
{"page": "p-007a",
 "printed": "12",
 "kind": "text | photo | pattern | mixed | blank | cover | toc",
 "source": "original text, paragraphs separated by a blank line",
 "translation": "translation with the same paragraph structure",
 "captions": [{"source": "caption as printed", "translation": "translated caption"}],
 "notes": "translator's notes"}
```

The field names are the same for any language pair. Files that use the older keys
`fi`/`ru` are read too. The full rules for translators (columns, headings, quotes,
footnotes, labels on patterns) are in `docs/translation-instruction.md`.

For texts that are read side by side (articles, sources, scripts with no capital letters
to split sentences on), write the page as sentence pairs in `pairs/p-NNN.json` and build
`translation/` with `pairs`:

```json
{"printed": "54", "kind": "text",
 "paras": [[["sentence", "its translation"], ["sentence", "its translation"]],
           {"verse": [["line", "translated line"]]}],
 "captions": [], "notes": "",
 "doubts": [{"word": "word of the original", "target": "word of the translation",
             "comment": "one translator's note: guess, second opinion, sources"}]}
```

`pairs` reports a paragraph whose original or translation splits into a different number
of sentences than the pairs, and a doubt whose `word` or `target` is not in the text. It
does not overwrite a translation that was not built from pairs unless you pass `--force`.

### Fitting a longer translation

A translation is often longer than the original. Boxes grow into white margins first,
text is shrunk only when there is no free space left, and text that still does not fit
is reported by `check`.

### Security

Translations and OCR output are treated as untrusted text:

- Every insertion into the generated HTML is escaped, including in the fitting script
  that runs in the browser.
- Each document carries a Content Security Policy. Only the fitting script runs,
  allowed by its hash. Images are allowed only as `data:` URLs, and network and file
  access are blocked. An event handler that ends up in a translation does not execute.
- Chrome runs with its sandbox enabled and a fresh profile for every invocation.
- Build files are written atomically inside the book's directory, not in a shared
  temp path.
- Page ids (`p-012a`) and the book slug are validated, so they cannot become paths.

`review` hands the translation to Codex CLI. Codex can write only to a temporary copy of the
translation and the page images, but it can read any file your user account can read, and
text inside the book could try to steer it. Run `review` only on texts from sources you
trust, and don't run it in an account that holds secrets you would not show to the model.

The book config is trusted, like a script. It names the programs that get executed
(`chrome`, `tesseract`) and where PDFs are written, and its `title` is HTML. Read a
config from someone else before running it.

### Repository layout

| What | Where |
|---|---|
| Code | `book_translate/`: `pages`, `draft`, `pairs`, `layout`, `bilingual`, `inplace`, `check`, `reader`, `plain`, `review`, `compress`; CLI in `cli.py` |
| Dictionaries | `dictionaries/karelian/`: check translation doubts against the VepKar dictionary (Karelian, Veps) and find parallel lines in the SKVR folk-poetry corpus |
| Example config | `conf/book.example.yaml` |
| Books | `data/<book>/`, ignored by git. Book scans and texts are copyrighted and never go into the repository |
| Contract | `SPEC.md`, items `BT-N`, each pinned by a test in `tests/` |
| Docs | `docs/`, built with `mkdocs` (`uv run --extra docs mkdocs serve`); the guide and the translator instructions are in Russian |

### Development

```bash
uv sync
uv run pre-commit install
uv run pytest
```

The tests need neither a network nor Chrome nor a book. CI runs them on every push.

### License

MIT — see [LICENSE](LICENSE).
