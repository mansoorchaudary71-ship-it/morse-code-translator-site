# Morse Code Translator

Free text ⇄ Morse code conversion with sound, running entirely in the
visitor's browser. Character set follows ITU-R Recommendation M.1677-1;
exclamation mark, ampersand and dollar sign are supported as labelled
extended signs. Nothing typed into a tool is uploaded or stored.

## Status: Live domain

The site is published for **https://usemorsecode.com/** via GitHub Pages.
Canonical URLs, Open Graph URLs, robots.txt and the sitemap use that domain.

## Structure

- Plain static HTML/CSS/JS, no build dependencies, suitable for GitHub Pages.
- `scripts/build_site.py` regenerates every page, `sitemap.xml`, `robots.txt`,
  the manifest and the 404 page. Edit content there, not in generated HTML.
- `assets/morse.js` is the conversion engine: encode, decode, normalisation
  of messy pasted code, and the 1:3:7 timing schedule (PARIS speed standard).
- `assets/tool.js` wires the engine to each page's tool and plays tones with
  the Web Audio API.
- `tests/morse.test.js` covers the engine. `scripts/check_site.py` verifies
  internal links, tool-page word counts (900–1400) and pairwise content
  similarity (5-word shingle Jaccard, target ≤ 10%).

## Pages

Tools: home translator, Morse code to text, text to Morse code, chart &
alphabet (the alphabet lives on the chart page rather than as a duplicate
page), decoder, encoder, practice quiz, your name in Morse code, SOS.
Company: about, contact, privacy, terms, cookie policy, disclaimer,
methodology, sources. Plus a 404 page.

Contact is WhatsApp and phone only until the domain exists; no email address
has been invented.

## Commands

```bash
python3 scripts/build_site.py   # regenerate pages
npm test                        # node --test tests/morse.test.js
python3 scripts/check_site.py   # links, word counts, similarity
python3 -m http.server 8000     # local preview
```
