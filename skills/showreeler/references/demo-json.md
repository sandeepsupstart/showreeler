# demo.json

One file describes the whole video. `assets/example/demo.json` is a complete small one.

## Top level

| Field | Meaning |
|---|---|
| `title` | Also names the finished file |
| `audience` | A note for yourself |
| `base_url` | Start of every `goto` |
| `viewport` | Browser size as `[width, height]`. The default is 1440 by 810 |
| `color_scheme` | `light` or `dark` |
| `read_only` | `true` blocks every request that could write |
| `films_login` | `true` if a sign-in page is meant to be in the film; otherwise one counts as signed out |
| `brand` | `background`, `panel`, `text`, `muted`, `accent`, `font`, `logo` (a file under `media/`), `url` |
| `voice` | `engine` (`kokoro` or `files`), `name`, `lang`, `speed`, `say`, `clean_tail` |
| `music` | A sound file in the project |
| `format` | `wide` (default), `vertical` (1080 by 1920) or `square` (1080 by 1080). `--format` on a command wins |
| `captions` | `true` burns subtitles into the picture. The `.srt` is made either way |
| `locale` | The browser's language while filming, such as `es-ES` |
| `privacy` | `replace`, `blur`, `watch`, `fine`, and `failed` (words that mean a page didn't load) |
| `sections` | The parts, each with `title` and `shots`. The title shows under every screen, and each part after the first opens with a 2.5-second "Part 2 of 3" card. For a video under a minute, use one section |

## A shot

| Field | Meaning |
|---|---|
| `id` | Short and unique, such as `2.3` |
| `say` | Narration. Text is split into sentences; a list is used as you wrote it |
| `callout` | Large caption under the picture |
| `badge` | Small label |
| `min_seconds` | Hold at least this long |
| `steps`, `card`, `clip` or `image` | What is on screen: one of these |
| `guide` | Text for the written guide instead of the narration, or `false` to leave it out. Works on a step too |

## Steps

Each step has one action, and may have `at`: words from the narration that set it off. Without `at`, it follows the step before.

| Step | Does |
|---|---|
| `{"goto": "/orders"}` | Opens a page. `"stay"` keeps the last one |
| `{"click": "Orders"}` | Moves there and clicks |
| `{"hover": "Total"}` | Points without clicking. The pointer rests on the words |
| `{"scroll": 400}` | Scrolls by that many pixels |
| `{"scroll_to": "Suppliers"}` | Brings it into view |
| `{"zoom": "Late orders"}`, `{"zoom_out": true}` | Moves in and back out. The pointer rests just below the target, so aim at the lowest line of a panel, not its heading |
| `{"type": "oat milk", "into": "Search"}` | Types into a box |
| `{"press": "Escape"}` | Presses a key |
| `{"wait": 1.5}` | Holds still, in seconds |

A target is the words on screen. If they appear twice, add `"nth": 1` (counting from 0), or use a selector starting with `css=`, `xpath=`, `role=`, `text=`, `id=` or `data-testid=`. `"seconds"` changes how long a move takes. `"allow": true` lets one step press a button that may change something; add it only after the user agrees to that button.

Usually start a filmed shot with `goto`, so it can be filmed again alone.

## Recordings and pictures

`clip` shows a piece of a recording; `image` shows a slide, page or picture. Prepare both with `footage.py`.

```json
{ "id": "1.2", "say": "Scroll down, and the open invoices are there.",
  "clip": { "file": "/path/recording.mp4", "start": 10.0, "end": 17.3 },
  "focus": [ { "at": "open invoices", "zoom": "Open invoices" }, { "at": 4.5, "zoom_out": true } ] }
```

- `start` and `end` are seconds in the recording. The piece is fitted to the words: sped up, up to `"fastest"` (1.4 times unless set), or held on its last picture.
- Each `focus` entry starts `at` narration words or a number of seconds. `zoom` moves in and `look` marks without moving; both take words on screen or a box `[x, y, width, height]` in the original's pixels. Add `"nth"` if the words appear more than once.
- `hide` is a list of boxes `[x, y, width, height]` to cover, for what reading can't find, such as a face or a logo.

## Cards

`{"type": "...", "title": "...", "eyebrow": "...", "items": [...]}`

| Type | Use |
|---|---|
| `title` | Opening |
| `list` | Points |
| `steps` | Numbered steps |
| `pairs` | `title` leads to `text`: problem and answer, before and after |
| `flow` | Boxes joined by arrows |
| `end` | Closing, with `brand.url`: set it, or the card shows no address |

Items have `title`, optional `text`, and optional `cue`: narration words that bring the item in.

## Files the scripts make

`SCRIPT.md`, `SHOTLIST.csv`, `voice/`, `media/timeline.json`, `media/clips/`, `out/<title>.mp4`, `out/<title>.srt`, `out/check/`. Other shapes add `-vertical` or `-square` to the name. `guide.py` adds `out/<title>-guide.docx`, `.pdf` and `out/guide/`; `walkthrough.py` adds `out/<title>-walkthrough.html`; `private.py` writes `private.json`; `translate.py` writes `languages/<lang>/`.
