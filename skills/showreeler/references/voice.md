# Voice

## Choosing

Let the user hear three or four voices saying the same sentence, with the product name in it. Useful Kokoro voices to start with:

| Voice | Sound |
|---|---|
| `af_heart`, `af_bella` | American woman |
| `am_fenrir`, `am_michael` | American man |
| `bf_emma` | British woman |
| `bm_george` | British man |

The first letter is the language and must match `voice.lang`: `a` American, `b` British, `e` Spanish, `f` French, `h` Hindi, `i` Italian, `p` Brazilian Portuguese, `j` Japanese, `z` Mandarin. Quality varies: have a native speaker listen. A whole video was made in American English and in Spanish. British English, French, Italian, Portuguese, Hindi, Japanese and Mandarin were tried with one sentence each: all were heard back correctly, apart from small slips in French and Hindi.

Speed 0.9 to 1.0 suits demos. If a voice sounds rushed, lower the speed before cutting words.

## Pronunciation

Put difficult names in `voice.say`, written in phonetic symbols:

```json
"say": { "Tidewell": "tˈIdwˌɛl" }
```

Ask the user to say how it sounds ("rhymes with..."), record two or three spellings as samples, and let them choose. The caption and the script keep the normal spelling. The listening tool may write an unusual name differently; that is not an error if it sounds right.

A name may need its own spelling in each language, because phonetic rules differ: "Tidewell" is written `Táiduel` for the Spanish voice.

## Another language

`translate.py` handles the words and picks a voice; `--voice` chooses another. Outside English the voice gives no word timings, so cues are placed by estimate: check that callouts and zooms arrive with their words. Keep lines to a sentence or two, because long ones are cut off.

## Using something else

Set `"engine": "files"` and save one WAV per line as `voice/<line-id>.wav`. Line ids are the shot id and a number from 0: `1.2-0`, `1.2-1`. `SCRIPT.md` has the words. `voice.py` then listens to those files instead of recording. This works for:

- **A person's recording.** Usually the warmest. Quiet room, one file per line, half a second of quiet at each end.
- **Maya 2 Native TTS.** Runs locally; useful for Indian English and Indian languages. Check its licence.
- **Paid services** such as ElevenLabs, or the voices from Google, Amazon, Microsoft and OpenAI. The script is sent to that company, and cost and commercial terms differ, so ask the user first.

## Good sound

- **Listen back to everything.** `voice.py` writes down what it hears and shows lines that differ. Same-sounding words ("home page", "homepage") don't matter; a missing word does.
- **Noise after words.** Some voices add a short hiss or "shh" at the end of a line. Set `"clean_tail": true`.
- **Placement.** Each line is placed at its exact time. Joining sound files end to end drifts until words and picture no longer match.
- **Loudness.** The mix aims at about -16 LUFS, comfortable for web video.
- **Music.** Set `music` to a file in the project. Keep it plain; leave it out of training videos.
- A computer check can't hear a dull or odd reading. A person must listen to all of it once.
