# Tinful

Short idea cards, one per screen, each with its own moving picture, kept in named tins. An original app: own name, look, wording, drawings and cards.

## Open it

- **Quickest:** download this repository (Code, then Download ZIP), unzip it and open `index.html` in any browser.
- **With the natural voice:** it needs a web address, so run `npm install` and `npm start`, then open http://localhost:8080.

It is a plain static site. It has no build step, no server and no keys.

## Two versions, one file

`index.html` runs in both places and works out where it is.

| | Inside Claude | In a browser |
|---|---|---|
| Cards, pictures, tins, streak | yes | yes |
| Saved | privately to the Claude account | in that browser only |
| Pasted text into cards | yes, with Claude | no, it needs Claude |
| Voice for starter cards | recordings, once made | recordings, once made |
| Voice for your own cards | Claude's voice where offered, else the device's | natural voice you can download, else the browser's |

The two don't share data. **You, then Backup** copies cards, tins and streak from one to the other.

## Voice

`voice/manifest.js` lists the recordings, and is empty until they are made. To make them, open **Actions, Record voices, Run workflow**. Run `samples` first: it reads one card in three voices into `voice/samples/`. Then run `all` with the voice you like. GitHub's computers do the work, and every recording is checked for length, clipping, silence and the right words before the app will use it.

The model is [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), under the Apache 2.0 licence. The same model can run on the reader's own device (`voice-worker.js`), which is a download of about 110 MB, once. No text is sent anywhere for it.

After changing a starter card, run `node tools/export-lines.cjs` and record again.

## Files

- `index.html`: styles, 48 starter cards, a drawing for each (`SCENE`), 8 diagram types for made cards (`DRAW`), and all the logic
- `voice-worker.js`: the natural voice on the reader's device
- `voice/`, `tools/`, `.github/workflows/`: the recordings and what makes them
- `tests/`: `npm test`. They drive the page in a simulated browser, so they check behaviour, not looks or sound. The voice test needs Python with numpy, and ffmpeg.

## Saved data

Inside Claude, under `data/users/<id>/`: `profile`, `seen`, `lists/cards/<id>`, `lists/tins/<id>`. In a browser, the same names in one `tinful-data` entry. Keep these names when changing the app, or old cards stop loading.

## Putting it on the web

GitHub Pages can serve this as it is, from the main branch. On a free GitHub account Pages needs the repository to be public.

## A full version with accounts

Needs: a host for the site, a database with sign-in (for example Vercel and Supabase), and a paid AI key kept on the server with a limit per person.

## Credits

The voice is [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad, and it runs in the browser through [kokoro-js](https://www.npmjs.com/package/kokoro-js). Both are under the Apache License 2.0. The typefaces are Gabarito and Instrument Sans, from Google Fonts. The cards, drawings and code were made for Tinful.
