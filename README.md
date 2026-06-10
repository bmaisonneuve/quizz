# Quizz generation

Two ways to build a Buzzers `playlist-bundle` quizz (a folder with
`manifest.json` + optional `media/`):

1. **`html_to_quizz.py`** — automated converter for **Culture Quizz** pages
   (`culturequizz.com`). Use this whenever the source is a Culture Quizz quiz.
2. **Manual generation** — for any other source, follow
   [`GENERATE_QUIZZ.md`](GENERATE_QUIZZ.md) (the format spec) by hand.

---

## html_to_quizz.py

> **This script is meant to be run by Claude Code, not as a fully automated
> one-shot tool.** It does the mechanical work (parsing, image download, random
> answer placement, manifest assembly), but when a source question doesn't have
> exactly 4 choices the script cannot invent answers — it leaves placeholders
> and reports them, and **Claude must then decide, per question, whether to
> fill the missing answers logically or remove the question.** See
> [Handling incomplete questions](#handling-incomplete-questions).

Converts a Culture Quizz page (URL or saved `.html`) into a quizz folder.
QCM mode, 4 choices per question, the correct answer placed in a **random**
`g`/`y`/`b`/`r` slot. Question images are downloaded into `media/image/`;
explanation text goes into `adminHints.extraNotes`. Questions with 2 or 3
choices are **kept** with `TODO` placeholders for Claude to resolve (questions
with fewer than 2 choices are dropped as malformed).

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
`OK: 15 questions, 14 images -> <out>/manifest.json`, followed by an
incomplete-questions report if any (see below).

---

## Handling incomplete questions

Buzzers QCM requires **exactly 4 choices** (slots `g`/`y`/`b`/`r`). Some Culture
Quizz questions are True/False (2 choices) or have 3 choices. The script does
**not** guess answers for these. Instead it:

1. Keeps the question, places its real choices in random slots, and fills each
   missing slot with the text `"TODO: à compléter"`.
2. Prints a report listing every incomplete question — its prompt, how many
   choices are missing, and the 4 slots (the correct one marked `*`, the gaps
   marked `<- TODO`).
3. **Skips `--zip`** while any `TODO` remains, so an incomplete quizz is never
   packaged.

**Claude then decides, question by question**, between two options:

- **Fill** — replace each `"TODO: à compléter"` in `manifest.json` with a
  plausible *wrong* answer that fits the question (e.g. for a True/False, add
  nuanced variants; for a road-sign question, add another real sign meaning).
  Keep the real answers and `correctChoiceId` untouched.
- **Remove** — if no sensible 4-choice version exists, delete the whole question
  object from `questions[]` **and** its id from `playlist.items` (the two must
  stay in sync).

Pick per question based on whether good distractors exist — fill when they do,
remove when the question only makes sense as True/False. After resolving every
`TODO`, validate (see the checklist below) and only then produce the `.zip`
(re-run with `--zip`, or zip the folder's contents manually).

---

## Notes for Claude Code

- **Always prefer `html_to_quizz.py`** when the source is a `culturequizz.com`
  page — don't hand-write the manifest. Pass the URL directly as `input`; no
  need to download the HTML first.
- **Run the script, then read its incomplete-questions report.** If it lists any
  `TODO` questions, resolve every one (fill or remove — see
  [Handling incomplete questions](#handling-incomplete-questions)) before
  considering the quizz done. Don't leave `"TODO: à compléter"` in a manifest.
- The script **only** understands Culture Quizz markup. If it exits with
  `No questions parsed`, the page uses a different structure → fall back to
  manual generation per [`GENERATE_QUIZZ.md`](GENERATE_QUIZZ.md).
- Correct-answer slots are **randomized** (non-deterministic): re-running on the
  same quizz reshuffles positions. There is no seed option.
- After generating **and after resolving TODOs**, sanity-check the result:
  no `"TODO: à compléter"` remains, `playlist.items` matches `questions[].id`
  in order, each question has 4 `g/y/b/r` choices, and every local `media.src`
  resolves to a file on disk.
- No third-party dependencies — standard-library Python 3 only.
