# Morse Code Translator

Free text ⇄ Morse code conversion with sound, running entirely in the
visitor's browser. Character set follows ITU-R Recommendation M.1677-1;
exclamation mark, ampersand and dollar sign are supported as labelled
extended signs. Nothing typed into a tool is uploaded or stored.

## Status: Ready for Domain

The site is complete and built, but it has **no domain and no public preview
yet**. Canonical URLs are relative and the sitemap uses a placeholder domain
on purpose — no invented domain is published as if it were real.

### Preview blocker (owner action required)

The GitHub App available to the build tooling **cannot create repositories**,
so no preview could be published from here. To get a preview live, the owner
must:

1. Create a public GitHub repository named `morse-code-translator-site`.
2. Select that repository in the GitHub App installation.
3. Enable GitHub Pages for the repository (deploy from the main branch root).
4. Ask for the site files to be pushed; the preview then appears at the
   repository's GitHub Pages address.

### When the real domain is provided

1. Set `BASE` in `scripts/build_site.py` to the domain (no trailing slash).
2. Re-run `python3 scripts/build_site.py` — canonicals, Open Graph URLs,
   `sitemap.xml` and `robots.txt` become absolute automatically.
3. Point the domain at the host, add a support email address to the contact
   page and footer, then submit the sitemap in Search Console.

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
methodology, sources, changelog. Plus a 404 page.

Contact is WhatsApp and phone only until the domain exists; no email address
has been invented.

## Commands

```bash
python3 scripts/build_site.py   # regenerate pages
npm test                        # node --test tests/morse.test.js
python3 scripts/check_site.py   # links, word counts, similarity
python3 -m http.server 8000     # local preview
```
