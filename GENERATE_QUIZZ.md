# How to Generate a Quizz

This guide tells Claude how to create a new quizz: a folder containing a
`manifest.json` file plus (optionally) a `media/` folder holding the question
media (images, audio, etc.). The format is the "playlist-bundle" used by the
Buzzers app.

Media can either be a **local file** stored under `media/` (referenced by a
relative path) or a **remote URL** (e.g. a YouTube link), depending on the media
type — see [§2c. Media: local files vs remote URLs](#2c-media-local-files-vs-remote-urls).

There are two question **modes**, which share the same overall bundle structure
but differ in the `content` of each question:

- **`SPEED`** — players see the media and race to give a free-text answer.
  Reference example: [buzzers-playlist-Star-jeux-de-mots/](buzzers-playlist-Star-jeux-de-mots/)
- **`QCM`** (multiple choice / GCM) — players pick one of several proposed
  answers. Reference example:
  [buzzers-playlist-Lyon-google-map-dur/](buzzers-playlist-Lyon-google-map-dur/)

---

## 1. Folder structure

Create one folder per quizz. The folder name should be a slug describing the
quizz (kebab-case, no spaces), e.g. `buzzers-playlist-Star-jeux-de-mots`.

```
<quizz-folder>/
├── manifest.json
└── media/
    └── image/
        ├── <media-file-1>.jpg
        ├── <media-file-2>.png
        └── ...
```

- **Local media** goes under `media/`, grouped by type in a subfolder
  (`media/image/` for images, `media/audio/` for audio, `media/video/` for
  video).
- Media filenames in the example are prefixed with a numeric id/timestamp:
  `1779121152046-Smiley-Cyrus.jpg`. This prefix is **not required** for a
  hand-authored quizz — any unique, descriptive filename works. What matters is
  that the `src` path in `manifest.json` matches the actual file on disk.
- Paths in `manifest.json` are **relative to the quizz folder** and use forward
  slashes: `media/image/Smiley-Cyrus.jpg`.
- **Remote media** (e.g. a blind-test audio question pointing at a YouTube link)
  uses a full URL as `src` and is **not** stored under `media/`. The `media/`
  folder can be omitted entirely if every question uses remote media. See
  [§2c](#2c-media-local-files-vs-remote-urls).

---

## 2. `manifest.json` structure

The manifest has three top-level parts: bundle metadata, a `playlist` object,
and a `questions` array.

```json
{
  "version": 1,
  "type": "playlist-bundle",
  "exportedAt": "2026-05-18T16:24:48.143Z",
  "playlist": {
    "id": "<uuid>",
    "name": "Star jeux de mots",
    "description": "Des stars et des jeux de mots...",
    "mode": "SPEED",
    "rules": {
      "points": 100
    },
    "items": [
      "<question-uuid-1>",
      "<question-uuid-2>"
    ]
  },
  "questions": [ /* see below */ ]
}
```

### Top-level fields

| Field        | Value                                                              |
|--------------|--------------------------------------------------------------------|
| `version`    | Always `1`.                                                        |
| `type`       | Always `"playlist-bundle"`.                                        |
| `exportedAt` | ISO-8601 UTC timestamp of when the bundle was created.            |
| `playlist`   | The playlist definition (see below).                              |
| `questions`  | Array of question objects (see below).                            |

### `playlist` object

| Field         | Value                                                             |
|---------------|------------------------------------------------------------------|
| `id`          | A UUID v4 for the playlist.                                       |
| `name`        | Display name of the quizz.                                        |
| `description` | A sentence or two describing the quizz and any answer rules.      |
| `emoji`       | *(optional)* A single emoji shown next to the playlist, e.g. `"🌍"`. |
| `mode`        | Game mode: `"SPEED"` or `"QCM"`. Usually matches each question's mode. |
| `rules`       | Object; `points` is the points awarded per question (e.g. `100`).|
| `items`       | Ordered array of question UUIDs. **Must match** the `id` of each entry in `questions`, in play order. |

### `questions` array — common fields

Every question, regardless of mode, has these fields:

| Field          | Value                                                        |
|----------------|--------------------------------------------------------------|
| `id`           | UUID v4. **Must also appear** in `playlist.items`.           |
| `mode`         | `"SPEED"` or `"QCM"` (matches playlist mode).                |
| `difficulty`   | `"EASY"`, `"MEDIUM"`, or `"HARD"`.                           |
| `tags`         | Array of strings (can be empty `[]`).                       |
| `content`      | Mode-specific content object (see below).                   |

The `content` object always has a `prompt`, a `sequence`, some media, and an
optional `adminHints`. What differs between modes is how the answer is captured.

### `content.sequence`

`sequence` controls the order in which the prompt and media are revealed. It is
**independent of the mode** — any mode can use any of these values:

| Value           | Meaning                                              |
|-----------------|------------------------------------------------------|
| `SIMULTANEOUS`  | Prompt and media are shown at the same time.         |
| `PROMPT_FIRST`  | The prompt is shown first, then the media.           |
| `MEDIA_FIRST`   | The media is shown first, then the prompt (and, for QCM, the choices). |

The examples happen to use `SIMULTANEOUS` for the SPEED quizz and `MEDIA_FIRST`
for the QCM quizz, but you can pick whichever fits the question.

---

## 2a. SPEED mode questions

Players see the media and type/shout a free-text answer.

```json
{
  "id": "72eff39c-1994-4a9f-8c17-891f82fa335e",
  "mode": "SPEED",
  "difficulty": "MEDIUM",
  "tags": [],
  "content": {
    "prompt": "Qui est-ce ?",
    "sequence": "SIMULTANEOUS",
    "media": {
      "type": "IMAGE",
      "src": "media/image/1779121152046-Smiley-Cyrus.jpg"
    },
    "adminHints": {
      "correctAnswerText": "Smiley-Cyrus"
    }
  }
}
```

| Field                                  | Value                                              |
|----------------------------------------|----------------------------------------------------|
| `content.prompt`                       | Question text shown to players.                    |
| `content.sequence`                     | `SIMULTANEOUS`, `PROMPT_FIRST`, or `MEDIA_FIRST` (see above). Examples use `SIMULTANEOUS`. |
| `content.media.type`                   | `"IMAGE"` (or `"AUDIO"` / `"VIDEO"`).              |
| `content.media.src`                    | Relative path to the media file.                  |
| `content.adminHints.correctAnswerText` | The expected correct answer (host-only).          |

---

## 2b. QCM mode questions (multiple choice / GCM)

Players pick one answer from a list of `choices`.

```json
{
  "id": "c868825d-4907-46aa-80dc-810e8cc55e64",
  "mode": "QCM",
  "difficulty": "MEDIUM",
  "tags": [],
  "content": {
    "prompt": "C'est où ?",
    "sequence": "MEDIA_FIRST",
    "choices": [
      { "id": "g", "text": "Monplaisir" },
      { "id": "y", "text": "Brotteaux" },
      { "id": "b", "text": "Gillotière" },
      { "id": "r", "text": "Gratte ciel" }
    ],
    "correctChoiceId": "r",
    "media": {
      "type": "IMAGE",
      "src": "media/image/1777193850393-Bieristan.png"
    },
    "adminHints": {
      "extraNotes": "Devant le bieristan !"
    }
  }
}
```

| Field                            | Value                                                        |
|----------------------------------|--------------------------------------------------------------|
| `content.prompt`                 | Question text shown to players.                             |
| `content.sequence`               | `SIMULTANEOUS`, `PROMPT_FIRST`, or `MEDIA_FIRST` (see above). Examples use `MEDIA_FIRST`. |
| `content.choices`                | Array of **exactly 4** choice objects, each `{ "id": <slot>, "text": <label> }`. |
| `content.choices[].id`           | **Must** be the four color ids: `"g"` (green), `"y"` (yellow), `"b"` (blue), `"r"` (red) — one each. These are fixed UI button slots, not arbitrary. |
| `content.choices[].text`         | The label shown for that choice.                            |
| `content.correctChoiceId`        | The `id` of the correct choice. **Place the correct answer in a random slot** — vary it across questions, don't always use the same color (see below). |
| `content.media`                  | *(optional)* Image shown with the question (see below).     |
| `content.answerMedia`            | *(optional)* Image shown when the answer is revealed (see below). |
| `content.adminHints.extraNotes`  | *(optional)* Free-text note for the host (trivia, context). |

### `media` vs `answerMedia` in QCM

Both are optional and independent — a question can have `media`, `answerMedia`,
**both**, or neither:

- **`media`** — shown to players *as part of the question*, while they choose.
- **`answerMedia`** — shown only when the **answer is revealed**, not while
  players are choosing. Use this when the image itself would give away the
  answer too easily (or as an extra image shown after the reveal).

Both objects have the same shape: `{ "type": "IMAGE", "src": "media/image/..." }`.
`answerMedia` works with any `sequence` value (e.g. it appears on a
`SIMULTANEOUS` question that has no `media` of its own).

### Choices and `adminHints` notes

- A QCM question always has **exactly 4 choices**, and their ids **must** be
  `g`, `y`, `b`, `r` (one of each) — these map to fixed colored buttons.
- **Randomize the position of the correct answer.** When generating a quizz,
  assign the correct option to a randomly chosen slot for each question so the
  answer isn't always the same color. Across a whole quizz, spread the correct
  answers roughly evenly over `g`/`y`/`b`/`r` rather than clustering on one id.
- `adminHints` is **optional** in QCM — some questions omit it entirely. When
  present it uses `extraNotes` (not `correctAnswerText`).

---

## 2c. Media: local files vs remote URLs

The `media` object (and `answerMedia`) has the same shape regardless of mode:

```json
"media": {
  "type": "IMAGE",
  "src": "media/image/Smiley-Cyrus.jpg"
}
```

| Field       | Value                                                                |
|-------------|----------------------------------------------------------------------|
| `type`      | `"IMAGE"`, `"AUDIO"`, or `"VIDEO"`.                                  |
| `src`       | Either a **relative path** to a local file under `media/`, or a **full URL** to remote media. |
| `startTime` | *(optional)* Start offset in **seconds** (decimals allowed) for AUDIO/VIDEO — playback begins here. |
| `endTime`   | *(optional)* End offset in **seconds** (decimals allowed) for AUDIO/VIDEO — playback stops here. |

### `src` forms

- **Local file** — a forward-slash relative path under `media/`, e.g.
  `media/image/Smiley-Cyrus.jpg` or `media/audio/intro.mp3`. The file **must
  exist** on disk at that path (see rule #3).
- **Remote URL** — a full `http(s)://` URL, e.g.
  `https://youtube.com/watch?v=X_I5KEC0Zak`. Nothing is stored under `media/`
  for that question; the app loads the media from the URL.

A single quizz can mix local-file and remote-URL questions freely.

### Trimming AUDIO/VIDEO (`startTime` / `endTime`)

For AUDIO and VIDEO media (including YouTube links), you can play only a slice
of the source by adding optional `startTime` and/or `endTime` fields, both in
**seconds** (decimals allowed). Either can be omitted: with no `startTime`
playback starts at 0; with no `endTime` it plays to the end.

```json
"media": {
  "type": "VIDEO",
  "src": "https://www.youtube.com/watch?v=Cy8tpesfyRY",
  "startTime": 102.17,
  "endTime": 363.84
}
```

This is handy for blind tests / trailers — start on the recognizable part and
cut before a spoiler or the title card.

### AUDIO blind-test example (remote URL)

A common AUDIO use case is a **blind test**: players hear a track (often a
YouTube cover) and race to name it. The media is shown first (`MEDIA_FIRST`) and
the answer is kept in `adminHints.correctAnswerText`.

```json
{
  "id": "9d236a4a-0d89-4c49-b40a-b51531454af7",
  "mode": "SPEED",
  "difficulty": "MEDIUM",
  "tags": ["blind-test"],
  "content": {
    "prompt": "Quizz",
    "sequence": "MEDIA_FIRST",
    "media": {
      "type": "AUDIO",
      "src": "https://youtube.com/watch?v=X_I5KEC0Zak"
    },
    "adminHints": {
      "correctAnswerText": "Gimme! Gimme! Gimme! (A Man After Midnight);ABBA"
    }
  }
}
```

Notes specific to blind-test AUDIO questions:

- `media.type` is `"AUDIO"` and `src` is the remote URL (no local file).
- Use `sequence: "MEDIA_FIRST"` so the audio plays before any prompt is shown.
- The `prompt` is often a generic placeholder (e.g. `"Quizz"`) since the audio
  *is* the question.
- `correctAnswerText` can pack several facts separated by `;`
  (e.g. `"<title>;<artist / cover info>"`).
- Tag blind-test questions with `"blind-test"` so they're easy to filter.

### VIDEO example (remote URL)

`VIDEO` works exactly like `AUDIO`: when `src` is a YouTube link it is a remote
URL and is **not** referenced in the `media/` folder. The app loads the video
from the URL.

```json
{
  "id": "97ba43eb-7d1e-43fe-a9a5-663454b33684",
  "mode": "SPEED",
  "difficulty": "MEDIUM",
  "tags": [],
  "content": {
    "prompt": "Trouve la Bande annonce",
    "sequence": "SIMULTANEOUS",
    "media": {
      "type": "VIDEO",
      "src": "https://www.youtube.com/watch?v=Cy8tpesfyRY"
    },
    "adminHints": {
      "correctAnswerText": "Akim"
    }
  }
}
```

Any `sequence` works for VIDEO (the example uses `SIMULTANEOUS`). As with AUDIO,
a remote-URL VIDEO stores nothing under `media/`.

---

## 3. Rules & invariants

When generating a quizz, **always** ensure:

1. **Every question UUID is unique** and is a valid UUID v4.
2. **`playlist.items` lists the same UUIDs as the `questions[].id` values**, in
   the desired play order. The two must be perfectly in sync — no missing or
   extra ids.
3. **Every *local* `media.src` / `answerMedia.src` points to a file that
   actually exists** in the `media/` folder, with the exact same path and
   filename (case-sensitive). This does **not** apply to remote-URL `src`
   values (e.g. YouTube links), which reference no local file — see
   [§2c](#2c-media-local-files-vs-remote-urls).
4. **No orphan media**: every file in `media/` should be referenced by some
   question (clean up unused files). Remote-URL media stores nothing under
   `media/`, so it can't be orphaned.
5. JSON is valid and UTF-8 encoded (accented characters like é, à are fine).
6. `mode` is consistent between the playlist and its questions unless a question
   intentionally differs.
7. **QCM only**: each question has **exactly 4 choices** with ids `g`, `y`, `b`,
   `r` (one of each). `correctChoiceId` must equal the `id` of one of them, and
   the correct answer should be placed in a **random** slot — varied across
   questions, not always the same color.

---

## 4. Procedure for Claude

To create a new quizz from a set of media + answers:

1. **Decide the mode**: `SPEED` (free-text answers) or `QCM` (multiple choice).
2. Create the quizz folder and a `media/image/` subfolder.
3. Place each image into `media/image/`, naming it descriptively.
4. For each image, decide the `prompt` and `difficulty`, then:
   - **SPEED** → set `adminHints.correctAnswerText` and use `media`.
   - **QCM** → write the 4 `choices` with ids `g`/`y`/`b`/`r`, put the correct
     answer in a **random** slot and set `correctChoiceId` to that slot,
     optionally add `adminHints.extraNotes`, and choose `media` (image shown
     with the question) vs `answerMedia` (image revealed only with the answer).
5. Generate a UUID v4 for the playlist and for each question.
6. Build `manifest.json`:
   - Fill in `playlist` metadata (`name`, `description`, optional `emoji`,
     `mode`, `rules`).
   - Add each question object to `questions`, choosing a `sequence`
     (`SIMULTANEOUS`, `PROMPT_FIRST`, or `MEDIA_FIRST`) that suits the question.
   - List all question ids in `playlist.items` in play order.
   - Set `exportedAt` to the current UTC timestamp.
7. Validate: confirm every `media.src` / `answerMedia.src` resolves to an
   existing file, `playlist.items` matches `questions[].id` exactly, and (QCM)
   each `correctChoiceId` matches a real choice.
