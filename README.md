# Quizz generation

Two ways to build a Buzzers `playlist-bundle` quizz (a folder with
`manifest.json` + optional `media/`):

1. **`html_to_quizz.py`** — automated converter for **Culture Quizz** pages
   (`culturequizz.com`). Use this whenever the source is a Culture Quizz quiz.
2. **Manual generation** — for any other source, follow
   [`GENERATE_QUIZZ.md`](GENERATE_QUIZZ.md) (the format spec) by hand.

---

## html_to_quizz.py

Converts a Culture Quizz page (URL or saved `.html`) into a quizz folder.
QCM mode, 4 choices per question, the correct answer placed in a **random**
`g`/`y`/`b`/`r` slot. Questions that don't have exactly 4 choices are skipped.
Question images are downloaded into `media/image/`; explanation text goes into
`adminHints.extraNotes`.

### Usage

```bash
python3 html_to_quizz.py <url-or-file.html> [options]
```

| Argument / option | Effect |
|-------------------|--------|
| `input` (positional) | Quizz **URL** (fetched over HTTP) or a local `.html` file. |
| `--out <folder>` | Output folder. Default: `./output/buzzers-playlist-<slug>` (the `output/` folder is git-ignored). |
| `--name "<text>"` | Quizz display name (`playlist.name`). Default: extracted from the page `<title>`. Also drives the default folder slug. |
| `--max N` | Keep only the first N valid questions. Default `0` = all. |
| `--no-images` | Don't download images (keeps no `media`). |
| `--zip` | Also produce `<out>.zip` containing the folder's **contents** at the archive root (`manifest.json`, `media/…`), not the folder itself. |

### Examples

```bash
# From a URL, all questions, images downloaded
python3 html_to_quizz.py "https://www.culturequizz.com/quiz/quiz-culture-generale-difficile-29/"

# First 10 questions, custom name, zipped for upload
python3 html_to_quizz.py "https://www.culturequizz.com/quiz/quiz-geographie-du-monde-10/" \
    --name "Géo du monde" --max 10 --zip

# From a saved HTML file, no images
python3 html_to_quizz.py html_quizz/culture_g_hard_1.html --out my-quizz --no-images
```

### Output

```
output/buzzers-playlist-<slug>/   # or whatever --out points to
├── manifest.json
└── media/image/*.jpg             # only if the quizz has question images
output/buzzers-playlist-<slug>.zip # only with --zip
```

The default `output/` folder is git-ignored (see `.gitignore`).

The script prints a summary, e.g.
`OK: 15 questions, 10 images, 1 ignored (not 4 choices) -> <out>/manifest.json`.

---

## Notes for Claude Code

- **Always prefer `html_to_quizz.py`** when the source is a `culturequizz.com`
  page — don't hand-write the manifest. Pass the URL directly as `input`; no
  need to download the HTML first.
- The script **only** understands Culture Quizz markup. If it exits with
  `No questions parsed`, the page uses a different structure → fall back to
  manual generation per [`GENERATE_QUIZZ.md`](GENERATE_QUIZZ.md).
- Correct-answer slots are **randomized** (non-deterministic): re-running on the
  same quizz reshuffles positions. There is no seed option.
- After generating, sanity-check the result: `playlist.items` must match
  `questions[].id` in order, each question has 4 `g/y/b/r` choices, and every
  local `media.src` resolves to a file on disk. The script enforces these, but
  verify if you edit the manifest afterwards.
- No third-party dependencies — standard-library Python 3 only.
