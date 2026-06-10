#!/usr/bin/env python3
"""Convert a Culture Quizz page into a Buzzers playlist-bundle quizz.

Usage:
    python3 html_to_quizz.py <url-or-file.html> [--out <folder>] [--max N] [--no-images]

The input is the quizz URL (fetched over HTTP) or a local .html file. Produces
<folder>/manifest.json (+ <folder>/media/image/*) following the format
documented in GENERATE_QUIZZ.md. QCM mode, 4 choices; the correct answer is
placed in a RANDOM g/y/b/r slot per question. Questions with 2 or 3 choices are
kept, with their missing slots filled by a "TODO: à compléter" placeholder and
reported on stdout so Claude Code can complete them logically. Questions with
fewer than 2 choices (malformed) are dropped.

Only handles the Culture Quizz markup (culturequizz__slide--question blocks).
If a page ever uses a different structure, fall back to manual generation.
"""
import argparse
import html
import json
import os
import random
import re
import sys
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone

SLOT_IDS = ["g", "y", "b", "r"]

# Each question is a <div class="culturequizz__slide--question" ... > ... </div>
QUESTION_RE = re.compile(
    r'<div class="culturequizz__slide culturequizz__slide--question"(?P<attrs>.*?)>'
    r'(?P<body>.*?)'
    r'<p class="culturequizz__slide__validate',
    re.DOTALL,
)
ANSWERS_RE = re.compile(r'data-answers="\[(\d+)\]"')
QTITLE_RE = re.compile(r'qtitle="(.*?)"', re.DOTALL)
# input value + its label text (radio + following <label>...</label>)
CHOICE_RE = re.compile(
    r'<input[^>]*value="(?P<value>\d+)"[^>]*>\s*'
    r'<label[^>]*>(?P<label>.*?)</label>',
    re.DOTALL,
)
QIMAGE_RE = re.compile(r'<img[^>]*class="nolazy qimage"[^>]*>', re.DOTALL)
SRC_RE = re.compile(r'src="([^"]+)"')
# explanation text paragraphs inside the result block
RESULT_RE = re.compile(
    r'<div class="culturequizz__slide__result">(?P<r>.*?)</div>\s*</div>', re.DOTALL
)
P_RE = re.compile(r'<p>(.*?)</p>', re.DOTALL)
TITLE_RE = re.compile(r'<title>([^<|]*)', re.DOTALL)


def clean(text):
    """Strip tags, unescape entities, collapse whitespace."""
    text = re.sub(r'<[^>]+>', '', text)
    text = html.unescape(text)
    return re.sub(r'\s+', ' ', text).strip()


def difficulty_from_title(title):
    t = title.lower()
    if "difficile" in t:
        return "HARD"
    if "moyen" in t:
        return "MEDIUM"
    if "facile" in t:
        return "EASY"
    return "MEDIUM"


# Placeholder text emitted for a missing choice slot — Claude Code fills these in.
TODO_CHOICE = "TODO: à compléter"


def parse(html_text):
    title = clean(TITLE_RE.search(html_text).group(1)) if TITLE_RE.search(html_text) else "Quizz"
    difficulty = difficulty_from_title(title)
    questions = []
    for m in QUESTION_RE.finditer(html_text):
        body, attrs = m.group("body"), m.group("attrs")
        ans = ANSWERS_RE.search(attrs)
        qt = QTITLE_RE.search(attrs)
        if not ans or not qt:
            continue
        correct_value = ans.group(1)
        prompt = clean(qt.group(1))
        choices = [(c.group("value"), clean(c.group("label"))) for c in CHOICE_RE.finditer(body)]
        if len(choices) < 2 or len(choices) > 4:
            # malformed (0/1 choices, or somehow >4): can't represent, drop it
            continue
        # question image: the qimage <img> shown alongside the choices
        img_match = QIMAGE_RE.search(body)
        img_src = None
        if img_match:
            s = SRC_RE.search(img_match.group(0))
            if s:
                img_src = s.group(1)
        # explanation text (paragraphs in the result block) -> extraNotes
        notes = ""
        res = RESULT_RE.search(body)
        if res:
            notes = " ".join(clean(p.group(1)) for p in P_RE.finditer(res.group("r"))).strip()
        questions.append({
            "prompt": prompt,
            "choices": choices,
            "correct_value": correct_value,
            "img_src": img_src,
            "notes": notes,
            "missing": 4 - len(choices),  # how many choice slots need filling
        })
    return title, difficulty, questions


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def download(url, dest):
    with open(dest, "wb") as f:
        f.write(fetch(url))


def read_input(src):
    """Return (html_text, label) from a URL (fetched) or a local file path."""
    if re.match(r'^https?://', src):
        return fetch(src).decode("utf-8", "replace"), src.rstrip("/").split("/")[-1]
    with open(src, encoding="utf-8") as f:
        return f.read(), os.path.splitext(os.path.basename(src))[0]


def ext_for(url):
    base = url.split("?")[0].split("/")[-1].lower()
    for e in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        if e in base:
            return ".jpg" if e == ".jpeg" else e
    return ".jpg"


def slugify(text):
    s = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return s[:50] or "quizz"


def zip_contents(src_dir, zip_path):
    """Zip the *contents* of src_dir (manifest.json + media/ at archive root),
    not the folder itself."""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(src_dir):
            for fn in files:
                full = os.path.join(root, fn)
                zf.write(full, os.path.relpath(full, src_dir))


def build(html_text, out_dir, max_q, fetch_images, name=None, make_zip=False):
    title, difficulty, questions = parse(html_text)
    if name:
        title = name
    if not questions:
        sys.exit("No questions parsed — page structure may differ; generate manually.")
    if max_q:
        questions = questions[:max_q]

    img_dir = os.path.join(out_dir, "media", "image")
    os.makedirs(img_dir, exist_ok=True)

    q_objs, item_ids, incomplete = [], [], []
    for i, q in enumerate(questions, 1):
        qid = str(uuid.uuid4())
        item_ids.append(qid)
        # find which original choice is correct
        correct_idx = next(
            (j for j, (val, _) in enumerate(q["choices"]) if val == q["correct_value"]),
            None,
        )
        if correct_idx is None:
            sys.exit(f"Q{i}: correct answer {q['correct_value']} not among choices.")
        # texts to place: the real choices, plus a TODO placeholder per missing slot
        texts = [txt for _, txt in q["choices"]] + [TODO_CHOICE] * q["missing"]
        order = list(range(4))
        random.shuffle(order)  # order[slot] = index into `texts` for that slot
        choices = [{"id": SLOT_IDS[s], "text": texts[order[s]]} for s in range(4)]
        correct_slot = SLOT_IDS[order.index(correct_idx)]
        if q["missing"]:
            incomplete.append((i, q["prompt"], q["missing"], correct_slot,
                               [c["text"] for c in choices]))
        content = {
            "prompt": q["prompt"],
            "sequence": "MEDIA_FIRST" if q["img_src"] else "SIMULTANEOUS",
            "choices": choices,
            "correctChoiceId": correct_slot,
        }
        if q["img_src"]:
            fname = f"q{i}-{slugify(q['prompt'])}{ext_for(q['img_src'])}"
            rel = f"media/image/{fname}"
            if fetch_images:
                try:
                    download(q["img_src"], os.path.join(img_dir, fname))
                except Exception as e:
                    print(f"  ! Q{i} image download failed ({e}); keeping reference.")
            content["media"] = {"type": "IMAGE", "src": rel}
        if q["notes"]:
            content["adminHints"] = {"extraNotes": q["notes"]}
        q_objs.append({
            "id": qid, "mode": "QCM", "difficulty": difficulty, "tags": [], "content": content,
        })

    manifest = {
        "version": 1,
        "type": "playlist-bundle",
        "exportedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "playlist": {
            "id": str(uuid.uuid4()),
            "name": title,
            "description": f"{len(q_objs)} questions — {title}.",
            "mode": "QCM",
            "rules": {"points": 100},
            "items": item_ids,
        },
        "questions": q_objs,
    }
    manifest_path = os.path.join(out_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    n_img = sum(1 for q in q_objs if "media" in q["content"])
    print(f"OK: {len(q_objs)} questions, {n_img} images -> {manifest_path}")
    report_incomplete(incomplete, manifest_path)

    if make_zip:
        if incomplete:
            print("\n  (Skipping --zip: complete the TODO choices first, then zip.)")
        else:
            zip_path = out_dir + ".zip"
            zip_contents(out_dir, zip_path)
            print(f"Zipped contents -> {zip_path}")


def report_incomplete(incomplete, manifest_path):
    """Print the questions that came in with fewer than 4 choices, so Claude Code
    can replace the "{TODO_CHOICE}" placeholders with logical wrong answers."""
    if not incomplete:
        return
    print(f"\n⚠ {len(incomplete)} question(s) have missing choices "
          f"(placeholder \"{TODO_CHOICE}\") — fill them in:")
    for i, prompt, missing, correct_slot, slots in incomplete:
        print(f"  Q{i}: {prompt}")
        print(f"      {missing} choice(s) to add | correct = slot '{correct_slot}'")
        for sid, txt in zip(SLOT_IDS, slots):
            mark = " <- TODO" if txt == TODO_CHOICE else ""
            star = " *" if sid == correct_slot else "  "
            print(f"        [{sid}]{star} {txt}{mark}")
    print(f"\n  Edit {manifest_path}, replace each \"{TODO_CHOICE}\" with a "
          "plausible wrong answer that fits the question. Do NOT change "
          "correctChoiceId or the real answers.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="quizz URL or local .html file")
    ap.add_argument("--out", help="output folder (default: ./buzzers-playlist-<slug>)")
    ap.add_argument("--name", help="quizz display name (default: extracted from page title)")
    ap.add_argument("--max", type=int, default=0, help="keep only first N questions (0 = all)")
    ap.add_argument("--no-images", action="store_true", help="don't download images")
    ap.add_argument("--zip", action="store_true",
                    help="also produce <out>.zip containing the folder's contents "
                         "(skipped if any question still has TODO choices)")
    args = ap.parse_args()
    html_text, label = read_input(args.input)
    out = os.path.normpath(
        args.out or os.path.join("output", "buzzers-playlist-" + slugify(args.name or label))
    )
    build(html_text, out, args.max, not args.no_images, args.name, args.zip)


if __name__ == "__main__":
    main()
