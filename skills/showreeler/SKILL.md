---
name: showreeler
description: Plan, script, narrate, film, edit and check a polished demo video of any web product, or make one from an existing screen recording, slides, a PDF or a Word document, with a natural voiceover, title cards, zooms, subtitles and hidden private data. Also makes vertical and square versions, translations, step-by-step guides (Word, PDF) and click-through walkthroughs. Use this whenever someone wants a product demo, walkthrough, explainer, launch, sales, partner, investor, onboarding, training, release or internal video, a how-to guide from a demo, says "record a demo", "make a video of our app", "polish my screen recording", "turn this deck into a video" or "Loom but polished", or wants to change the voice, language, shape, length or audience of an existing demo, even if they don't name a tool. Not for talking-head editing, AI-generated footage or live-action film.
---

# Product demo video

Turn a working web product, a rough screen recording or a set of slides into a finished, narrated MP4 with subtitles, and from the same project a vertical or square version, other languages, a step-by-step guide and a walkthrough people click through. Claude does the planning, scripting, filming, editing and checking on the user's computer. The user makes the choices only they can make: audience, script, voice, sign-in, and the final watch and listen.

**Needs:** a computer where Claude can run commands (Claude Code, or Claude's desktop app with a local folder), and one of: a product that opens in a browser, a screen recording, or slides. These scripts can't film desktop or phone apps, but the user can record those screens and `recording.py` takes it from there.

## The tools

| Job | Tool |
|---|---|
| Direct everything | Claude |
| Sign in, move through the product, film frame by frame | Playwright with Chromium, or the user's Chrome |
| Voice | Kokoro (free, runs locally). Or a person's recording, or another voice tool |
| Listen back to the voice | faster-whisper |
| Cards, callouts, frame and brand | Remotion (React) |
| Join, level and measure sound and picture | ffmpeg |
| Read pictures for private text and for what to zoom on | RapidOCR, spaCy (likely names), OpenCV |
| Guides, slides and documents | python-docx, python-pptx, pypdfium2 |

`references/tools.md` has setup, licences, sizes and alternatives. Read it before installing.

## Read when needed

- `references/guide.md`: the plain-language guide. Share it when the user asks how this works or what they must do.
- `references/audiences.md`: read before writing any script. Length, story and tone for customer, partner, investor, internal, training and other videos.
- `references/privacy.md`: read before opening the product, always for live or customer data.
- `references/voice.md`: read before choosing a voice, fixing a pronunciation or translating.
- `references/demo-json.md`: read before writing `demo.json`.
- `references/troubleshooting.md`: read when a step fails or something looks or sounds wrong.

## Set up

Pick a project folder outside any code repository, because it will hold private footage and large files. Tell the user what setup installs and that it downloads several gigabytes, and get their yes. Then:

```bash
bash <skill>/scripts/setup.sh <project>
PY=~/.showreeler/venv/bin/python
```

Setup installs whatever is missing, including ffmpeg, Node.js and `uv`, as private copies in `~/.showreeler`. It is safe to run again. `references/tools.md` says how to remove it. Each command below is `$PY <skill>/scripts/<name>.py <project>`.

## Work in this order

The order matters: words set the length of every shot, so changing the script after filming means filming again.

### 1. Agree the brief

Find out what you can't work out yourself: who will watch, the one thing they should do afterwards and the web address for it (`brand.url`, shown on the last card), the length, the shape (wide, vertical or square), whether subtitles are burned into the picture, the languages, the address of the product, which account or workspace to film, brand colours and logo, and what must not appear. Suggest a sensible default for each and ask only what matters. Prefer a demo workspace with made-up data that is openly a demo.

### 2. Look round the product

Walk through the real screens before writing. Note what each shows, how long it takes to load and which data is private. Don't describe a feature you haven't seen working; a viewer will try it.

Starting from something that exists? These write a first draft of `demo.json`, which you then rewrite as below:

```bash
$PY <skill>/scripts/recording.py <project> <video>        # what is said and shown, and when
$PY <skill>/scripts/slides.py <project> <pdf|pptx|docx>   # one picture per page; speaker notes become narration
```

The draft is only a transcript or a page of text. Cut the hesitation, drop what doesn't help the viewer and choose what to zoom in on. Don't add claims the source doesn't make.

### 3. Write the script and shot list

Write `demo.json`. Start from `assets/example/demo.json`. One idea per shot, one or two sentences of narration, and a picture that shows exactly what the words say. Then:

```bash
$PY <skill>/scripts/plan.py <project>
```

It checks the file and writes `SCRIPT.md` and `SHOTLIST.csv`. Give the user the script and wait for approval. This is the cheapest time to change anything.

Then look for private text, before it is filmed:

```bash
$PY <skill>/scripts/private.py <project>           # opens each page, or reads the recording or slides, and writes private.json
$PY <skill>/scripts/private.py <project> --apply   # hides what is left in it
```

Go through `private.json` with the user and delete what is fine to show before applying. It finds emails, numbers, addresses, keys and likely names, but can miss some, so look at the pages yourself too. If the product needs a sign-in, do the sign-in in step 5 first.

### 4. Choose the voice

Record samples with the product's name in them, open them where the user can play them (Finder or their audio player if the chat won't), and let them pick:

```bash
$PY <skill>/scripts/voice.py <project> --samples af_heart am_fenrir bf_emma "Welcome to <product>."
```

Get the product name right now; it is said dozens of times. Then record everything:

```bash
$PY <skill>/scripts/voice.py <project>       # records and listens back; look into each line heard differently
$PY <skill>/scripts/timeline.py <project>    # exact length of every shot
$PY <skill>/scripts/mix.py <project>         # one soundtrack and the captions
```

### 5. Film

Shots made from a recording or slides have nothing to film: run `$PY <skill>/scripts/footage.py <project>` instead, look at the clips it makes, and go to step 6. A project can mix both.

If the product needs a sign-in, open a window for the user to sign in themselves, so you never see the password:

```bash
$PY <skill>/scripts/film.py <project> --login
```

Film one shot first and look at it (`media/clips/<id>.mp4`; zooms, frame and captions are added later, when rendering), then film the rest:

```bash
$PY <skill>/scripts/film.py <project> 1.2
$PY <skill>/scripts/film.py <project>
```

The filming script refuses buttons that may change something (send, approve, delete, save, tick boxes, form submits, Enter). Some act at once with no "are you sure?". When it refuses, ask the user about that exact button and add `"allow": true` to that step only if they agree. Set `"read_only": true` when filming live data. The guard judges by a button's words, so it can miss one: check each click in the shot list yourself too.

### 6. Render and check

```bash
bash <skill>/scripts/render.sh <project>     # writes out/<title>.mp4 and .srt
$PY <skill>/scripts/check.py <project>
```

For social media, add `--captions` to burn in subtitles (most people watch there without sound), and `--format vertical` or `--format square` for another shape. Nothing is filmed again. Give `check.py` the same `--format`.

The check covers playback, length, black or silent stretches, loudness, every word heard against the script, timing, and private text on screen. Open the contact sheets in `out/check/` (`out/check-vertical/` and so on for other shapes) and look at every picture: right screen, nothing private, pointer not covering words, no error or loading state. Fix and repeat.

Render and long filming runs belong in the background. Parts can be filmed and rendered separately by naming them, so a fix costs minutes.

### 7. Hand over

If a guide or something to click through would help the viewer, make it from the same footage:

```bash
$PY <skill>/scripts/guide.py <project>         # numbered steps with pictures: Word, PDF, Markdown and a web page
$PY <skill>/scripts/walkthrough.py <project>   # one HTML file that works offline
```

Read the guide through: its wording comes from the narration, and `"guide"` on a step or shot replaces a sentence that reads oddly on paper.

Give the user the MP4, the captions and the script. Say what you checked, and plainly that no person has watched and listened to it all until they have. Keep it on their computer; publish or send it only when they ask. Afterwards offer to delete `.auth.json`, which holds their sign-in, and the raw footage.

## Changing a finished video

- **New voice, same words:** change `voice`, then `voice.py`, `mix.py`, `render.sh <project> --join`, `check.py`. Don't rerun `timeline.py`, which would change the shot lengths under the finished picture. Keep the old video under another name first, since the title sets the file name.
- **New language:** `translate.py <project> <lang>` writes every phrase to `languages/<lang>/words.json`. Translate them there, keeping each line about as long and the cue words inside their line, then run it again with `--apply`. The result is a project of its own: run the voice, timing, filming and rendering steps on it. If the product has that language, film it in that language. Have a native speaker check it.
- **One shot changed:** `voice.py`, `timeline.py`, `mix.py`, film the changed shot and any whose length moved, render, check.
- **Another audience:** copy the project, cut or reorder shots, and rewrite the opening and ending. See `references/audiences.md`.

## What makes it honest

A demo is a promise about the product. Don't invent customers, results, quotes or certificates, don't fake a screen, and don't make a slow or missing feature look finished. Made-up data is fine in a workspace that is plainly a demo. If something is planned, the narration says so.
