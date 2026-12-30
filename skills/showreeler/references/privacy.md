# Privacy and safe filming

## Choose what to film

Best first: a demo workspace with made-up data, then a test system, then a live system with the user's clear permission. Never add made-up records to a live system, or to anything that serves as evidence, such as audit or financial records.

On live data set `"read_only": true`. It blocks every request that could write (POST, PUT, PATCH, DELETE). Some products also use those to load data (GraphQL often does) or to stay signed in, and their pages may then fail to load. If so, ask the user before turning it off, and rely on the button guard and your own check of each click.

Opening a page can itself leave a trace, such as a "viewed by" log or a notification marked as read. Mention that when it matters.

## Signing in

- The user types passwords and codes. Don't ask for them, read them from files or type them.
- `.auth.json` holds a working sign-in. It is readable only by its owner. Never copy, commit or share it, and delete it when the project ends.
- Magic links and invite links are passwords too. Keep them out of scripts, notes and footage.
- Film a page only with an account that is allowed to see it.

## Hiding things

In `demo.json`, under `privacy`:

- `replace`: swap text for a stand-in while filming, for example an email for "Store manager". Best for names, because the page still reads naturally.
- `blur`: blur the element that holds the text. Best for figures and customer names.
- `watch`: words that must never appear. Emails are always looked for.
- `fine`: harmless text the check keeps reporting.

`replace` and `watch` are patterns, so put a backslash before a dot: `dana\\.fox@`. These rules work on page text. Text inside images, charts drawn as pictures, PDFs and frames from other sites can slip through: look for it, and film something else if needed.

Look for: account menu, avatars and initials, notifications, "last edited by", comments, file names, customer lists, addresses, keys, billing pages, browser tabs, internal web addresses.

Run `private.py` first: it reads every page, recording or slide and suggests rules. It is a helper, not a guarantee. It looks for emails, phone, card and bank numbers, addresses, keys and likely names, and knows English names best.

## Recordings and slides

Here the text is part of the picture, so `footage.py` reads it and covers it: a stand-in in matching colours while the screen is still, a blur while it moves. The original file is never changed, and it still shows everything, so don't share it.

Known limits: text half-covered inside a scrolling panel, very small or faint text, and a phone number and card number run together on one line can be missed. Go through the clips slowly wherever the screen scrolls, and add a `hide` box for anything left. If the recording is full of private data, record it again in a demo workspace.

## Checking

`check.py` reads the finished picture once a second, and ten times a second at the start of each filmed shot, where text can flash before it is hidden. It finds only what it is told to look for and can misread small or blurred text, so also look at the contact sheets and pause on busy screens.

If something private is in the finished video, fix the rule, film that shot again and render again. Covering it afterwards in an editor leaves the raw clip exposed.

## Music, logos and faces

Use only music the user has the right to use, and show other companies' logos or customer names only with their permission. Don't copy a real person's voice without that person's clear consent. If viewers might think the narrator is a person, suggest a line saying the voice is computer-generated; some places and platforms require it.
