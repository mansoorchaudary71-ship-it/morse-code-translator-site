#!/usr/bin/env python3
"""QA checks: internal links, main-content word counts, pairwise similarity.

Similarity = Jaccard over 5-word shingles of the <main> text (tool UI, header,
footer and related-links aside are outside <main> by design). Target: every
pair <= 0.10, and every tool page 900-1400 words in <main>.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL_PAGES = ["", "morse-code-to-text", "text-to-morse-code", "morse-code-chart",
              "morse-code-decoder", "morse-code-encoder", "morse-code-practice",
              "your-name-in-morse-code", "sos-in-morse-code"]


def page_path(slug):
    return os.path.join(ROOT, slug, "index.html") if slug else os.path.join(ROOT, "index.html")


def all_pages():
    slugs = [""]
    for name in sorted(os.listdir(ROOT)):
        if os.path.isfile(os.path.join(ROOT, name, "index.html")):
            slugs.append(name)
    return slugs


def main_text(raw):
    m = re.search(r"<main.*?</main>", raw, re.S)
    text = re.sub(r"<[^>]+>", " ", m.group(0)) if m else ""
    return html.unescape(text)


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def shingles(ws, n=5):
    return {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def main():
    failures = []
    slugs = all_pages()
    texts = {}
    print(f"{'page':28} {'words':>6}")
    for slug in slugs:
        raw = open(page_path(slug), encoding="utf-8").read()
        ws = words(main_text(raw))
        texts[slug] = ws
        print(f"{slug or '(home)':28} {len(ws):6}")
        if slug in TOOL_PAGES and not (900 <= len(ws) <= 1400):
            failures.append(f"word count {slug or 'home'}: {len(ws)} outside 900-1400")

    print("\nSimilarity (5-word shingle Jaccard, main content):")
    worst = (0.0, "", "")
    sets = {s: shingles(w) for s, w in texts.items()}
    for i, a in enumerate(slugs):
        for b in slugs[i + 1:]:
            union = sets[a] | sets[b]
            sim = len(sets[a] & sets[b]) / len(union) if union else 0.0
            if sim > worst[0]:
                worst = (sim, a, b)
            if sim > 0.10:
                failures.append(f"similarity {a or 'home'} vs {b}: {sim:.3f} > 0.10")
    print(f"  max pair: {worst[1] or 'home'} vs {worst[2]} = {worst[0]:.4f} "
          f"({worst[0] * 100:.2f}%)")

    print("\nInternal link check:")
    broken = []
    checked = 0
    for slug in slugs + ["404"]:
        path = os.path.join(ROOT, "404.html") if slug == "404" else page_path(slug)
        raw = open(path, encoding="utf-8").read()
        base_dir = ROOT if slug in ("", "404") else os.path.join(ROOT, slug)
        for href in re.findall(r'(?:href|src)="([^"]+)"', raw):
            if href.startswith(("http://", "https://", "tel:", "mailto:", "#", "data:")):
                continue
            target = href.split("#")[0].split("?")[0]
            if not target:
                continue
            checked += 1
            resolved = os.path.normpath(os.path.join(base_dir, target))
            ok = os.path.isfile(resolved) or os.path.isfile(os.path.join(resolved, "index.html"))
            if not ok:
                broken.append(f"{slug or 'home'} -> {href}")
    print(f"  {checked} internal references checked, {len(broken)} broken")
    for b in broken:
        print("  BROKEN:", b)
        failures.append("broken link " + b)

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
