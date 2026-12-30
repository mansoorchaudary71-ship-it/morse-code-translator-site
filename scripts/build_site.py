#!/usr/bin/env python3
"""Generate the Morse Code Translator static site.

Live domain: usemorsecode.com. BASE has no trailing slash; canonicals,
Open Graph URLs and the sitemap are absolute. All internal links are relative.
"""
import base64
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://usemorsecode.com"
PLACEHOLDER = "example.com" in BASE
DATE = "2026-12-28"
ASSET_V = "20261230a"  # cache-bust for style.css/header.js/search index
PHONE_DISPLAY = "+92 305 5728945"
PHONE_TEL = "+923055728945"
WHATSAPP = "https://wa.me/923055728945"

TABLE = [
    ("A", ".-", "Alpha"), ("B", "-...", "Bravo"), ("C", "-.-.", "Charlie"),
    ("D", "-..", "Delta"), ("E", ".", "Echo"), ("F", "..-.", "Foxtrot"),
    ("G", "--.", "Golf"), ("H", "....", "Hotel"), ("I", "..", "India"),
    ("J", ".---", "Juliett"), ("K", "-.-", "Kilo"), ("L", ".-..", "Lima"),
    ("M", "--", "Mike"), ("N", "-.", "November"), ("O", "---", "Oscar"),
    ("P", ".--.", "Papa"), ("Q", "--.-", "Quebec"), ("R", ".-.", "Romeo"),
    ("S", "...", "Sierra"), ("T", "-", "Tango"), ("U", "..-", "Uniform"),
    ("V", "...-", "Victor"), ("W", ".--", "Whiskey"), ("X", "-..-", "X-ray"),
    ("Y", "-.--", "Yankee"), ("Z", "--..", "Zulu"),
]
DIGITS = [(str(i), c, n) for i, c, n in [
    (1, ".----", "One"), (2, "..---", "Two"), (3, "...--", "Three"),
    (4, "....-", "Four"), (5, ".....", "Five"), (6, "-....", "Six"),
    (7, "--...", "Seven"), (8, "---..", "Eight"), (9, "----.", "Nine"),
    (0, "-----", "Zero")]]
PUNCT = [
    (".", ".-.-.-", "Full stop / period", False), (",", "--..--", "Comma", False),
    ("?", "..--..", "Question mark", False), ("'", ".----.", "Apostrophe", False),
    ("/", "-..-.", "Fraction bar / slash", False), ("(", "-.--.", "Open bracket", False),
    (")", "-.--.-", "Close bracket", False), (":", "---...", "Colon", False),
    (";", "-.-.-.", "Semicolon", False), ("=", "-...-", "Equals / double hyphen", False),
    ("+", ".-.-.", "Plus", False), ("-", "-....-", "Hyphen / minus", False),
    ("_", "..--.-", "Underscore", False), ('"', ".-..-.", "Quotation mark", False),
    ("@", ".--.-.", "Commercial at", False), ("!", "-.-.--", "Exclamation mark", True),
    ("&", ".-...", "Ampersand", True), ("$", "...-..-", "Dollar sign", True),
]

NAV_TOOLS = [
    ("morse-code-to-text", "Morse Code to Text"),
    ("text-to-morse-code", "Text to Morse Code"),
    ("morse-code-chart", "Morse Code Chart & Alphabet"),
    ("morse-code-decoder", "Morse Code Decoder"),
    ("morse-code-encoder", "Morse Code Encoder"),
    ("morse-code-practice", "Morse Code Practice"),
    ("your-name-in-morse-code", "Your Name in Morse Code"),
    ("sos-in-morse-code", "SOS in Morse Code"),
]
TOOL_TABS = [
    ("", "Translator", "Text \u21c4 Morse \u00b7 sound"),
    ("morse-code-to-text", "Morse to Text", "Paste & read"),
    ("text-to-morse-code", "Text to Morse", "Type & hear"),
    ("morse-code-chart", "Chart", "A\u2013Z \u00b7 0\u20139 \u00b7 click to hear"),
    ("morse-code-decoder", "Decoder", "Messy code, cleaned"),
    ("morse-code-encoder", "Encoder", "Breakdown table"),
    ("morse-code-practice", "Practice", "Listen \u00b7 read \u00b7 score"),
    ("your-name-in-morse-code", "Your Name", "Letter cards"),
    ("sos-in-morse-code", "SOS", "Sound \u00b7 light \u00b7 history"),
]
COMPANY = [
    ("about", "About"), ("contact", "Contact"), ("methodology", "Methodology"),
    ("sources", "Sources"), ("privacy", "Privacy Policy"), ("terms", "Terms of Use"),
    ("cookie-policy", "Cookie Policy"), ("disclaimer", "Disclaimer"),
]


def esc(s):
    return html.escape(str(s), quote=True)


def prefix(slug):
    return "" if slug == "" else "../"


def canonical(slug):
    if PLACEHOLDER:
        return "./" if slug == "" else "../" + slug + "/"
    return BASE + "/" + (slug + "/" if slug else "")


def audio_controls(wpm=15, pitch=600):
    return f"""
<div class="controls">
  <div class="control"><label for="wpm">Speed <output id="wpm-out"></output></label>
    <input type="range" id="wpm" min="5" max="40" step="1" value="{wpm}"></div>
  <div class="control"><label for="pitch">Tone pitch <output id="pitch-out"></output></label>
    <input type="range" id="pitch" min="400" max="900" step="10" value="{pitch}"></div>
  <div class="control"><label for="volume">Volume <output id="volume-out"></output></label>
    <input type="range" id="volume" min="10" max="100" step="5" value="70"></div>
  <div class="control"><label for="farnsworth">Letter spacing (Farnsworth) <output id="farnsworth-out"></output></label>
    <input type="range" id="farnsworth" min="5" max="40" step="1" value="{wpm}"></div>
</div>"""


def play_buttons(play_label="Play sound"):
    return f"""
<div class="tool-actions">
  <button type="button" class="btn brass" id="play-btn">{play_label}</button>
  <button type="button" class="btn ghost" id="stop-btn" disabled>Stop</button>
  <button type="button" class="btn ghost" id="repeat-btn" aria-pressed="false">Repeat: off</button>
  <button type="button" class="btn ghost" id="flash-screen-btn">Flash light</button>
  <button type="button" class="btn ghost" id="vibrate-btn">Vibrate</button>
  <button type="button" class="btn ghost" id="wav-btn">Download WAV</button>
  <button type="button" class="btn ghost" id="share-btn">Share link</button>"""


def tool_markup(mode):
    if mode == "translator":
        return f"""
<section class="tool-card" data-mode="translator" aria-label="Morse code translator tool">
 <div class="tool-grid">
  <div class="field"><label for="in-text">Your text <span class="hint">— type or paste English</span></label>
    <textarea id="in-text" placeholder="Type here, for example: Hello world" autocomplete="off">Hello world</textarea></div>
  <div class="field"><label for="out-morse">Morse code <span class="hint">— or type dots and dashes here</span></label>
    <textarea id="out-morse" class="morse-out" placeholder=".... . .-.. .-.. ---" autocomplete="off" spellcheck="false"></textarea></div>
 </div>
 {audio_controls()}
 {play_buttons()}
  <button type="button" class="btn" id="copy-morse">Copy Morse</button>
  <button type="button" class="btn ghost" id="copy-text">Copy text</button>
  <button type="button" class="btn ghost" id="download-btn">Download .txt</button>
  <button type="button" class="btn ghost" id="sample-btn">Load sample</button>
  <button type="button" class="btn ghost" id="clear-btn">Clear</button>
 </div>
 <div class="stats" id="stats" aria-label="Message statistics"></div>
 <p class="privacy-note">Hear it, flash it as a full-screen light (kept slow for safety),
 feel it as vibration on supported phones, repeat it, download it as a WAV sound file,
 or copy a share link — everything is made in your browser; nothing you type is sent anywhere.</p>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
</section>"""
    if mode in ("to-text", "decoder"):
        extra = ""
        if mode == "decoder":
            extra = """
 <p>Cleaned-up version the decoder actually read:
   <span class="mono" id="normalized">—</span></p>"""
        sample = ('<button type="button" class="btn ghost" id="sample-btn">Load sample</button>'
                  if mode == "to-text" else
                  '<button type="button" class="btn ghost" id="normalize-btn">Tidy the Morse</button>')
        return f"""
<section class="tool-card" data-mode="{mode}" aria-label="Morse to text tool">
 <div class="tool-grid">
  <div class="field"><label for="in-morse">Morse code <span class="hint">— spaces between letters, / between words</span></label>
    <textarea id="in-morse" class="morse-out" placeholder=".... . .-.. .-.. --- / .-- --- .-. .-.. -.." autocomplete="off" spellcheck="false">.... . .-.. .-.. --- / .-- --- .-. .-.. -..</textarea></div>
  <div class="field"><label for="out-text">Decoded text</label>
    <textarea id="out-text" readonly placeholder="Your decoded message appears here"></textarea></div>
 </div>{extra}
 <div class="field" style="margin-top:14px"><label for="audio-file">Decode a Morse audio file
   <span class="hint">— WAV, MP3 or other browser-playable recording of clean beeps; processed on your device, never uploaded</span></label>
  <input type="file" id="audio-file" accept="audio/*"></div>
 {audio_controls()}
 {play_buttons()}
  <button type="button" class="btn" id="copy-btn">Copy decoded text</button>
  <button type="button" class="btn ghost" id="tap-btn" aria-label="Tap key: press briefly for a dot, hold for a dash">Tap key (hold = dash)</button>
  {sample}
  <button type="button" class="btn ghost" id="clear-btn">Clear</button>
 </div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
</section>"""
    if mode in ("text-to-morse", "encoder"):
        breakdown = ""
        if mode == "encoder":
            breakdown = """
 <h2 style="margin-top:22px;font-size:1.15rem">Character-by-character breakdown</h2>
 <table><thead><tr><th>Character</th><th>Code</th><th>Spoken as</th></tr></thead>
 <tbody id="breakdown-body"></tbody></table>"""
        return f"""
<section class="tool-card" data-mode="{mode}" aria-label="Text to Morse tool">
 <div class="tool-grid">
  <div class="field"><label for="in-text">Your text</label>
    <textarea id="in-text" placeholder="Type a message, a callsign, a date…" autocomplete="off">Morse code</textarea></div>
  <div class="field"><label for="out-morse">Morse code</label>
    <textarea id="out-morse" class="morse-out" readonly placeholder="Your Morse appears here"></textarea></div>
 </div>
 <div class="controls">
  <div class="control"><label for="word-sep">Word separator</label>
   <select id="word-sep">
     <option value=" / " selected>Slash &nbsp;/&nbsp; (clearest to read)</option>
     <option value="   ">Three spaces (classic written style)</option>
     <option value=" | ">Vertical bar &nbsp;|</option>
   </select></div>
  <div class="control"><label for="wpm">Speed <output id="wpm-out"></output></label>
    <input type="range" id="wpm" min="5" max="40" step="1" value="15"></div>
  <div class="control"><label for="pitch">Tone pitch <output id="pitch-out"></output></label>
    <input type="range" id="pitch" min="400" max="900" step="10" value="600"></div>
  <div class="control"><label for="volume">Volume <output id="volume-out"></output></label>
    <input type="range" id="volume" min="10" max="100" step="5" value="70"></div>
  <div class="control"><label for="farnsworth">Letter spacing (Farnsworth) <output id="farnsworth-out"></output></label>
    <input type="range" id="farnsworth" min="5" max="40" step="1" value="15"></div>
 </div>
 {play_buttons()}
  <button type="button" class="btn" id="copy-btn">Copy Morse</button>
  <button type="button" class="btn ghost" id="download-btn">Download .txt</button>
  <button type="button" class="btn ghost" id="clear-btn">Clear</button>
 </div>
 <div class="stats" id="stats" aria-label="Message statistics"></div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>{breakdown}
</section>"""
    if mode == "chart":
        def cells(rows, extended=False):
            out = []
            for row in rows:
                ch, code, name = row[0], row[1], row[2]
                ext = '<span class="ext">extended sign</span>' if extended and row[3] else ""
                out.append(
                    f'<button type="button" class="chart-cell" data-char="{esc(ch)}" '
                    f'data-code="{code}" data-name="{esc(name)}" '
                    f'aria-label="Play {esc(name)}, code {code}">'
                    f'<span class="ch">{esc(ch)}</span><span><span class="code">{code}</span>'
                    f'<span class="ext">{esc(name)}</span>{ext}</span></button>')
            return "\n".join(out)
        return f"""
<section class="tool-card" data-mode="chart" aria-label="Interactive Morse code chart">
 <div class="field"><label for="chart-search">Find a character
   <span class="hint">— type a letter, a name like “quebec”, or part of a code</span></label>
  <input type="text" id="chart-search" placeholder="Search the chart…" autocomplete="off"></div>
 {audio_controls()}
 <div class="tool-actions"><button type="button" class="btn ghost" id="print-chart-btn">Print chart</button></div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
 <h2 style="font-size:1.15rem">Letters A–Z</h2><div class="chart-grid">{cells(TABLE)}</div>
 <h2 style="font-size:1.15rem">Numbers 0–9</h2><div class="chart-grid">{cells(DIGITS)}</div>
 <h2 style="font-size:1.15rem">Punctuation and signs</h2><div class="chart-grid">{cells(PUNCT, extended=True)}</div>
 <p class="privacy-note">Click any card to hear its code. Alt-click copies the code instead.</p>
</section>"""
    if mode == "practice":
        return f"""
<section class="tool-card" data-mode="practice" aria-label="Morse code practice quiz">
 <div class="controls" style="border:0;padding-top:0;margin-top:0">
  <div class="control"><label for="quiz-kind">Practice type</label>
   <select id="quiz-kind">
     <option value="listen" selected>Listening — hear it, pick it</option>
     <option value="read">Reading — see the code, pick it</option>
   </select></div>
  <div class="control"><label for="quiz-level">Set</label>
   <select id="quiz-level">
     <option value="letters" selected>Letters A–Z</option>
     <option value="digits">Numbers 0–9</option>
     <option value="words">Short words &amp; radio shorthand</option>
   </select></div>
  <div class="control"><label for="wpm">Speed <output id="wpm-out"></output></label>
    <input type="range" id="wpm" min="5" max="40" step="1" value="15"></div>
  <div class="control"><label for="pitch">Tone pitch <output id="pitch-out"></output></label>
    <input type="range" id="pitch" min="400" max="900" step="10" value="600"></div>
  <div class="control"><label for="volume">Volume <output id="volume-out"></output></label>
    <input type="range" id="volume" min="10" max="100" step="5" value="70"></div>
  <div class="control"><label for="farnsworth">Letter spacing (Farnsworth) <output id="farnsworth-out"></output></label>
    <input type="range" id="farnsworth" min="5" max="40" step="1" value="15"></div>
 </div>
 <p id="quiz-prompt" style="font-size:1.1rem;font-weight:600;color:var(--teal2)">Listen, then choose what you heard.</p>
 <div class="quiz-options" id="quiz-options"></div>
 <div class="tool-actions">
  <button type="button" class="btn brass" id="quiz-play">Play again</button>
  <button type="button" class="btn" id="quiz-next">Next question</button>
  <button type="button" class="btn ghost" id="quiz-reveal">Reveal answer</button>
 </div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
 <p><b id="quiz-score">Score 0 / 0 · streak 0</b></p>
</section>"""
    if mode == "name":
        return f"""
<section class="tool-card" data-mode="name" aria-label="Your name in Morse code tool">
 <div class="field"><label for="name-input">Your name</label>
  <input type="text" id="name-input" value="Mansoor" maxlength="60" autocomplete="off"
   placeholder="Type your name…"></div>
 <p class="big-morse" id="name-morse" aria-live="polite">· · ·</p>
 <div class="name-cards" id="name-cards"></div>
 {audio_controls()}
 {play_buttons("Hear my name")}
  <button type="button" class="btn" id="copy-btn">Copy Morse</button>
  <button type="button" class="btn ghost" id="download-btn">Download .txt</button>
 </div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
</section>"""
    if mode == "sos":
        return f"""
<section class="tool-card" data-mode="sos" aria-label="SOS signal player">
 <p class="big-morse" aria-label="SOS: three dots, three dashes, three dots">··· −−− ···</p>
 <div class="signal-lamp" id="sos-lamp" aria-hidden="true"></div>
 <p style="text-align:center;color:var(--muted);margin-top:0">The lamp lights with the tone,
 so you can watch the rhythm as well as hear it.</p>
 {audio_controls(wpm=12)}
 {play_buttons("Play SOS sound")}
  <button type="button" class="btn" id="flash-btn">Flash SOS (light only)</button>
  <button type="button" class="btn ghost" id="copy-btn">Copy ···−−−···</button>
 </div>
 <p class="status" id="tool-status" role="status" aria-live="polite"></p>
 <div class="callout warn"><b>Light sensitivity:</b> the flash is a slow signalling lamp,
 not a strobe, but if flashing light affects you, use the sound only and skip the flash button.
 Never send a real distress signal unless life is genuinely at risk.</div>
</section>"""
    return ""


def header(slug):
    p = prefix(slug)
    root = p or "./"
    items = ""
    for i, (s_, t, styles) in enumerate(TOOL_TABS, 1):
        href = f"{p}{s_}/" if s_ else root
        current = ' aria-current="page"' if s_ == slug else ""
        items += (f'<a href="{href}"{current}><span class="tool-no">{i:02d}</span>'
                  f'<span><span class="tool-name">{esc(t)}</span>'
                  f'<span class="tool-styles">{esc(styles)}</span></span></a>')
    home_btn = "" if slug == "" else f'<a class="header-btn" href="{root}">Home</a>' 
    return f"""<a class="skip" href="#main">Skip to content</a>
<header class="site" data-site-header data-root="{root}" data-search-index="{p}assets/search-index.json?v={ASSET_V}"><div class="header-in">
<a class="logo" href="{root}" aria-label="Morse Code Translator home">
<img class="logo-mark" src="{p}assets/logo.svg" alt="Morse Code Translator logo" width="42" height="42">
<span class="logo-text">Morse Code <span>Translator</span><small>Text \u21c4 Morse \u00b7 with sound</small></span></a>
<nav class="main header-actions" aria-label="Main">
{home_btn}
<span class="tools-menu" data-tools-menu>
<button type="button" class="header-btn" data-tools-button aria-haspopup="true" aria-expanded="false">Tools <span class="tools-chevron" aria-hidden="true">\u25be</span></button>
<span class="tools-dropdown" data-tools-dropdown hidden>{items}</span></span>
<button type="button" class="header-btn search-open" data-search-open aria-haspopup="dialog" aria-expanded="false"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.8-3.8"></path></svg><span class="search-label">Search</span></button>
</nav></div></header>
<div class="search-overlay" data-search-overlay hidden>
<div class="search-panel" data-search-panel role="dialog" aria-modal="true" aria-labelledby="site-search-title">
<div class="search-head"><div><h2 id="site-search-title">Search Morse tools</h2>
<p>Find a tool, a letter, SOS, the chart or a guide.</p></div>
<button type="button" class="search-close" data-search-close aria-label="Close search">\u00d7</button></div>
<form class="search-form" data-search-form role="search">
<div class="search-input-wrap"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.8-3.8"></path></svg>
<label class="sr-only" for="site-search-input">Search this site</label>
<input class="search-input" id="site-search-input" data-search-input type="search" autocomplete="off" placeholder="Try \u201csos\u201d, \u201cchart\u201d, \u201cname\u201d or \u201cdecoder\u201d" aria-controls="site-search-results"></div>
<button type="submit" class="btn brass search-submit">Search</button></form>
<p class="search-status" data-search-status role="status" aria-live="polite"></p>
<div class="search-results" id="site-search-results" data-search-results role="listbox" aria-label="Search results"></div>
<p class="search-hint">Use <kbd>\u2191</kbd> <kbd>\u2193</kbd> and <kbd>Enter</kbd>, or press <kbd>Ctrl</kbd>+<kbd>K</kbd> anywhere to search.</p>
</div></div>"""


def tool_tabs(slug):
    """Pill tabs (Small Text design) linking every tool, current one active."""
    p = prefix(slug)
    tabs = ""
    for s_, t, _styles in TOOL_TABS:
        href = f"{p}{s_}/" if s_ else (p or "./")
        sel = "true" if s_ == slug else "false"
        tabs += (f'<a class="tab" role="tab" aria-selected="{sel}" '
                 f'href="{href}">{esc(t)}</a>')
    return f'<nav class="tabs" role="tablist" aria-label="Morse tools">{tabs}</nav>'


# Contact icon buttons replicated exactly from PakPortalOnline (live site,
# checked 2026-12-26): 48px circles, 24px icons, email blue #2563eb,
# WhatsApp green #25d366, call white with dark icon. Email button uses the
# operator's real Gmail address (no domain support address exists yet).
WA_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" '
           'width="24" height="24"><path d="M21 11.5a8.5 8.5 0 0 1-12.36 7.56L3 21l1.99-5.45'
           'A8.5 8.5 0 1 1 21 11.5Z"></path><g transform="translate(7.1 7.1) scale(0.41)" '
           'fill="currentColor" stroke="none"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 '
           '19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.79 19.79 0 0 1 2.12 4.18 2 2 0 0 1 '
           '4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 '
           '16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 '
           '16.92Z"></path></g></svg>')
CALL_ICON = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false" '
             'width="24" height="24"><path d="M6.62 10.79a15.05 15.05 0 0 0 6.59 6.59l2.2-2.2a1 '
             '1 0 0 1 1.02-.24c1.12.37 2.33.57 3.57.57a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1C10.4 '
             '21 3 13.6 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1'
             '-.25 1.02l-2.2 2.2Z"></path></svg>')

MAIL_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" '
             'width="24" height="24"><rect x="2.5" y="5" width="19" height="14" rx="2.5"></rect>'
             '<path d="m3.5 7 8.5 6 8.5-6"></path></svg>')
EMAIL = "mansoorchaudary71@gmail.com"


def contact_icons(style=""):
    return f"""<span class="contact-btns"{style}>
<a class="email contact-icon-btn" href="mailto:{EMAIL}" aria-label="Email {EMAIL}" title="Email {EMAIL}">{MAIL_ICON}</a>
<a class="wa contact-icon-btn" href="{WHATSAPP}" target="_blank" rel="noopener noreferrer" aria-label="WhatsApp {PHONE_DISPLAY}" title="WhatsApp {PHONE_DISPLAY}">{WA_ICON}</a>
<a class="tel contact-icon-btn" href="tel:{PHONE_TEL}" aria-label="Call {PHONE_DISPLAY}" title="Call {PHONE_DISPLAY}">{CALL_ICON}</a></span>"""


def footer(slug):
    p = prefix(slug)
    tools = "".join(f'<a href="{p}{s}/">{esc(t)}</a>' for s, t in NAV_TOOLS)
    company = "".join(f'<a href="{p}{s}/">{esc(t)}</a>' for s, t in COMPANY)
    return f"""<footer class="site"><div class="wrap">
<div class="footer-grid">
<div><div class="footer-brand"><img class="footer-logo" src="{p}assets/logo.svg" alt="Morse Code Translator logo" width="44" height="44"><h3>Morse Code Translator</h3></div>
<p style="color:#c6cfe8;margin:0 0 10px">Free text ⇄ Morse conversion with sound,
built to the international standard and running entirely on your device.</p>
<p class="dotdash" aria-hidden="true">· − · −</p>
{contact_icons(' style="margin:12px 0 0"')}</div>
<div><h3>Tools</h3>{tools}</div>
<div><h3>Site</h3>{company}</div>
<div><h3>Start here</h3>
<a href="{p or './'}">Morse Code Translator</a>
<a href="{p}sos-in-morse-code/">SOS in Morse Code</a>
<a href="{p}your-name-in-morse-code/">Your Name in Morse Code</a>
<a href="{p}sources/">Sources &amp; standard</a></div>
</div>
<div class="footer-note">
<span>© 2026 Muhammad Mansoor Haidar</span>
<span>Character set: ITU-R Recommendation M.1677-1</span>
<span>No account · No upload · Works offline once loaded</span>
</div></div></footer>
<div class="cookie-bar" id="cookie-bar" role="region" aria-label="Cookie notice" hidden>
<p>This site uses Google Analytics cookies to understand visits. Typefaces load from Google Fonts.
See the <a href="{p}cookie-policy/">cookie policy</a>.</p>
<div class="cookie-btns"><button type="button" class="btn small" id="cookie-accept">Accept</button>
<button type="button" class="btn small ghost" id="cookie-decline">Decline</button></div></div>
<script>(function(){{var k="morse-cookie-consent";try{{if(localStorage.getItem(k))return;}}catch(e){{}}
var bar=document.getElementById("cookie-bar");bar.hidden=false;
function choose(v){{try{{localStorage.setItem(k,v);}}catch(e){{}}bar.hidden=true;}}
document.getElementById("cookie-accept").addEventListener("click",function(){{choose("accepted");}});
document.getElementById("cookie-decline").addEventListener("click",function(){{choose("declined");}});}})();</script>"""


CARD_META = {
    "": ("Both directions, with sound", "Text \u21c4 Morse", ".... . .-.. .-.. ---", "HELLO \u00b7 EXAMPLE",
         "A historic telegraph key used to send Morse code by hand", "Open tool"),
    "morse-code-to-text": ("Dots and dashes into words", "Paste & read", "HELLO", ".... . .-.. .-.. ---",
         "A wireless operator sending messages from a ship radio room", "Open tool"),
    "text-to-morse-code": ("Your words into code", "Type & hear", "-- --- .-. ... .", "MORSE \u00b7 EXAMPLE",
         "Writing a message by hand before turning it into Morse code", "Open tool"),
    "morse-code-chart": ("Every letter, number and sign", "A\u2013Z \u00b7 0\u20139", ".- -... -.-.", "A B C \u00b7 EXAMPLE",
         "A printed Morse code alphabet chart from a 1911 telegraph reference", "Open chart"),
    "morse-code-decoder": ("Messy code, cleaned up", "Normalises input", "CQ", "-.-. --.- \u00b7 EXAMPLE",
         "A vintage radio receiver with a tuning dial for receiving Morse signals", "Open tool"),
    "morse-code-encoder": ("Character-by-character breakdown", "Breakdown table", ".--. .- .-. .. ...", "PARIS \u00b7 EXAMPLE",
         "A Victorian telegraph key and relay from the 1860s", "Open tool"),
    "morse-code-practice": ("Listening and reading drills", "Score & streak", "...-", "V \u00b7 EXAMPLE",
         "A radio listener wearing headphones at an early regenerative receiver in 1922", "Practise"),
    "your-name-in-morse-code": ("Letter cards for your name", "Copy \u00b7 download", ". -- -- .-", "EMMA \u00b7 EXAMPLE",
         "An engraved bracelet, the kind of keepsake a name in Morse code is made for", "Try it"),
    "sos-in-morse-code": ("Sound, light and real history", "Distress signal", "...---...", "SOS \u00b7 EXAMPLE",
         "An Aldis signal lamp used to flash Morse code messages", "Open tool"),
    "contact": ("WhatsApp and phone details", "Message us", "WhatsApp", "FASTEST REPLY",
         "An old wall-mounted telephone in a house interior", "Contact"),
}


def related(slug, items):
    """Keep Going, redesigned video-style (27 Dec): eyebrow pill, two-tone
    heading, numbered alternating lavender/cream cards, photo clip-reveal
    (odd right-to-left, even left-to-right), outlined tags, Open Tool pill.
    Sits BELOW the FAQ section on every page (27 Dec order): tool first,
    then article content, then FAQ, then these three Keep Going cards."""
    p = prefix(slug)
    cards = ""
    # Keep Going carries only 2-3 tools related to this specific page
    # (27 Dec order) — never the full tool list.
    for i, (s, t, d) in enumerate(items[:3], 1):
        sub, badge, example, ex_label, alt, cta = CARD_META.get(
            s, ("Morse code tool", "Free tool", "\u00b7 \u2212", "EXAMPLE", t, "Open tool"))
        img = "translator" if s == "" else s
        # Card photos are external WebP files (speed, 2026-12-30): the
        # deploy workflow materialises assets/cards/*.webp from
        # scripts/cards-data.json (text-only push cannot carry binaries),
        # so pages stay light and loading="lazy" actually defers them.
        img_src = f"{p}assets/cards/{img}.webp"
        href = f"{p}{s}/" if s else (p or "./")
        side = "from-left" if i % 2 == 1 else "from-right"
        cards += f"""<article class="keep-card reveal {side}" style="--d:{(i - 1) * 0.12:.2f}s">
<div class="keep-photo"><img src="{img_src}" alt="{esc(alt)}" width="640" height="400" loading="lazy" decoding="async">
<span class="keep-no" aria-hidden="true">{i:02d}</span>
<span class="keep-badge">{esc(badge)}</span>
<span class="keep-example"><b>{esc(example)}</b><small>{esc(ex_label)}</small></span></div>
<div class="keep-body"><h3>{esc(t)}</h3><p class="keep-sub">{esc(sub)}</p>
<p class="keep-desc">{esc(d)}</p>
<span class="ptags"><span class="ptag">{esc(badge)}</span><span class="ptag">Free · in-browser</span></span>
<div class="keep-btns"><a class="keep-cta" href="{href}">{esc(cta)} <span class="arr">\u2192</span></a></div></div></article>"""
    return f"""<aside class="keep-going" id="keep-going" aria-label="Related tools"><div class="wrap">
<p class="eyebrow reveal">Keep going</p>
<h2 class="two-tone reveal">More tools, <span class="lime">same signal</span></h2>
<div class="related">{cards}</div></div></aside>"""


def signal_board(slug):
    """New creative section below the content, where Keep Going used to sit
    (27 Dec): dark navy signal board, scrolling alphabet ticker, three
    numbered next-step cards in the video tab style."""
    p = prefix(slug)
    steps = [
        ("morse-code-chart", "Read it", "Every letter, number and sign on one chart — click any row to hear it.",
         "A\u2013Z \u00b7 0\u20139", ".- -... -.-."),
        ("morse-code-practice", "Hear it", "Listening and reading drills that turn chart knowledge into instant recognition.",
         "Score & streak", "...-"),
        ("your-name-in-morse-code", "Make it yours", "Turn a name into letter cards you can copy, download or engrave.",
         "Copy \u00b7 download", ". -- -- .-"),
        ("sos-in-morse-code", "Know the signal", "SOS with sound and light, and the real history behind three letters.",
         "Distress signal", "...---..."),
    ]
    picks = [s for s in steps if s[0] != slug][:3]
    cards = ""
    for i, (s, t, d, badge, example) in enumerate(picks, 1):
        side = "from-left" if i % 2 == 1 else "from-right"
        cards += f"""<a class="signal-card reveal {side}" style="--d:{(i - 1) * 0.12:.2f}s" href="{p}{s}/">
<span class="signal-no">{i:02d}</span>
<span class="signal-body"><h3>{esc(t)}</h3><p>{esc(d)}</p>
<span class="ptags"><span class="ptag">{esc(badge)}</span></span>
<span class="more">Open Tool <span class="arr">\u2192</span></span></span>
<span class="signal-example mono" aria-hidden="true">{esc(example)}</span></a>"""
    ticker = " \u00b7 ".join(f"{ch} {code}" for ch, code, _n in TABLE)
    return f"""<section class="signal-board" aria-label="Next steps"><div class="wrap">
<p class="eyebrow reveal">The signal board</p>
<h2 class="two-tone reveal">One code, <span class="lime">three ways in</span></h2>
<div class="ticker" aria-hidden="true"><div class="ticker-track"><span>{esc(ticker)}</span><span>{esc(ticker)}</span></div></div>
<div class="signal-grid">{cards}</div>
</div></section>"""


def tools_rows():
    """Numbered alternating tool rows (Small Text tab design), homepage only."""
    by_slug = {pg["slug"]: pg for pg in PAGES}
    rows = ""
    for i, (s_, t, styles) in enumerate(TOOL_TABS, 1):
        sub, badge, example, _lbl, alt, _cta = CARD_META[s_]
        img = "translator" if s_ == "" else s_
        img_src = f"assets/cards/{img}.webp"
        href = f"{s_}/" if s_ else "./"
        side = "from-left" if i % 2 == 1 else "from-right"
        desc = by_slug[s_]["desc"] if s_ in by_slug else sub
        rows += f"""<a class="numrow reveal {side}" href="{href}">
<span class="no">{i:02d}</span>
<span class="photo"><img src="{img_src}" alt="{esc(alt)}" width="640" height="400" loading="lazy" decoding="async"><span class="sample mono">{esc(example)}</span></span>
<span class="body"><h3>{esc(t)}</h3><p>{esc(desc)}</p>
<span class="ptags"><span class="ptag">{esc(badge)}</span><span class="ptag">{esc(styles)}</span></span>
<span class="more">Open Tool <span class="arr">\u2192</span></span></span></a>"""
    return f"""<section class="tools-section"><div class="wrap">
<p class="eyebrow reveal">All 9 tools</p>
<h2 class="two-tone reveal">Every Morse tool, <span class="lime">one tap away</span></h2>
<div class="rows-list">{rows}</div></div></section>"""


def render(page):
    slug = page["slug"]
    p = prefix(slug)
    title, desc = page["title"], page["desc"]
    logo_url = f"{p}icon-512.png" if PLACEHOLDER else f"{BASE}/icon-512.png"
    og_url_schema = (f"{p}assets/og-image.png" if PLACEHOLDER
                     else f"{BASE}/assets/og-image.png")
    schemas = [{
        "@context": "https://schema.org", "@type": "WebSite",
        "name": "Morse Code Translator",
        "logo": {"@type": "ImageObject", "url": logo_url},
        "image": og_url_schema,
        **({} if PLACEHOLDER else {"url": BASE + "/"}),
    }, {
        "@context": "https://schema.org",
        "@type": page.get("schema_type", "WebPage"), "name": title,
        "description": desc, "dateModified": DATE, "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "name": "Morse Code Translator"},
        "author": {"@type": "Person", "name": "Muhammad Mansoor Haidar"},
        "primaryImageOfPage": {"@type": "ImageObject", "url": og_url_schema},
        **({} if PLACEHOLDER else {"url": canonical(slug)}),
    }]
    if page.get("mode"):
        schemas.append({
            "@context": "https://schema.org", "@type": "WebApplication",
            "name": page["h1"], "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "Web", "browserRequirements": "Requires JavaScript",
            "image": og_url_schema,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "author": {"@type": "Person", "name": "Muhammad Mansoor Haidar"},
        })
    if page.get("faqs"):
        schemas.append({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in page["faqs"]],
        })
    crumbs = [("Home", p or "./")]
    if slug:
        crumbs.append((page["h1"], "./"))
    schemas.append({
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n,
             **({} if PLACEHOLDER else
                {"item": BASE + "/" + (slug + "/" if i and slug else "")})}
            for i, (n, _) in enumerate(crumbs)],
    })
    schema_html = "\n".join(
        '<script type="application/ld+json">' +
        json.dumps(s, ensure_ascii=False) + "</script>" for s in schemas)
    crumb_html = ""
    if slug and slug != "404":
        crumb_html = (f'<nav class="crumbs" aria-label="Breadcrumb">'
                      f'<a href="{p}">Home</a> › <span aria-current="page">{esc(page["h1"])}</span></nav>')
    faq_html = ""
    if page.get("faqs"):
        items = "".join(
            f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>"
            for q, a in page["faqs"])
        faq_html = f'<section class="faq"><h2>{esc(page.get("faq_heading", "Questions, answered"))}</h2>{items}</section>'
    og_url = "" if PLACEHOLDER else f'\n<meta property="og:url" content="{canonical(slug)}">'
    og_img = ("" if PLACEHOLDER else
              f'\n<meta property="og:image" content="{BASE}/assets/og-image.png">'
              f'\n<meta property="og:image:type" content="image/png">'
              f'\n<meta property="og:image:width" content="1200">'
              f'\n<meta property="og:image:height" content="630">'
              f'\n<meta property="og:image:alt" content="Morse Code Translator — text to Morse and Morse to text with sound">')
    tool = (tool_tabs(slug) + tool_markup(page["mode"])) if page.get("mode") else ""
    scripts = (f'\n<script src="{p}assets/morse.js?v={ASSET_V}"></script>'
               f'\n<script src="{p}assets/tool.js?v={ASSET_V}"></script>') if page.get("mode") else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="msvalidate.01" content="6FF77B7CED51C6F24DEDBF1ED1C37473"><script async src="https://www.googletagmanager.com/gtag/js?id=G-30Y0ZNKQ3K"></script><script>window.dataLayer=window.dataLayer||[];window.gtag=function(){{dataLayer.push(arguments);}};gtag('js',new Date());gtag('config','G-30Y0ZNKQ3K');</script>
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="author" content="Muhammad Mansoor Haidar">
<link rel="canonical" href="{canonical(slug)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Morse Code Translator">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">{og_url}{og_img}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">\n<meta name="twitter:image" content="{BASE}/assets/og-image.png">\n<meta name="twitter:image:alt" content="Morse Code Translator — text to Morse and Morse to text with sound">
<meta name="theme-color" content="#171e3d">
<link rel="icon" href="{p}favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="48x48" href="{p}icon-48.png">
<link rel="icon" type="image/png" sizes="96x96" href="{p}icon-96.png">
<link rel="icon" type="image/png" sizes="192x192" href="{p}icon-192.png">
<link rel="icon" href="{p}assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" sizes="180x180" href="{p}apple-touch-icon.png">
<link rel="manifest" href="{p}manifest.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p}assets/style.css?v={ASSET_V}">
{schema_html}
</head>
<body>
{header(slug)}
<div class="hero"><div class="wrap">
{crumb_html}
<h1>{esc(page["h1"])}</h1>
<p class="lede">{esc(page["lede"])}</p>
{f'<p class="updated">Last updated: 28 December 2026 · Operated by Muhammad Mansoor Haidar</p>' if page.get("company") else ""}
{tool}
<div class="hero-stats" aria-label="Site facts">
<div><b>9</b><span>free Morse tools</span></div>
<div><b>A–Z · 0–9</b><span>full character chart</span></div>
<div><b>5–40</b><span>WPM sound playback</span></div>
<div><b>···−−−···</b><span>SOS, explained properly</span></div>
</div>
</div></div>
{tools_rows() if slug == "" else ""}
<main id="main"><div class="wrap">
{page["body"]}
{faq_html}
</div></main>
{related(slug, page.get("related", [])) if page.get("related") else ""}
{"" if page.get("mode") or slug in ("", "404") else signal_board(slug)}
{footer(slug)}{scripts}
<script src="{p}assets/header.js?v={ASSET_V}"></script>
</body>
</html>
"""


PAGES = []

PAGES.append(dict(
    slug="", mode="translator",
    title="Morse Code Translator — Text to Morse & Back, with Sound",
    desc="Translate text to Morse code and Morse code back to text, then hear it played aloud. Free, instant, private — everything runs in your browser.",
    h1="Morse Code Translator",
    lede="A Morse Code Translator converts ordinary text into Morse code and Morse code back into readable text. Enter letters, numbers, or punctuation to encode a message using dots and dashes, or paste an existing Morse sequence to decode it. This free online converter makes translating messages quick and helps you understand how International Morse Code works.",
    body="""
<h2>How to use the Morse Code Translator</h2>
<p>You can use the translator in two directions: text to Morse code (encoding) and Morse
code to text (decoding). There is no convert button — both boxes update as you type.</p>
<ol>
<li><b>Enter your text or code.</b> Type a word, sentence, number, or supported
punctuation mark in the text box. For decoding, type or paste dots and dashes in the
Morse box, with spaces between letters.</li>
<li><b>Read the result.</b> The other box fills in instantly — the Morse sequence when
you encode, the readable message when you decode.</li>
<li><b>Listen to it.</b> Press Play sound and adjust the speed (5–40 words per minute)
and tone pitch until the rhythm is comfortable.</li>
<li><b>Copy or download.</b> Copy the Morse or the text, or save the message as a text
file for practice, communication, or reference.</li>
</ol>
<p>The translator uses International Morse Code, the standard system for representing
letters and numbers with short and long signals.</p>

<h2>Worked Morse code translation examples</h2>
<p>Here are some common examples showing how ordinary text becomes Morse code.</p>
<table><thead><tr><th>Text input</th><th>Morse code output</th></tr></thead><tbody>
<tr><td>A</td><td class="mono">.-</td></tr>
<tr><td>B</td><td class="mono">-...</td></tr>
<tr><td>C</td><td class="mono">-.-.</td></tr>
<tr><td>E</td><td class="mono">.</td></tr>
<tr><td>S</td><td class="mono">...</td></tr>
<tr><td>O</td><td class="mono">---</td></tr>
<tr><td>SOS</td><td class="mono">... --- ...</td></tr>
<tr><td>HI</td><td class="mono">.... ..</td></tr>
<tr><td>CAT</td><td class="mono">-.-. .- -</td></tr>
<tr><td>HELLO</td><td class="mono">.... . .-.. .-.. ---</td></tr>
<tr><td>123</td><td class="mono">.---- ..--- ...--</td></tr>
</tbody></table>
<h3>Example 1: translate HELLO into Morse code</h3>
<p>Input <b>HELLO</b> gives <span class="mono">.... . .-.. .-.. ---</span>. Each letter
has its own combination of dots and dashes, and spaces separate individual letters.</p>
<h3>Example 2: decode Morse code into text</h3>
<p>Input <span class="mono">.... . .-.. .-.. ---</span> gives <b>HELLO</b>. The
translator reads each Morse group separately and matches it with the corresponding
alphabet letter.</p>
<h3>Example 3: translate SOS</h3>
<p>Input <b>SOS</b> gives <span class="mono">... --- ...</span>. SOS is a well-known
international distress signal. It is transmitted as one continuous Morse sequence,
<span class="mono">...---...</span>, with no letter gaps between its three letters —
the spaced version is only how it is written for readability.</p>

<h2>Common Morse code mistakes to avoid</h2>
<p>Morse code is simple once you understand its spacing and timing. Most translation
errors happen because users mix up letter boundaries, word boundaries, or dot-and-dash
patterns.</p>
<h3>1. Mixing up dots and dashes</h3>
<p>A dot (dit) represents a short signal, while a dash (dah) represents a longer signal.
Reversing their order changes the letter completely: E is <span class="mono">.</span>,
T is <span class="mono">-</span>, A is <span class="mono">.-</span> and N is
<span class="mono">-.</span></p>
<h3>2. Forgetting spaces between letters</h3>
<p>Each letter needs a clear boundary when Morse code is written as text. Without
separators, a decoder may not know where one character ends and another begins.
<span class="mono">.... . .-.. .-.. ---</span> reads clearly as HELLO; squashed into
<span class="mono">......-...-..---</span> it is hard to split back into letters.</p>
<h3>3. Using incorrect word separators</h3>
<p>Spaces between letters and spaces between words serve different purposes. In written
Morse code, a slash (<span class="mono">/</span>) is commonly used to represent a word
space: <span class="mono">.... .. / - .... . .-. .</span> translates to HI THERE. When
sending by sound or light there is no slash symbol — you simply pause longer.</p>
<h3>4. Confusing International and other Morse systems</h3>
<p>International Morse Code is used for standard English letters, numbers, and common
punctuation. Historical American Morse Code and other specialized conventions have
differences. Always use the correct system for your intended message.</p>
<h3>5. Assuming every symbol has a Morse equivalent</h3>
<p>Not every special character or emoji has a standard International Morse Code
representation. This translator names any character it cannot encode in the status line
instead of quietly turning it into something wrong.</p>

<h2>Related Morse code topics</h2>
<p>Morse code connects several useful skills and reference tools. These related topics
can help you move beyond basic translation.</p>
<h3><a href="morse-code-encoder/">Morse code encoder</a></h3>
<p>A Morse code encoder converts ordinary text into dots and dashes, with a
character-by-character breakdown. It is useful when preparing messages, learning
character patterns, or creating signals for practice. For a plain one-way conversion,
the <a href="text-to-morse-code/">text to Morse code</a> page does the same job without
the breakdown.</p>
<h3><a href="morse-code-decoder/">Morse code decoder</a></h3>
<p>A Morse code decoder performs the reverse operation. It reads a sequence of dots and
dashes — tidying up messy spacing and dot variants first — and converts recognized
patterns into letters, numbers, and punctuation. The simpler
<a href="morse-code-to-text/">Morse code to text</a> page is there for quick pastes.</p>
<h3><a href="morse-code-chart/">Morse code alphabet chart</a></h3>
<p>An alphabet chart provides a quick reference for every International Morse Code
letter, number and sign — click any character on that page to hear it. A few to start
with: A <span class="mono">.-</span>, B <span class="mono">-...</span>,
C <span class="mono">-.-.</span>, M <span class="mono">--</span>,
R <span class="mono">.-.</span>, S <span class="mono">...</span>,
T <span class="mono">-</span>, Z <span class="mono">--..</span></p>
<h3>Morse code numbers and punctuation</h3>
<p>International Morse Code includes all ten digits and commonly used punctuation.
Numbers use five-symbol patterns: 0 is <span class="mono">-----</span>, 1 is
<span class="mono">.----</span>, 5 is <span class="mono">.....</span> and 9 is
<span class="mono">----.</span> Common punctuation includes the period
(<span class="mono">.-.-.-</span>), comma (<span class="mono">--..--</span>), and
question mark (<span class="mono">..--..</span>).</p>
<h3><a href="morse-code-practice/">Morse code practice</a></h3>
<p>Regular practice helps you recognize patterns without counting individual dots and
dashes. Start with short words, then move to sentences and numbers. Listening to Morse
signals is also useful because experienced operators recognize sounds rather than
mentally reading symbols. Trying <a href="your-name-in-morse-code/">your name in Morse
code</a> is a friendly first exercise.</p>
<h3><a href="sos-in-morse-code/">SOS in Morse code</a></h3>
<p>SOS is the internationally recognized distress signal in Morse code. Its pattern is
three dots, three dashes, and three dots (<span class="mono">...---...</span>). When
written for readability, the three letters may be shown separately as
<span class="mono">... --- ...</span></p>
<h3>Morse code in amateur radio</h3>
<p>Amateur radio operators, also called ham radio operators, use Morse code for
communication. It is often called CW, meaning continuous wave. Operators may also use
prosigns and Q-codes as standardized communication shortcuts.</p>
<p>Use the Morse Code Translator above to encode messages, decode signals, and practice
International Morse Code.</p>
""",
    faqs=[
        ("What is a Morse Code Translator?",
         "A Morse Code Translator is an online tool that converts written text into Morse code and Morse code into readable text. It uses combinations of short signals (dots or dits) and long signals (dashes or dahs) to represent characters. It is useful for learning, decoding messages, and understanding radio communication."),
        ("How do you translate text into Morse code?",
         "Type your message into the text box of the translator. The tool replaces each supported letter, number, or punctuation mark with its International Morse Code pattern as you type. For example, the word CAT becomes -.-. .- -. You can then copy the converted sequence or press play to hear it."),
        ("How do you decode Morse code into English?",
         "Paste the Morse sequence into the Morse box. Separate individual letters with spaces and use a slash to indicate word boundaries. For example, ... --- ... represents SOS. The decoder identifies each pattern and converts it into its corresponding character."),
        ("What do dots and dashes mean in Morse code?",
         "Dots and dashes represent short and long signals. A dot is one basic time unit, while a dash lasts three time units. The gap between elements of the same letter is one unit, between letters is three units, and between words is seven units in standard timing."),
        ("Is Morse code still used today?",
         "Yes. Morse code is still used in amateur radio, training, signaling, and some specialized communication applications. Radio operators can transmit it using sound, light, or other signals. Its simplicity makes it useful in situations where short and long signals can be distinguished reliably."),
        ("How fast can someone send Morse code?",
         "Morse code speed is measured in WPM (words per minute). The PARIS standard is commonly used to calculate this speed because it provides a consistent reference word. Beginners often start slowly and increase their speed as they improve recognition and timing."),
    ],
    faq_heading="Frequently asked questions",
    related=[("morse-code-chart", "Morse Code Chart & Alphabet", "Every letter, number and sign on one page — click to hear each one."),
             ("morse-code-practice", "Morse Code Practice", "Listening and reading drills with a running score."),
             ("sos-in-morse-code", "SOS in Morse Code", "The distress signal: sound, light, and the real history.")],
))


PAGES.append(dict(
    slug="morse-code-to-text", mode="to-text",
    title="Morse Code to Text — Convert Dots & Dashes to Text",
    desc="Paste Morse code and read it as plain text instantly. Handles slashes, extra spaces and common dot/dash variants, and flags any group it cannot decode.",
    h1="Morse Code to Text",
    lede="Morse code to text conversion changes a sequence of dots and dashes into readable letters, numbers, and punctuation. Enter a Morse code message into the converter below to decode it into English. Use spaces between letters and a slash between words so each character can be identified correctly.",
    body="""
<h2>How to convert Morse code to text</h2>
<p>There is no convert button to hunt for — the decoded text updates live as you
type or paste.</p>
<ol>
<li><b>Copy the Morse code</b> — from a puzzle, a message, a photograph of an
engraving, wherever it lives.</li>
<li><b>Paste it into the Morse box.</b> The sample already loaded reads HELLO WORLD;
replace it with your own code and watch the text box follow.</li>
<li><b>Keep spaces between letters.</b> Each group between spaces is read as one
character, so the spacing is what tells the decoder where letters end.</li>
<li><b>Separate words with a slash.</b> Write <span class="mono">/</span> between words
— three spaces, a vertical bar or a line break work too.</li>
<li><b>Read, copy or listen.</b> Copy the decoded text, or press Play sound to hear
it at 5–40 words per minute.</li>
</ol>
<p>Do not remove the spaces between characters: without separators, the same dots and
dashes form different letters when grouped differently.</p>

<h2>Morse code to text examples</h2>
<p>Paste any of these into the box above to see the conversion happen.</p>
<table><caption>Examples — spaces separate letters, a slash separates words</caption>
<thead><tr><th>Morse code input</th><th>Text output</th></tr></thead>
<tbody>
<tr><td class="code">.... . .-.. .-.. ---</td><td>HELLO</td></tr>
<tr><td class="code">... --- ...</td><td>SOS</td></tr>
<tr><td class="code">.-- --- .-. .-.. -..</td><td>WORLD</td></tr>
<tr><td class="code">- .... .- -. -.- ...</td><td>THANKS</td></tr>
<tr><td class="code">--. --- --- -..</td><td>GOOD</td></tr>
<tr><td class="code">..--- ----- ..--- -....</td><td>2026</td></tr>
<tr><td class="code">.... .. / - .... . .-. .</td><td>HI THERE</td></tr>
</tbody></table>
<h3>Example 1: decode HELLO</h3>
<p>Input <span class="mono">.... . .-.. .-.. ---</span> gives <b>HELLO</b>:
<span class="mono">....</span> is H, <span class="mono">.</span> is E,
<span class="mono">.-..</span> is L twice, <span class="mono">---</span> is O.</p>
<h3>Example 2: decode SOS</h3>
<p>Input <span class="mono">... --- ...</span> gives <b>SOS</b>, the international
distress signal. Sent for real it is one continuous sequence,
<span class="mono">...---...</span>, with no letter gaps — typed that way here it shows
as an unknown group, because written decoding needs the spaces. The
<a href="../sos-in-morse-code/">SOS page</a> plays the continuous version.</p>
<h3>Example 3: decode a message with two words</h3>
<p>Input <span class="mono">.... .. / - .... . .-. .</span> gives <b>HI THERE</b> —
the slash keeps the words apart instead of joining every letter into one string.</p>

<h2>Common Morse code conversion mistakes</h2>
<p>Check these common mistakes before blaming the message.</p>
<ul>
<li><b>Missing spaces between letters</b> — groups fuse and character boundaries
vanish.</li>
<li><b>The wrong word separator.</b> A slash is clearest; wide spaces, bars and line
breaks are accepted here too.</li>
<li><b>Confusing dots with dashes.</b> A dot (dit) is short, a dash (dah) long;
changing one symbol changes the character.</li>
<li><b>Spaces inside a letter.</b> Splitting one character into two groups turns it
into two wrong letters.</li>
<li><b>Copying slips.</b> One dropped dot changes the letter. Unknown groups show as
� and are named under the boxes.</li>
<li><b>Assuming one meaning.</b> Unspaced code is genuinely ambiguous — context, not
software, has to settle it.</li>
</ul>

<h2>Messy code, unknown groups and capitals</h2>
<p>Real-world Morse arrives untidy — bullet points for dots, long dashes from a
jewellery listing, underscores for hyphens. This decoder normalises those variants
before reading, so copied code usually works as pasted. For seriously messy pastes, the
<a href="../morse-code-decoder/">decoder page</a> shows the cleaned version it read.</p>
<p>A group matching no character — seven dots in a row, say — prints � rather than a
guess, because a guessed letter can flip a message's meaning. Usually a space is
missing: insert one and the group resolves into two letters. The
<a href="../morse-code-chart/">chart</a> shows which letters sit one symbol away.
Output is in capitals because Morse has no upper and lower case.</p>

<h2>Related Morse code tools and topics</h2>
<h3><a href="../">Morse code translator</a></h3>
<p>The two-way version — text to Morse and back in the same pair of boxes, with
sound.</p>
<h3><a href="../morse-code-encoder/">Morse code encoder</a></h3>
<p>The reverse operation, with a character-by-character breakdown. The plainer
<a href="../text-to-morse-code/">text to Morse code</a> page suits quick conversions;
<a href="../your-name-in-morse-code/">your name in Morse code</a> is a friendly first
message.</p>
<h3><a href="../morse-code-chart/">Morse code alphabet chart</a></h3>
<p>Every pattern for A to Z, numbers 0 to 9 and common punctuation, each card
playable — for checking one character instead of a whole message.</p>
<h3><a href="../morse-code-practice/">Morse code practice</a></h3>
<p>Recognise patterns without checking a chart: short words first, then longer
messages. Speed is measured in WPM against the PARIS standard.</p>
<h3>Morse code in amateur radio, and where it came from</h3>
<p>Developed for the electric telegraph — Samuel Morse and Alfred Vail shaped its
early form — International Morse Code is still used in amateur (ham) radio as CW,
continuous wave, with prosigns and Q-codes as shorthand and beacons sending
identification. Sound, light or radio can all carry the same dots and dashes.</p>
<p>Paste your dots-and-dashes sequence into the converter above to decode Morse code
into readable text.</p>
""",
    faqs=[
        ("How do I convert Morse code to text?",
         "Paste the Morse code sequence into the Morse box above. Keep spaces between letters and use a slash between words, and the decoded message appears in the text box as you type — there is no convert button. If the result contains � symbols, check the groups named under the boxes."),
        ("What do spaces mean in Morse code?",
         "In written Morse code, spaces separate individual characters so the decoder can identify each letter or number. A slash, three spaces or a line break marks the gap between words. Correct spacing is essential because a continuous string of dots and dashes can be ambiguous."),
        ("Can Morse code be translated into numbers?",
         "Yes. International Morse Code includes patterns for all ten digits, from 0 to 9. For example, ..... represents 5, while ----- represents 0. This converter decodes digits along with letters and supported punctuation."),
        ("Can I decode Morse code without knowing the alphabet?",
         "Yes. You do not need to memorise the Morse code alphabet to decode a message. Enter the correctly formatted sequence and the converter matches each dots-and-dashes pattern to its character. An alphabet chart can help you learn the patterns over time."),
        ("Why is my Morse code translation incorrect?",
         "Incorrect output usually comes from missing spaces, misplaced dots or dashes, or a group that matches no character. Check that every letter is separated properly and word separators are clear, and compare unfamiliar patterns with an International Morse Code chart."),
        ("Is Morse code still used for communication?",
         "Yes. Morse code remains in use in amateur radio — where it is called CW — and in specialised signalling. It can be sent by sound, light or radio, and its simplicity keeps it useful where short and long signals can be told apart reliably."),
    ],
    faq_heading="Frequently asked questions",
    related=[("morse-code-decoder", "Morse Code Decoder", "For messy pasted code: normalising, unknown-group reports and cleanup."),
             ("text-to-morse-code", "Text to Morse Code", "The other direction — turn your own words into code."),
             ("morse-code-chart", "Morse Code Chart & Alphabet", "Look up any single letter, digit or sign.")],
))


PAGES.append(dict(
    slug="text-to-morse-code", mode="text-to-morse",
    title="Text to Morse Code — Convert Letters into Dots and Dashes",
    desc="Convert any text into Morse code instantly, choose how word gaps are written, hear it played aloud, then copy or download the result.",
    h1="Text to Morse Code",
    lede="Text to Morse code conversion changes ordinary words, numbers, and supported punctuation into a sequence of dots and dashes. Enter your message into the converter below to generate its Morse code representation, for learning, practice, signalling, or understanding how written text is encoded in International Morse Code.",
    body="""
<h2>How to convert text to Morse code</h2>
<p>There is no convert button to hunt for — the Morse builds itself live as you type.</p>
<ol>
<li><b>Enter your text</b> — a word, sentence, number or short message — in the text
box. The sample already loaded reads “Morse code”; replace it with your own.</li>
<li><b>Check your spelling.</b> The encoder converts exactly what you type, mistakes
included.</li>
<li><b>Read the output.</b> Each character becomes its dots-and-dashes pattern, with
spaces between letters. A dot is a dit, a dash a dah.</li>
<li><b>Choose a word separator</b> — slash (clearest, and safest for pasting into
another decoder), three spaces (the classic printed style), or a vertical bar for
spreadsheets and puzzle grids.</li>
<li><b>Copy, download or listen.</b> Copy the Morse, save it as a text file with your
original words above the code, or press Play sound to hear it at 5–40 words per
minute before you commit it to a card or a gift.</li>
</ol>
<p>Capitals and lowercase make no difference — Morse has only one case — and
punctuation such as full stops, commas and question marks converts along with the
letters. The statistics underneath count characters, dots and dashes, and estimate
sending time at your chosen speed.</p>

<h2>Text to Morse code examples</h2>
<p>Spaces separate letters; a slash represents the space between words.</p>
<table><caption>Examples — text in, Morse out</caption>
<thead><tr><th>Text input</th><th>Morse code output</th></tr></thead>
<tbody>
<tr><td>HELLO</td><td class="code">.... . .-.. .-.. ---</td></tr>
<tr><td>SOS</td><td class="code">... --- ...</td></tr>
<tr><td>WORLD</td><td class="code">.-- --- .-. .-.. -..</td></tr>
<tr><td>THANKS</td><td class="code">- .... .- -. -.- ...</td></tr>
<tr><td>GOOD MORNING</td><td class="code">--. --- --- -.. / -- --- .-. -. .. -. --.</td></tr>
<tr><td>123</td><td class="code">.---- ..--- ...--</td></tr>
<tr><td>HI THERE</td><td class="code">.... .. / - .... . .-. .</td></tr>
</tbody></table>
<h3>Example 1: convert HELLO</h3>
<p>HELLO becomes <span class="mono">.... . .-.. .-.. ---</span>:
<span class="mono">....</span> is H, <span class="mono">.</span> is E,
<span class="mono">.-..</span> is L twice, <span class="mono">---</span> is O.</p>
<h3>Example 2: convert SOS</h3>
<p>SOS becomes <span class="mono">... --- ...</span> in writing. Sent as the real
distress signal it is one continuous sequence, <span class="mono">...---...</span>,
with no letter gaps — the <a href="../sos-in-morse-code/">SOS page</a> plays that
version.</p>
<h3>Example 3: convert a sentence</h3>
<p>HI THERE becomes <span class="mono">.... .. / - .... . .-. .</span> — the slash
keeps the words apart so the message decodes cleanly back into text.</p>

<h2>Common mistakes when converting text to Morse code</h2>
<ul>
<li><b>Mixing up dots and dashes.</b> A dot is short, a dash long; reversing either
changes the character.</li>
<li><b>Removing spaces between letters.</b> Character spacing is what makes each
letter identifiable.</li>
<li><b>Confusing word separators.</b> Three spaces look elegant but collapse
invisibly in many apps; the slash survives copying.</li>
<li><b>Expecting every symbol to convert.</b> International Morse has no emoji, no
# or %. Unsupported characters are skipped here and named in the status line, so you
can reword — PERCENT instead of % — rather than sending invented symbols no receiver
would recognise.</li>
<li><b>Treating written spacing as timing.</b> Spaces on the page are visual; sent
by sound or light, the gaps are timed — one dot inside a letter, three between
letters, seven between words, dashes three dots long.</li>
</ul>
<p>Names are what most people convert first: for a bracelet, a keyring, a tattoo, a
quiet signature. Try a name and a date, then listen back — digits are five symbols
each, longer and more regular than letters, and a string of them sounds almost
musical. Short messages often land better than whole sentences: <b>73</b>
(<span class="mono">--... ...--</span>) is the radio operator's “best regards” in
two digits.</p>

<h2>Related Morse code tools and topics</h2>
<h3><a href="../">Morse code translator</a></h3>
<p>Both directions in one pair of boxes, with sound.</p>
<h3><a href="../morse-code-to-text/">Morse code to text</a></h3>
<p>The reverse process — dots and dashes back into readable words. The
<a href="../morse-code-decoder/">decoder</a> page handles messy pasted code.</p>
<h3><a href="../morse-code-encoder/">Morse code encoder</a></h3>
<p>The same conversion with a character-by-character breakdown table;
<a href="../your-name-in-morse-code/">your name in Morse code</a> is a friendly
first message.</p>
<h3><a href="../morse-code-chart/">Morse code alphabet chart</a></h3>
<p>Every pattern for A to Z, numbers 0 to 9 and common punctuation, each card
playable, for checking one character by hand.</p>
<h3><a href="../morse-code-practice/">Morse code practice</a></h3>
<p>Recognise patterns by sound and rhythm instead of counting dots. Speed is
measured in WPM against the PARIS standard.</p>
<h3>Morse code in amateur radio, and where it came from</h3>
<p>Developed for the electric telegraph — Samuel Morse and Alfred Vail shaped its
early form — International Morse Code remains part of amateur (ham) radio as CW,
continuous wave, with prosigns and Q-codes as shorthand and beacons sending
identification by sound, light or radio.</p>
<p>Enter your message into the converter above and turn ordinary text into Morse
code.</p>
""",
    faqs=[
        ("How do I convert text to Morse code?",
         "Type your message into the text box above and the Morse appears beside it as you type — there is no convert button. The tool replaces each supported letter, number or punctuation mark with its dots-and-dashes pattern, spaces between letters and a slash (or your chosen separator) between words."),
        ("What is the difference between a dot and a dash?",
         "A dot, also called a dit, is a short signal. A dash, also called a dah, is a longer signal — in standard timing, three times as long as a dot. Their order and duration determine which character is being sent."),
        ("Can I convert numbers into Morse code?",
         "Yes. International Morse Code has a unique five-symbol pattern for each digit from 0 to 9. For example, 1 is .----, 5 is ..... and 0 is -----. Dates and phone numbers convert along with letters."),
        ("Does Morse code support punctuation and special characters?",
         "International Morse Code includes common punctuation — periods, commas, question marks, apostrophes and more — and this converter handles them. Symbols with no assigned code, like emoji, # or %, are skipped and named in the status line so you can spell them out as words."),
        ("Is text-to-Morse conversion case-sensitive?",
         "No. Standard International Morse Code assigns the same pattern to uppercase and lowercase versions of a letter: A and a both convert to .-. Decoders print capitals by convention, but the code itself has one case."),
        ("Is Morse code still used today?",
         "Yes. Morse code is still used in amateur radio as CW, in specialised signalling, and as a practised communication skill. Operators send it by radio, sound or light, and its simplicity keeps it useful where short and long signals can be told apart reliably."),
    ],
    faq_heading="Frequently asked questions",
    related=[("your-name-in-morse-code", "Your Name in Morse Code", "A name card with each letter spelled out in dits and dahs."),
             ("morse-code-encoder", "Morse Code Encoder", "Encoding with a character-by-character breakdown table."),
             ("morse-code-to-text", "Morse Code to Text", "Turn dots and dashes back into readable words.")],
))

def _rows(rows):
    return "\n".join(
        f'<tr><td><b>{esc(r[0])}</b></td><td class="code">{r[1]}</td><td>{esc(r[2])}</td></tr>'
        for r in rows)

_CHART_TABLES = f"""
<table><caption>Letters of the Morse alphabet, with NATO phonetic names</caption>
<thead><tr><th>Letter</th><th>Code</th><th>Phonetic name</th></tr></thead>
<tbody>{_rows(TABLE)}</tbody></table>
<table><caption>Digits — every number uses five symbols</caption>
<thead><tr><th>Digit</th><th>Code</th><th>Name</th></tr></thead>
<tbody>{_rows(DIGITS)}</tbody></table>
<table><caption>Punctuation and signs</caption>
<thead><tr><th>Sign</th><th>Code</th><th>Name</th></tr></thead>
<tbody>{_rows(PUNCT)}</tbody></table>
"""

PAGES.append(dict(
    slug="morse-code-chart", mode="chart",
    title="Morse Code Chart — Alphabet & Numbers with Sound",
    desc="Complete Morse code chart: A–Z alphabet, numbers 0–9 and punctuation, each card playable so you can hear the code, plus printable reference tables.",
    h1="Morse Code Chart & Alphabet",
    lede="Morse code represents letters, numbers and punctuation using dots and dashes. This chart shows the International Morse Code for every character A–Z, 0–9 and the common signs — click any card to hear it, or use the tables below to look a character up.",
    body=f"""
<h2>How to use the Morse code chart</h2>
<ol>
<li>Find the letter, number or punctuation mark you want — or type it, its name, or its
code into the search box above and the chart filters as you type.</li>
<li>Read each dot as a short signal, called a dit, and each dash as a longer signal,
called a dah. Click a card to hear the difference; Alt-click copies the code.</li>
<li>Leave a short gap between the parts of one letter, a longer gap between letters, and
the longest gap between words.</li>
<li>For whole words and sentences, use the <a href="../">Morse code translator</a> or the
<a href="../morse-code-encoder/">encoder</a> instead of building messages card by card.</li>
</ol>
<p>The shortest codes went to the commonest letters — E is one dot, T one dash — while
rare letters like Q and Z sprawl. That was deliberate economics.</p>

<h2>Morse code alphabet A–Z, numbers and punctuation</h2>
<p>The tables below list all 26 letters with their NATO phonetic names, the ten digits, and
the punctuation and signs. Digits are the tidiest part of the system: 1 to 5 start with
dots and fill with dashes, 6 to 0 mirror them dashes-first, so one sweep teaches all ten.
Several letters pair up as mirror images too — A <span class="mono">.-</span> against N
<span class="mono">-.</span> — a memory aid or a trap.</p>
<p>Punctuation is where charts disagree, so a word of honesty. The full stop, comma,
question mark, apostrophe, slash, brackets, colon, semicolon, equals, plus, hyphen,
underscore, quotation mark and @ sign appear in ITU-R Recommendation M.1677-1, the
international standard this site follows. Note the brackets are two different codes: open
bracket <span class="mono">-.--.</span> and close bracket <span class="mono">-.--.-</span>
— some charts print only one of them. The exclamation mark, ampersand and dollar sign are
widely used but sit outside that core list, so they are marked “extended sign”.</p>

{_CHART_TABLES}

<h2>Examples of words in Morse code</h2>
<table><caption>Worked examples — spaces separate letters, a slash separates words</caption>
<thead><tr><th>Text</th><th>Morse code</th></tr></thead>
<tbody>
<tr><td><b>HELLO</b></td><td class="code">.... . .-.. .-.. ---</td></tr>
<tr><td><b>SOS</b></td><td class="code">... --- ...</td></tr>
<tr><td><b>WORLD</b></td><td class="code">.-- --- .-. .-.. -..</td></tr>
<tr><td><b>2026</b></td><td class="code">..--- ----- ..--- -....</td></tr>
<tr><td><b>HI THERE</b></td><td class="code">.... .. / - .... . .-. .</td></tr>
</tbody></table>
<p>To spell HELLO from the chart: H <span class="mono">....</span>, E
<span class="mono">.</span>, L <span class="mono">.-..</span> twice, O
<span class="mono">---</span>. A slash in written Morse is only a separator showing a word
space; it is not transmitted as part of the message. SOS is the exception worth knowing:
written <span class="mono">... --- ...</span> for readability, but sent as one continuous
sequence, <span class="mono">...---...</span>, with no letter gaps. The
<a href="../sos-in-morse-code/">SOS page</a> plays both versions so you can hear it.</p>

<h2>Timing rules that make the chart work</h2>
<p>A chart shows symbols; sending needs durations. A dash lasts three dots. The silence
inside a letter lasts one dot, between letters three, and between words seven. Those four
ratios are the entire grammar. Common beginner mistakes all live here: confusing dots and
dashes, ignoring letter spacing so groups run together, picking a look-alike pattern
(B <span class="mono">-...</span> against D <span class="mono">-..</span>), forgetting
that numbers always take five symbols, and assuming SOS is three separate letters when
transmitted. Charts are for reference, not for memorising by staring — counting symbols
collapses the moment speed rises. Click a card, listen to the whole shape, and say the
letter before looking; the <a href="../morse-code-practice/">practice page</a> drills
that recognition by ear and by eye.</p>

<h2>Related Morse code tools and topics</h2>
<p>The <a href="../morse-code-decoder/">decoder</a> turns a full sequence of dots and
dashes back into letters, numbers and punctuation, and the
<a href="../morse-code-to-text/">Morse code to text</a> page does the same for clean code.
Speed is measured in words per minute (WPM) against the PARIS standard. Morse grew up
with the electric telegraph — Samuel Morse and Alfred Vail shaped its early form — and is
still used in amateur (ham) radio as CW, with prosigns, Q-codes and beacons. Try
<a href="../your-name-in-morse-code/">your name in Morse code</a>.</p>
<p>Use the chart above to look up characters, practise common patterns, and encode or
decode messages.</p>
""",
    faqs=[
        ("What is Morse code?",
         "Morse code is a communication system that represents letters, numbers and punctuation using short and long signals, written as dots and dashes. It can be sent by sound, light, radio or electrical pulses."),
        ("What does SOS mean in Morse code?",
         "SOS is the recognised international distress signal: three dots, three dashes, three dots — ...---... — transmitted as one continuous sequence rather than three separately spaced letters."),
        ("How many letters are in the Morse code alphabet?",
         "The English Morse alphabet has 26 letters, A to Z, each with a unique combination of dots and dashes. Numbers and punctuation marks have their own patterns, listed in the tables above."),
        ("Is Morse code still used today?",
         "Yes — in amateur radio, training and specialised signalling. It needs only simple equipment and a clear distinction between short and long signals, which keeps it useful."),
        ("What is the difference between a dot and a dash?",
         "A dot (dit) is a short signal; a dash (dah) lasts three times as long. Gaps matter too: one dot-length inside a letter, three between letters, seven between words."),
        ("Can I translate Morse code back into English?",
         "Yes. The decoder and translator on this site convert dots and dashes into English letters, numbers and supported punctuation — enter the sequence with spaces between characters so each symbol is read correctly."),
    ],
    faq_heading="Frequently asked questions",
    related=[("morse-code-practice", "Morse Code Practice", "Turn chart knowledge into instant recognition."),
             ("your-name-in-morse-code", "Your Name in Morse Code", "See your own name built from these letters."),
             ("morse-code-decoder", "Morse Code Decoder", "Decode a full message, not just single characters.")],
))

PAGES.append(dict(
    slug="morse-code-decoder", mode="decoder",
    title="Morse Code Decoder — Convert Dots and Dashes into Text",
    desc="Decode Morse code pasted from anywhere: bullets, long dashes and odd spacing are normalised first, and unknown groups are reported, not guessed.",
    h1="Morse Code Decoder",
    lede="A Morse code decoder converts sequences of dots and dashes into readable letters, numbers, and supported punctuation. Paste your message below to reveal its meaning — messy pastes are welcome, because this decoder first normalises bullet dots, long dashes and stray bars, then shows you exactly what it read.",
    body="""
<h2>How to use the Morse code decoder</h2>
<p>Decoding is instant: the English appears while you paste, with no button to
press. A HELLO WORLD sample sits in the box, ready to replace.</p>
<ol>
<li><b>Bring the code.</b> Copy it from wherever you found it — a puzzle, a chat, a
product listing, a screenshot you transcribed.</li>
<li><b>Paste it in.</b> Bullets become dots, long dashes and underscores become
hyphens, bars become word dividers. Underneath, the page prints the cleaned string
it actually interpreted.</li>
<li><b>Mind the gaps.</b> Letters need a space between them; words take a slash,
though wide spacing, a bar or a new line also counts.</li>
<li><b>Inspect the output.</b> Anything unrecognisable prints as � and gets listed
by name below, rather than being forced into a plausible letter.</li>
<li><b>Finish up.</b> “Tidy the Morse” rewrites your input canonically for keeping
or forwarding; copy the English, or listen to playback between 5 and 40 WPM.</li>
</ol>
<p>Patterns follow the international standard: every letter and digit owns one
fixed group, dots are dits, dashes are dahs, and order is everything. Memorising
the alphabet beforehand is unnecessary.</p>

<h2>Decoder examples, worked through</h2>
<p>Try pasting a row into the tool and comparing.</p>
<table><caption>Input on the left, meaning on the right</caption>
<thead><tr><th>Morse code input</th><th>Decoded text</th></tr></thead>
<tbody>
<tr><td class="code">.... . .-.. .-.. ---</td><td>HELLO</td></tr>
<tr><td class="code">... --- ...</td><td>SOS</td></tr>
<tr><td class="code">.-- --- .-. .-.. -..</td><td>WORLD</td></tr>
<tr><td class="code">- .... .- -. -.- ...</td><td>THANKS</td></tr>
<tr><td class="code">--. --- --- -.. / -- --- .-. -. .. -. --.</td><td>GOOD MORNING</td></tr>
<tr><td class="code">.---- ..--- ...--</td><td>123</td></tr>
<tr><td class="code">.... .. / - .... . .-. .</td><td>HI THERE</td></tr>
</tbody></table>
<h3>HELLO, group by group</h3>
<p>Five groups, five letters: <span class="mono">....</span> H,
<span class="mono">.</span> E, <span class="mono">.-..</span> L, the same again for
the second L, then <span class="mono">---</span> O.</p>
<h3>SOS, and its unbroken form</h3>
<p>Written out, <span class="mono">... --- ...</span> is plainly S, O, S. Actually
transmitted as a distress call, the nine symbols run together —
<span class="mono">...---...</span> — with single-dot pauses throughout. Feed that
unbroken string to a written decoder and it is, correctly, one unknown group; the
<a href="../sos-in-morse-code/">SOS page</a> demonstrates the real signal.</p>
<h3>Two words need their divider</h3>
<p><span class="mono">.... .. / - .... . .-. .</span> reads HI THERE only because
the slash marks where the first word stops.</p>

<h2>Where decoding usually goes wrong</h2>
<ul>
<li><b>A vanished space</b> welds neighbouring letters into a group belonging to
nobody — or, sneakier, to a different character entirely.</li>
<li><b>Dot and dash swapped</b> while copying from a photo; a single symbol flips
the letter.</li>
<li><b>A gap inside one letter</b> splits it into two wrong ones.</li>
<li><b>Transcription losses</b> — one dot dropped from a screenshot. The flagged
group tells you where to look.</li>
<li><b>Case worries.</b> There is no upper/lower distinction to preserve; capitals
in the output are pure convention.</li>
<li><b>Page spacing versus signal timing.</b> Written gaps are visual. On air or
by lamp, silence is measured: one dot within a character, three between
characters, seven between words.</li>
</ul>

<h2>Messy pastes and the unknown-group report</h2>
<p>Tidy code decodes anywhere; this page exists for the other kind. Dots arrive as
bullets from PDFs, dashes stretch into elegant strokes on jewellery listings,
underscores substitute for hyphens in chats. Normalising happens first and the
cleaned result stays visible, so interpretation is never silent. Imagine a lost
space creating <span class="mono">.-..---</span>: the output shows �, the report
names that group, and surrounding letters still read normally, revealing where the
gap belongs. Reinsert it and the placeholder becomes letters.</p>
<p>One limit deserves honesty: code with no gaps at all has lost its letter
boundaries for good. <span class="mono">.... .</span> spells HE while
<span class="mono">.....</span> is 5, yet merged they are indistinguishable, and
several other readings fit too. SOS alone is exempt, by design. A useful final
check is playback: follow the English with your eyes while listening, because ears
spot awkward groupings that eyes forgive.</p>

<h2>Related Morse code tools and topics</h2>
<h3><a href="../">Morse code translator</a></h3>
<p>Encoding and decoding side by side, with audio.</p>
<h3><a href="../morse-code-encoder/">Morse code encoder</a></h3>
<p>Builds code from your words and itemises every character. For a quick one-way
conversion try <a href="../text-to-morse-code/">text to Morse code</a>; for clean
input without the cleanup report, <a href="../morse-code-to-text/">Morse code to
text</a> is the simpler sibling of this page.</p>
<h3><a href="../morse-code-chart/">Morse code alphabet chart</a></h3>
<p>The complete reference — letters, digits, punctuation — with a playable card
for each sign, handy when one group needs checking manually.</p>
<h3><a href="../morse-code-practice/">Morse code practice</a></h3>
<p>Drills that teach recognition by rhythm; pace is quoted in WPM using PARIS as
the reference word.</p>
<h3>Radio use and origins</h3>
<p>Born on the electric telegraph through Samuel Morse and Alfred Vail's work, the
international code survives nightly in amateur radio, where operators call it CW
and lean on prosigns, Q-code shorthand and identification beacons.</p>
<p>Paste your code above and read what it says.</p>
""",
    faqs=[
        ("What does a Morse code decoder do?",
         "It turns dot-and-dash groups into ordinary characters — letters, digits and supported punctuation — by matching each group against the international code. This one also cleans up messy pasted variants and lists anything it cannot identify."),
        ("How do I read Morse code dots and dashes?",
         "Short signals are dits, long ones dahs, lasting three times as long. Written code separates characters with spaces and words with slashes. To read by hand, match each group against an alphabet chart; to read quickly, paste it here."),
        ("Can a Morse code decoder translate numbers?",
         "Certainly. Every digit has a five-symbol pattern — ..... for 5, ----- for 0, .---- for 1. Numbers decode in the same pass as letters and punctuation, so dates and callsigns come through intact."),
        ("Why is my Morse code not decoding correctly?",
         "Usually a space went missing and two letters fused into an unrecognisable group — those appear as � and are named beneath the tool. Restore the gap, confirm word dividers, and check stray symbols against the chart. Bullet dots and stretched dashes need no attention; they are normalised for you."),
        ("Can I decode Morse code without spaces?",
         "Reliably, no. An unbroken ribbon of symbols admits several different letter divisions, so any single answer would be a guess. The distress signal SOS is the one standard exception. Wherever possible, restore spaces between letters and slashes between words first."),
        ("Is Morse code still used today?",
         "Yes — amateur operators send it daily as CW, and it persists in specialised signalling and teaching. Sound, light and radio all carry it, and few systems communicate so much with so little equipment."),
    ],
    faq_heading="Frequently asked questions",
    related=[("morse-code-to-text", "Morse Code to Text", "The straightforward paste-and-read version."),
             ("morse-code-encoder", "Morse Code Encoder", "Build code with a per-character breakdown."),
             ("morse-code-chart", "Morse Code Chart & Alphabet", "Check any single group against the full alphabet.")],
))


PAGES.append(dict(
    slug="morse-code-encoder", mode="encoder",
    title="Morse Code Encoder — Encode Text with a Character Breakdown",
    desc="Encode text into Morse code and see every character's code and spoken dit-dah form in a breakdown table. Choose separators, listen, copy or download.",
    h1="Morse Code Encoder",
    lede="A Morse code encoder converts ordinary text into a sequence of dots and dashes using International Morse Code. Enter your message below to generate the matching code for letters, numbers and supported punctuation — and inspect every character in the breakdown table underneath.",
    body="""
<h2>How to use the Morse code encoder</h2>
<p>There is no encode button to hunt for: the code builds itself live as you type, and
the breakdown table under the tool fills in row by row.</p>
<ol>
<li><b>Type your message</b> over the “Morse code” sample. Spell-check first: the
encoder reproduces typos faithfully.</li>
<li><b>Review the output and the breakdown.</b> Each character gets a row showing the
letter, its dot-dash code, and how it sounds spoken — dit for a dot, dah for a dash, so
C reads “dah dit dah dit”. A character with no code says so in its row instead of
vanishing.</li>
<li><b>Pick how word gaps are written</b> — slash, three spaces, or a vertical bar.
Letters always take single spaces.</li>
<li><b>Hear it, copy it, or save it.</b> Playback runs 5–40 WPM; the download keeps
your words above the code, and the statistics estimate sending time.</li>
</ol>
<p>Anything Morse cannot say — emoji, #, % — is skipped and named beneath the tool,
never faked. Write PERCENT instead.</p>

<h2>Morse code encoder examples</h2>
<table><caption>Examples — text in, Morse out</caption>
<thead><tr><th>Text input</th><th>Morse code output</th></tr></thead>
<tbody>
<tr><td>HELLO</td><td class="code">.... . .-.. .-.. ---</td></tr>
<tr><td>SOS</td><td class="code">... --- ...</td></tr>
<tr><td>WORLD</td><td class="code">.-- --- .-. .-.. -..</td></tr>
<tr><td>123</td><td class="code">.---- ..--- ...--</td></tr>
<tr><td>GOOD MORNING</td><td class="code">--. --- --- -.. / -- --- .-. -. .. -. --.</td></tr>
</tbody></table>
<h3>Encode a full sentence</h3>
<p>I LOVE MORSE CODE becomes
<span class="mono">.. / .-.. --- ...- . / -- --- .-. ... . / -.-. --- -.. .</span>.
HELLO is H <span class="mono">....</span>, E <span class="mono">.</span>, L
<span class="mono">.-..</span> twice, O <span class="mono">---</span> — the breakdown
table shows the same dissection for your own text.</p>
<h3>Encode numbers and punctuation</h3>
<p>MEET AT 5:30. becomes
<span class="mono">-- . . - / .- - / ..... ---... ...-- ----- .-.-.-</span>. Five-symbol
digits make times surprisingly long in code. SOS, written
<span class="mono">... --- ...</span>, is actually sent unbroken —
<span class="mono">...---...</span> — as the <a href="../sos-in-morse-code/">SOS
page</a> demonstrates.</p>

<h2>Dit and dah: why the spoken form matters</h2>
<p>Operators never say “dot dash dot dot” for L; they say “di-dah-di-dit”. A dot
inside a letter shortens to “di”, turning four facts into one small tune. The table
spells dit and dah plainly for beginners, but read its rows aloud at speed and the
shapes compress — that compression is the whole skill. Even 73, best regards, survives
partly for its rhythm: dah-dah-di-di-dit, di-di-dit-dah-dah.</p>

<h2>Common Morse code encoding mistakes</h2>
<ul>
<li><b>Swapping a dit for a dah.</b> One flipped signal, different character.</li>
<li><b>Deleting the gaps.</b> Without spaces between groups, one ribbon of symbols can
be carved into several different messages.</li>
<li><b>Trusting triple spaces.</b> Many apps collapse them invisibly; a slash survives
the journey.</li>
<li><b>Feeding it symbols Morse never had.</b> Watch the status line, then reword.</li>
<li><b>Expecting case or accents to survive.</b> A and a are both
<span class="mono">.-</span>; accented letters fold to their base, bar É
(<span class="mono">..-..</span>), which the standard keeps.</li>
<li><b>Confusing print with transmission.</b> On paper, gaps are spaces; on air they
are durations — 1 unit inside a letter, 3 between letters, 7 between words.</li>
</ul>
<p>Before a card or worksheet leaves your hands, paste the result into the
<a href="../morse-code-decoder/">decoder</a> and confirm your words come back. Faithful
code, wrong spelling is still wrong.</p>

<h2>Related Morse code tools and topics</h2>
<h3><a href="../">Morse code translator</a></h3>
<p>Encoding and decoding side by side, for mixed work.</p>
<h3><a href="../text-to-morse-code/">Text to Morse code</a></h3>
<p>The plain converter; come here when you want the working shown.</p>
<h3><a href="../morse-code-chart/">Morse code alphabet chart</a></h3>
<p>All 26 letters, ten digits and the signs, each card playable.</p>
<h3><a href="../morse-code-practice/">Morse code practice</a></h3>
<p>Train recognition by ear — WPM measured against PARIS.</p>
<h3>From telegraph wires to ham radio</h3>
<p>Samuel Morse and Alfred Vail built the system for the electric telegraph; today it
lives on as CW in amateur radio, prosigns, Q-codes, beacons and all. Start with
<a href="../your-name-in-morse-code/">your name in Morse code</a>.</p>
<p>Enter your text above and convert your message into Morse code.</p>
""",
    faqs=[
        ("What does a Morse code encoder do?",
         "It converts ordinary text into a sequence of dots and dashes, matching each supported letter, number or punctuation mark with its International Morse Code pattern. Unlike a plain converter, this page also shows a character-by-character breakdown with the spoken dit-dah form, which suits teaching, engraving checks and learning."),
        ("How do I convert a sentence into Morse code?",
         "Type the complete sentence into the text box above and the Morse appears beside it as you type — there is no convert button. Letters are separated by spaces and words by a slash, or the separator you choose, so the encoded sentence stays readable and decodable."),
        ("Can a Morse code encoder convert numbers?",
         "Yes. International Morse Code includes a unique five-symbol pattern for every digit from 0 to 9: 1 is .----, 5 is ..... and 0 is -----. Enter numbers, dates or times and they encode in the same pass as letters."),
        ("Can I encode punctuation marks?",
         "Yes — common punctuation including periods, commas, question marks, apostrophes, colons and slashes all have codes and encode here. Symbols with no assigned code, like emoji, # or %, are skipped and named in the status line so you can spell them out as words."),
        ("Are uppercase and lowercase letters encoded differently?",
         "No. International Morse Code uses the same pattern for uppercase and lowercase versions of each English letter: both A and a use .-. The code has one case, which is why decoders print capitals by convention."),
        ("Is Morse code encoding still useful?",
         "Yes. It is used in learning, communication practice and amateur radio, where operators transmit it as CW signals. Encoding is also how you prepare practice messages, check a name before engraving, and understand telegraph communication."),
    ],
    faq_heading="Frequently asked questions",
    related=[("text-to-morse-code", "Text to Morse Code", "The clean converter without the breakdown table."),
             ("morse-code-practice", "Morse Code Practice", "Drill the letters the table keeps surprising you with."),
             ("your-name-in-morse-code", "Your Name in Morse Code", "Your name as letter cards, ready to copy or download.")],
))


PAGES.append(dict(
    slug="morse-code-practice", mode="practice",
    title="Morse Code Practice — Listening & Reading Quiz with Score",
    desc="Practise Morse code with a real quiz: hear a letter, number or word and pick what it was, or read the code and choose. Score and streak tracked in the page.",
    h1="Morse Code Practice",
    lede="Morse code practice helps you recognise letters, numbers and words by their patterns of short and long signals. Practise a little every day, hear each letter as one complete sound, and raise the speed gradually — the quiz below scores you honestly as you go.",
    body="""
<h2>How to use the practice tool</h2>
<ol class="steps">
<li><b>Choose a practice type.</b> Listening plays a character and asks what you heard;
reading shows the code and asks the same question of your eyes.</li>
<li><b>Pick a set.</b> Letters A–Z, numbers 0–9, or short words and radio shorthand
such as CQ, SOS, NAME and SIGNAL.</li>
<li><b>Listen for the whole rhythm.</b> A short sound is a dit, a long one a dah.
Hear the complete pattern before choosing from the four candidates.</li>
<li><b>Check the answer.</b> The correct choice is highlighted either way and the code
is spelled out in the status line, so every miss teaches something. Play again replays
the same item; Reveal gives the answer without scoring when you are truly stuck.</li>
<li><b>Watch score and streak.</b> Both live only in this tab. A growing streak means
recognition is becoming automatic, which is the actual goal.</li>
<li><b>Raise speed gradually.</b> The slider runs 5–40 WPM and starts at 15. Move up
only when most signals are landing accurately. Headphones help if the room is noisy.</li>
</ol>

<h2>A simple practice routine for beginners</h2>
<p>Learning Morse takes repetition, not marathon sessions. The goal is to connect each
sound directly with its letter, not to memorise a printed chart. Written patterns are a
reference; listening builds real recognition.</p>
<h3>Stage 1: a few basic letters</h3>
<table><thead><tr><th>Letter</th><th>Code</th><th>Sound</th></tr></thead><tbody>
<tr><td>E</td><td>.</td><td>one dit</td></tr>
<tr><td>T</td><td>-</td><td>one dah</td></tr>
<tr><td>I</td><td>..</td><td>two dits</td></tr>
<tr><td>M</td><td>--</td><td>two dahs</td></tr>
<tr><td>A</td><td>.-</td><td>dit, dah</td></tr>
<tr><td>N</td><td>-.</td><td>dah, dit</td></tr>
<tr><td>S</td><td>...</td><td>three dits</td></tr>
<tr><td>O</td><td>---</td><td>three dahs</td></tr>
</tbody></table>
<p>Practise until these land in random order. Misses will cluster on mirror pairs such
as A and N, or U and D later on; that is normal.</p>
<h3>Stage 2: short words</h3>
<table><thead><tr><th>Word</th><th>Code</th></tr></thead><tbody>
<tr><td>HI</td><td>.... ..</td></tr>
<tr><td>YES</td><td>-.-- . ...</td></tr>
<tr><td>NO</td><td>-. ---</td></tr>
<tr><td>SOS</td><td>... --- ...</td></tr>
<tr><td>CAT</td><td>-.-. .- -</td></tr>
<tr><td>DOG</td><td>-.. --- --.</td></tr>
</tbody></table>
<p>A word recognised as a flowing shape, letter gaps and all, is the beginning of
actually copying traffic rather than decoding letter by letter.</p>
<h3>Stage 3: numbers and punctuation</h3>
<p>Digits use five signals each, in one sweep: 1 is .----, 2 is ..---, 3 is ...--,
5 is ....., 0 is -----. Add common punctuation such as the full stop .-.-.- and
question mark ..--.., then short combinations like 123 (.---- ..--- ...--).</p>
<h3>Stage 4: speed, in small steps</h3>
<p>A manageable session is about twenty minutes: review familiar letters, recognise
random letters, listen to short words, add numbers, then revisit mistakes. Five or ten
minutes daily beats an hour once a month. Accuracy first, then speed — and if you catch
yourself counting, raise the speed slightly. A brisker character is harder to dissect
and easier to recognise whole; teachers pair fast characters with generous gaps in the
Farnsworth approach, which the speed slider and your thinking pause approximate here.</p>

<h2>Common mistakes beginners make</h2>
<ul>
<li><b>Counting dots and dashes.</b> Thinking "one dot, one dash" for every letter is
too slow to survive real speeds. Learn each letter as one sound shape: E a tap, T a
hum, C a little gallop.</li>
<li><b>Rushing the speed.</b> Fast playback before the basics land only frustrates.
Accuracy first, then small increases.</li>
<li><b>Learning everything at once.</b> All 26 letters plus numbers in one sitting
breeds confusion. Small groups, practised, then more.</li>
<li><b>Practising only by reading.</b> The chart helps, but ears need their own reps;
include listening in every session.</li>
<li><b>Ignoring gaps.</b> Timing carries meaning: the gap inside a letter is shorter
than between letters, and words get longer still.</li>
<li><b>Skipping regular practice.</b> Short, frequent sessions reinforce patterns and
show you exactly what still needs attention.</li>
</ul>

<h2>Honest limits of a four-choice quiz</h2>
<p>Multiple choice flatters you a little: elimination and luck inflate scores, and real
copying offers no candidates. Treat a high score as readiness for the next step —
writing characters down as they play — not as the finished skill. The quiz also uses a
clean synthetic tone; real signals arrive through noise and fading, with a human fist
bending the timing. That marks where the drill ends and the hobby begins.</p>

<h2>Related topics</h2>
<p>Keep the <a href="../morse-code-chart/">alphabet chart</a> nearby for characters that
keep ambushing you, check examples with the <a href="../">translator</a>, prepare
messages with the <a href="../morse-code-encoder/">encoder</a>, test written code with
the <a href="../morse-code-decoder/">decoder</a>, and hear
<a href="../sos-in-morse-code/">SOS</a> sent as one continuous signal. Beyond the drill,
amateur radio operators use Morse as CW (continuous wave), with Q-codes, prosigns and
beacon identification; the system grew out of Samuel Morse and Alfred Vail's electric
telegraph work and remains a living skill.</p>
""",
    faqs=[
        ("How long does it take to learn Morse code?",
         "It depends on how often you practise and the level you want. Basic letters come quickly; recognising the full alphabet, numbers and words by sound takes continued practice. With ten focused minutes most days, many learners know all letters by ear within a few weeks."),
        ("What is the best way to practise Morse code?",
         "Listen to individual letters, identify their sounds, then move to words and sentences. Test yourself with the quiz, review misses until they feel familiar, and focus on the complete sound rather than counting dots and dashes."),
        ("Should I learn by sound or by memorising dots and dashes?",
         "Learn written patterns as a reference, but make listening the main method. Sound recognition stays natural as speed rises, while memorised symbols alone make real audio hard to follow."),
        ("What does WPM mean in Morse code?",
         "WPM is words per minute, the measure of sending and receiving speed. The PARIS standard is the usual reference word. Around 15 WPM suits most beginners; accuracy before speed."),
        ("What is the difference between a dit and a dah?",
         "A dit is the short signal, written as a dot. A dah is the long signal, written as a dash, lasting three times as long in standard timing. Their order and the gaps between them form each character."),
        ("Can I practise Morse code without a radio?",
         "Yes. An online practice tool, recordings or a simple signal generator are enough to start; no telegraph key or radio equipment is needed. Begin with listening and letter recognition, then explore sending when comfortable."),
    ],
    faq_heading="Practice questions",
    related=[("morse-code-chart", "Morse Code Chart & Alphabet", "Reference for the characters that keep ambushing you."),
             ("sos-in-morse-code", "SOS in Morse Code", "Hear the most famous rhythm in radio, sent properly."),
             ("morse-code-encoder", "Morse Code Encoder", "See dits and dahs spelled out character by character.")],
))

PAGES.append(dict(
    slug="your-name-in-morse-code", mode="name",
    title="Your Name in Morse Code — See It, Hear It, Copy It",
    desc="Type your name and see it in Morse code letter by letter, hear it played aloud, then copy or download it for a bracelet, card, tattoo or signature.",
    h1="Your Name in Morse Code",
    lede="Want to see your name in Morse code? Type it below and each letter becomes its International Morse Code pattern of dots and dashes — shown large, spelled out on a card per letter, and ready to hear, copy or download for a gift, bracelet, necklace or tattoo.",
    body="""
<h2>How to find your name in Morse code</h2>
<ol>
<li><b>Type your name</b> over the sample already in the box — a first name, nickname,
full name, or someone special's. It updates as you type — no convert button.</li>
<li><b>Check the letter cards.</b> Under the large code, every letter gets its own card
with its pattern and how to say it — dit for a dot, dah for a dash. Read them against
your spelling.</li>
<li><b>Listen to it.</b> Press play and hear your name as a signal; slow the speed down
while you learn its rhythm, or raise the pitch to the tone radio operators favour.</li>
<li><b>Copy or download.</b> Copy puts the code on your clipboard. Download saves a small
text file with your name and its code together — the format engravers and print shops
find easiest, and the file that settles what you approved.</li>
<li><b>Double-check before anything permanent.</b> For jewellery, a tattoo or an engraved
gift, verify every letter and gap before the design is made, not after.</li>
</ol>
<p>Some names are naturally musical; others sprawl, especially with a Q, J or Z — rare
letters the code gave long patterns. Accented letters mostly fold to their plain form,
É keeps its own code, and anything unsupported is named, never silently replaced.</p>

<h2>Common names in Morse code</h2>
<p>Each letter keeps its own pattern, spaces between letters, repeats included.</p>
<table>
<tr><th>Name</th><th>Morse code</th><th>Name</th><th>Morse code</th></tr>
<tr><td>ALEX</td><td class="mono">.- .-.. . -..-</td><td>MAYA</td><td class="mono">-- .- -.-- .-</td></tr>
<tr><td>EMMA</td><td class="mono">. -- -- .-</td><td>NOAH</td><td class="mono">-. --- .- ....</td></tr>
<tr><td>OLIVER</td><td class="mono">--- .-.. .. ...- . .-.</td><td>SARA</td><td class="mono">... .- .-. .-</td></tr>
<tr><td>LUCY</td><td class="mono">.-.. ..- -.-. -.--</td><td>JOHN</td><td class="mono">.--- --- .... -.</td></tr>
<tr><td>AMIR</td><td class="mono">.- -- .. .-.</td><td>LILY</td><td class="mono">.-.. .. .-.. -.--</td></tr>
</table>
<p>EMMA, letter by letter: E <span class="mono">.</span>, M <span class="mono">--</span>,
M again <span class="mono">--</span>, A <span class="mono">.-</span> — together
<span class="mono">. -- -- .-</span>. Encode each letter, keep the spaces, repeats included.</p>
<p>Full names work the same way, with a slash marking the space between words:
JOHN SMITH is <span class="mono">.--- --- .... -. / ... -- .. - ....</span>. The slash is
a written separator, not a signal belonging to the letters. On a curved bracelet a
slightly wider gap often looks better than a slash and still reads correctly; in print,
the slash is clearest.</p>

<h2>Creative ways to use your name in Morse code</h2>
<ul>
<li><b>Jewellery.</b> A bracelet, necklace, ring or pendant where beads, bars or engraved
marks carry the dots and dashes — simple to look at, personal to anyone who decodes it.</li>
<li><b>A personalised gift.</b> A keychain, bookmark, card or keepsake with a loved one's
name, for a birthday, anniversary or friendship.</li>
<li><b>A tattoo.</b> Small, meaningful, and private in plain sight. Take extra care here:
check every letter, confirm the spacing, and review the artist's final stencil before
anything is applied.</li>
<li><b>A signature, handle or secret message</b> — sign cards in code, build a username
from the rhythm, or let a friend decode it with the
<a href="../morse-code-chart/">chart</a>.</li>
<li><b>A practice anchor.</b> Your name is the code you will recognise fastest; warm up
with it before <a href="../morse-code-practice/">listening drills</a>.</li>
</ul>

<h2>Checking it before it goes on metal or skin</h2>
<p>Names in Morse get committed to objects that are expensive to redo, so check like an
engraver. Read the cards left to right against the spelling. Copy the large line and
paste it into the <a href="../morse-code-decoder/">decoder</a> — your name should come
back exactly. Agree the shapes with whoever makes the piece: round dots, clean dashes,
and letter gaps visibly wider than the gaps inside letters. Most “wrong Morse” jewellery
is actually right code spaced so evenly that nobody can tell where letters end. Other
traps: similar-looking patterns confused, spaces removed, the wrong spelling converted,
a repeated letter dropped, or a design that quietly reverses a signal. For anything
permanent, do not rely on memory or a screenshot alone.</p>

<h2>Related Morse code topics</h2>
<p>The <a href="../morse-code-chart/">alphabet chart</a> lists every letter, number and
punctuation mark. The <a href="../">translator</a> converts in both directions, the
<a href="../morse-code-encoder/">encoder</a> handles longer messages, and the
<a href="../morse-code-decoder/">decoder</a> reads code back into text. When you are
ready to recognise patterns by ear, <a href="../morse-code-practice/">practice</a> builds
the skill, and <a href="../sos-in-morse-code/">SOS</a> — <span class="mono">...---...</span> —
is the rhythm the whole world knows. Behind all of it sits the telegraph work of Samuel
Morse and Alfred Vail, and a code still keyed daily by amateur radio operators as CW,
continuous wave, complete with Q-codes, prosigns and beacon signals.</p>
<p>Enter a name above and turn a few dots and dashes into something personal.</p>
""",
    faqs=[
        ("How do I write my name in Morse code?",
         "Type it into the tool above and it converts as you type: each English letter is replaced with its International Morse Code pattern, dots for short signals and dashes for long ones, with spaces between letters. The letter cards let you check the spelling at a glance."),
        ("Can I convert my full name into Morse code?",
         "Yes — first name, surname or the complete name. Each word is encoded separately, with a slash commonly shown between words in written code, as in JOHN SMITH. Check spelling and spacing before copying the result for a gift or design."),
        ("Can I hear my name in Morse code?",
         "Yes. Press play and the tool sounds your name as short and long signals, with speed and pitch controls. Listening is how the rhythm becomes familiar; headphones make individual signals easier to pick out."),
        ("How do I use Morse code for a tattoo?",
         "Convert the name, then verify every letter and separator: read the cards against the spelling and paste the copied code into the decoder to confirm your name returns. Keep the original text beside the code when you brief the artist, and review the final stencil before it is applied."),
        ("Is every name possible to write in Morse code?",
         "Most names in the standard English alphabet encode directly. Accented letters mostly fold to their base letter and É has its own code; characters from other writing systems need transliteration into English spelling first. Anything unsupported is named, never guessed."),
        ("Can I use Morse code for a bracelet or necklace?",
         "Yes — dots and dashes translate naturally into beads, small metal pieces or engraved marks. Make sure the maker follows the correct letter order and keeps letter gaps wider than the gaps inside letters, so the name stays readable."),
    ],
    faq_heading="Name questions",
    related=[("text-to-morse-code", "Text to Morse Code", "Convert longer messages, dates and phrases."),
             ("morse-code-chart", "Morse Code Chart & Alphabet", "Look up each letter of your name in the full chart."),
             ("morse-code-practice", "Morse Code Practice", "Learn to recognise your name by ear, then everything else.")],
))

PAGES.append(dict(
    slug="sos-in-morse-code", mode="sos",
    title="SOS in Morse Code: Meaning, Pattern, and How to Send It",
    desc="SOS in Morse code is ...---... — three dots, three dashes and three dots sent as one continuous distress signal. Hear it, flash it, and learn its real history.",
    h1="SOS in Morse Code",
    lede="SOS in Morse code is ...---... — three dots, three dashes, and three dots. It is an internationally recognised distress signal used to communicate that someone needs urgent help. The pattern is sent as one continuous sequence, not as three separately spaced letters.",
    body="""
<h2>How SOS is sent in Morse code</h2>
<p>The signal uses the two basic Morse elements: a dot, or dit, is short; a dash, or dah,
lasts three times as long. Put three of each in the familiar order and the result is nine
elements long:</p>
<table><thead><tr><th>Part</th><th>Pattern</th><th>Signal length</th></tr></thead><tbody>
<tr><td>First group</td><td class="mono">...</td><td>Three short signals</td></tr>
<tr><td>Middle group</td><td class="mono">---</td><td>Three long signals</td></tr>
<tr><td>Last group</td><td class="mono">...</td><td>Three short signals</td></tr>
</tbody></table>
<p>Use the player above to hear and watch it properly. <b>Play SOS sound</b> sends the
continuous signal while the lamp lights in time; <b>Flash SOS</b> runs the lamp silently.
Speed is adjustable from 5 to 40 words per minute, starting at 12, and tone pitch from
400 to 900 hertz. Stop ends playback, and the copy button copies
<span class="mono">...---...</span> exactly as one unbroken signal.</p>

<h3>The timing of SOS</h3>
<p>Morse timing is built from the dot. A dot lasts one unit, a dash three, the silence
between elements inside a character one, the gap between letters three, and the gap
between words seven. SOS removes the normal letter gaps: only the one-unit silences
between its nine elements remain. Speed is measured in WPM, words per minute, using the
PARIS reference standard, but the pattern itself is recognisable at any steady speed.</p>

<h3>How to signal SOS with light or sound</h3>
<ol>
<li>Send three short signals.</li>
<li>Send three long signals, each about three times the length of a short one.</li>
<li>Send three short signals again, keeping only brief pauses between elements.</li>
<li>Pause, then repeat the complete sequence at brief intervals until help responds.</li>
</ol>
<p>With a torch, brief flashes are dots and longer flashes are dashes. A whistle, horn,
tapped pipe or flashing lamp can carry the same rhythm. Keep it steady rather than fast.
If you are in immediate danger, contact emergency services and use established rescue
methods whenever possible; do not rely on Morse code as your only request for help.</p>

<h2>What SOS means — and its real history</h2>
<p>SOS means urgent assistance is needed. It does not officially stand for “Save Our
Souls” or “Save Our Ship”; those phrases are later backronyms fitted to a pattern that
came first. German maritime radio regulations effective 1 April 1905 specified the
distress sequence purely as three dots, three dashes and three dots. The International
Radiotelegraph Convention signed in Berlin on 3 November 1906 adopted it worldwide from
1 July 1908. The pattern was chosen because it is distinctive, symmetrical and easy to
send or recognise under pressure.</p>
<p>It had a rival in CQD, used by Marconi operators from 1904. During the sinking of RMS
Titanic on 14–15 April 1912, her operators sent CQD first and then SOS, alternating them
through the night. Afterwards the international signal became the unquestioned standard.
Maritime Morse watchkeeping ended on 1 February 1999 when the satellite-based Global
Maritime Distress and Safety System took over, but SOS remains recognised in the
international collision regulations and is still taught worldwide.</p>

<h2>Is SOS a word or a Morse pattern?</h2>
<p>It is a distress pattern that happens to spell S-O-S when letter gaps are inserted:
S is <span class="mono">...</span> and O is <span class="mono">---</span>. For learning,
<span class="mono">... --- ...</span> is a useful written display. In transmission,
however, SOS is a prosign — one continuous <span class="mono">...---...</span> with no
letter spacing. That unbroken rhythm is part of what makes it stand out.</p>

<h2>Common SOS mistakes and myths</h2>
<ul>
<li><b>Adding letter spaces when sending.</b> Written spacing helps learners; the real
signal runs together.</li>
<li><b>Treating the backronym as the origin.</b> The sequence was specified before the
familiar phrases were attached to it.</li>
<li><b>Reversing the groups.</b> It begins and ends with dots: short, short, short; long,
long, long; short, short, short.</li>
<li><b>Making every element the same length.</b> Dashes must be clearly longer than dots,
or the rhythm disappears.</li>
<li><b>Assuming it is only for ships.</b> Its roots are maritime, but SOS is a general
distress signal.</li>
</ul>
<div class="callout warn"><b>Safety note:</b> never send SOS as a joke or casual test where
someone could reasonably believe an emergency is happening. False distress signals cause
confusion and can divert help from people who genuinely need it. Practise with the player
on this page instead.</div>

<h2>Related Morse code topics</h2>
<p>Use the <a href="../">Morse code translator</a> to convert messages in either direction,
the <a href="../morse-code-encoder/">encoder</a> to turn text into dots and dashes, or the
<a href="../morse-code-decoder/">decoder</a> to identify a sequence you have received. The
<a href="../morse-code-chart/">chart and alphabet</a> covers every letter, the five-element
number patterns and punctuation, while <a href="../morse-code-practice/">practice</a> trains
your ear to recognise rhythms without counting. In amateur radio, Morse is often called CW,
continuous wave; prosigns and Q-codes are separate operating conventions, not distress calls.</p>
<p>Three dots, three dashes, three dots — one continuous signal that means help is needed.</p>
""",
    faqs=[
        ("What is SOS in Morse code?",
         "SOS is ...---... in Morse code: three short signals, three long signals and three short signals. The sequence is transmitted continuously, without the usual gaps between letters. It is an internationally recognised distress signal indicating that urgent assistance is needed."),
        ("Why is SOS written as three dots, three dashes, and three dots?",
         "The pattern is distinctive and relatively easy to recognise. In International Morse Code, S is three dots and O is three dashes. Joined without letter gaps, they form a memorable rhythm that can be sent by radio, light or sound and identified through interference."),
        ("Does SOS stand for Save Our Souls or Save Our Ship?",
         "No. Those are popular phrases associated with SOS, not its original meaning. The signal was selected because its Morse pattern is distinctive and easy to transmit and recognise. It communicates a request for urgent help rather than spelling out a particular sentence."),
        ("Should SOS have spaces between the letters?",
         "For learning, SOS is sometimes displayed as ... --- ... to show the individual letters. The standard distress signal, however, is transmitted as one continuous sequence: ...---... . The normal letter gaps are omitted so it is recognised as a single signal."),
        ("Can SOS be sent with a flashlight?",
         "Yes. Give three short flashes, then three longer flashes, and finish with three short flashes. Each long flash should last about three times as long as a short one. Pause briefly, repeat when appropriate, and use emergency services whenever they are available."),
        ("Is SOS still used today?",
         "SOS remains a recognised distress signal, especially in Morse code and maritime practice. Modern ships and emergency services also use dedicated communication and alert systems. Anyone facing an emergency should use available emergency services and established rescue procedures first."),
    ],
    faq_heading="Frequently asked questions about SOS in Morse code",
    related=[("morse-code-practice", "Morse Code Practice", "Train your ear until rhythms like this are instant."),
             ("morse-code-chart", "Morse Code Chart & Alphabet", "S and O among the full alphabet, numbers and signs."),
             ("", "Morse Code Translator", "Convert ordinary text and Morse in either direction.")],
))

_EXTRA = {
"morse-code-to-text": """
<h2>Abbreviations you will meet in decoded text</h2>
<p>Decoded radio messages often look like alphabet soup, because operators compressed
everything they sent daily. CQ is a general call to any station. DE means “from”, so
<span class="mono">-.-. --.- / -.. .</span> reads CQ DE and a callsign follows. Q-codes
pack whole questions into three letters: QTH asks or states a location, QRM reports
interference, QSB describes fading signals, and a question mark after any of them turns
the statement into a question. Numbers join in too — 73 is best regards, 88 was love and
kisses in old telegraph slang, and RST followed by three digits is a signal report covering
readability, strength and tone.</p>
<p>None of this changes the decoding; the letters are the letters. But knowing the
shorthand stops a correctly decoded message looking like a mistake. If your paste decodes
to short clusters with digits among them, you are probably reading genuine operator traffic
rather than broken code. Plain-language messages, by contrast, decode into recognisable
words immediately. The boundary case is a callsign: a mix of letters and a digit, like a
number plate, unique to one station. Decode it as-is and resist the urge to “correct” it
into a word.</p>
""",
"text-to-morse-code": """
<h2>Sending what you converted</h2>
<p>Converted code begs to be sent, and the cheapest transmitter is a torch. Hold it steady,
flash dots briefly and dashes three times as long, and keep the pauses honest: one dot
between symbols of a letter, three between letters, seven between words. A phone torch
toggled by thumb works; so does tapping a table, blinking a room light, or pressing a
buzzer. The receiver's job gets dramatically easier if you send slower than feels natural.
Beginners rush the gaps, letters merge, and the message dissolves — the same failure the
decoder flags as unknown groups.</p>
<p>Old operators called a sender's personal rhythm their fist, and regular partners
recognised each other by it before any callsign was copied. A good fist is not fast; it is
even. Practise your converted message along with this page's playback at a slow speed,
tapping in time, until the ratios live in your hand rather than your head. Then send it
for real. If your receiver writes down exactly what you typed here, you have joined a
tradition that once spanned oceans on copper wire and still works with a torch and a dark
garden.</p>
""",
"morse-code-chart": """
<h2>International code versus the American original</h2>
<p>The chart above is international Morse, the version the world standardised for ships,
aircraft and radio. It is not quite the code Samuel Morse and Alfred Vail first put on
wires in the 1840s. American railroad Morse, used on landlines in the United States into
the twentieth century, included extra-long dashes and spaces inside some letters — C, O, R,
Y and Z among them — which made it expressive in skilled hands and miserable to print in a
table. European operators, working across languages and later across wireless, needed
something cleaner, and the continental code that became the international standard dropped
the internal spaces and regularised the timing.</p>
<p>That history explains small oddities in the modern chart. The accented É keeps its own
code because French-language traffic needed it. Punctuation accumulated as telegrams carried
money amounts, times and questions. And the letter frequencies the code favours are English
frequencies, a fossil of its birthplace. Other alphabets adapted the system with extra
codes of their own — Cyrillic, Greek, Hebrew, Arabic, Japanese kana — mapping their letters
onto the same dot-dash skeleton. This chart stays with the international Latin set, the one
a receiver anywhere on Earth is expected to know.</p>
""",
"morse-code-decoder": """
<h2>Decoding from recordings and screenshots</h2>
<p>Not all messy code arrives as text. Sometimes it is a screenshot of a waveform, a photo
of a blinking light's pattern written down by a friend, or an audio clip from a game where
beeps carry the clue. The route is the same: transcribe into dots and dashes with your best
guess at the gaps, paste the transcription here, and let the unknown-group report show
where your ears or eyes guessed wrong. Long beeps are dashes, short ones dots, and the
silences carry as much information as the sounds — a pause roughly three dots long ends a
letter, seven ends a word.</p>
<p>Games and puzzles add their own traps. Some use a fixed speed with exaggerated gaps,
which transcribes cleanly. Others layer the beeps under music or speech, so a symbol or
two goes missing and one group refuses to decode while its neighbours read perfectly. That
pattern — clean text, single flagged group — points at the recording, not at you. Try the
neighbouring letters one symbol longer or shorter and see which completes a word. Context
is the oldest error-correction code there is, and Morse, designed for noisy wires and tired
operators, leans on it heavily.</p>
""",
"morse-code-encoder": """
<h2>Prosigns: letters sent as one</h2>
<p>Some of the most useful Morse is not letters at all but prosigns — procedural signals
sent as a single unbroken group. AR, <span class="mono">.-.-.</span>, marks the end of a
message; it happens to share its pattern with the plus sign. SK, <span class="mono">...-.-</span>,
means end of contact, the final sign-off. BT, <span class="mono">-...-</span>, separates
sections of a message and doubles as the equals sign. KN invites a specific station to
reply. SOS is the most famous prosign of all, which is why it runs together instead of
pausing between S, O and S.</p>
<p>Encoding prosigns with this tool needs one manual step: type the letters, then remove
the space between them in the output, because the encoder quite correctly spaces ordinary
letters. The breakdown table still helps — it shows each letter's code so you can fuse them
accurately. Written down, prosigns are often shown with a bar over the letters, like
<span class="mono">AR</span> with a line above, to warn the reader that no gap belongs
inside. If you are preparing a message for a real operator, a correctly sent SK at the end
says you know the customs, not just the alphabet.</p>
""",
"morse-code-practice": """
<h2>The Koch method, for when the quiz feels easy</h2>
<p>Serious learners eventually meet the Koch method, named after the German psychologist
Ludwig Koch. Its rules are strict: characters are always sent at full target speed, around
20 words per minute, and you begin with just two characters, copying random strings until
you score ninety percent, then add one more character and repeat. No slowing down, no
counting, no familiar words to guess from. It feels brutal for a week and then produces
exactly the reflex this quiz is warming up — recognition without thought.</p>
<p>This page's drill is the gentler on-ramp: four choices, your own speed, words when you
want them. Use it to learn what the characters sound like and to find your confusions.
When letters at 20 WPM score consistently high and the streaks run long, graduate to
writing down random groups with no options, Koch-style, even if the first sessions humble
you. The two approaches agree on the essential point: Morse is learned by ear, at speed,
in small daily doses, and every shortcut that involves counting dots is a debt you repay
later with interest.</p>
""",
"your-name-in-morse-code": """
<h2>Names across alphabets</h2>
<p>This tool encodes names written in the Latin alphabet, folding most accented letters to
their plain form. Names that begin life in other scripts — Urdu, Arabic, Cyrillic, Greek,
Chinese — need transliteration first: write the name as it is spelled in English documents,
then encode that spelling. That is not a compromise invented here; it is how international
Morse has always handled names across borders, and how callsigns and telegrams carried them.
If two spellings of your name circulate, encode the one on your passport or the one your
family uses, and keep the downloaded file so the choice stays consistent across gifts and
engravings.</p>
<p>Initials deserve a mention too. A monogram in Morse — two or three letters with a slash
or a wide gap between — makes a compact mark for bookplates, tool handles and luggage tags,
and it decodes only for people who know the code, which is rather the point. Pair initials
with a year and the digits' five-symbol regularity frames the letters like a border. Whatever
form you choose, the checking ritual stays the same: cards against spelling, decoder round
trip, then commit. A name is small enough to check three times and personal enough to be worth checking three times, especially when the finished piece is a gift somebody will keep for years.</p>
""",
"sos-in-morse-code": """
<h2>Other distress words: Mayday and Pan-pan</h2>
<p>SOS belongs to Morse; voice radio has its own vocabulary. Mayday, from the French
<i>m'aidez</i> — help me — is the spoken distress call for grave and imminent danger.
Pan-pan signals urgency that has not yet become distress, while Sécurité announces safety
information such as a hazard to navigation. The priority is the same one Morse operators
used to clear a frequency: distress first, urgency next, safety after.</p>
<p>Old maritime Morse watchkeeping even scheduled silence. Twice an hour on 500 kilohertz,
stations observed three-minute silent periods so a weak SOS would not be buried under
routine traffic. Satellite systems made that ritual obsolete, but the principle survives:
the signal meaning “life at risk” outranks everything, and everyone else stops talking.</p>
""",
}
for _page in PAGES:
    if _page["slug"] in _EXTRA:
        _page["body"] = _page["body"] + _EXTRA[_page["slug"]]


def company(slug, title, desc, h1, lede, body, faqs=None):
    PAGES.append(dict(slug=slug, mode=None, company=True,
                      title=title, desc=desc, h1=h1, lede=lede, body=body,
                      faqs=faqs or [],
                      related=[("", "Morse Code Translator", "Back to the translator."),
                               ("morse-code-chart", "Morse Code Chart & Alphabet", "The full reference chart."),
                               ("contact", "Contact", "WhatsApp and phone details.")]))

company("about", "About — Morse Code Translator",
        "Who runs this Morse code translator, why it exists, and the principles behind it: free, private, built to the international standard.",
        "About this site",
        "A small, free tool for turning words into signals and signals back into words — built carefully, kept honest, and run by one person.",
        """
<h2>Who is behind it</h2>
<p>This site is built and operated by <b>Muhammad Mansoor Haidar</b>. It is one of a small
family of free utility sites he maintains, each devoted to a single job done properly
rather than a sprawling portal doing everything adequately. Morse code earned its own site
because it refuses to die: schools teach it, radio amateurs use it nightly, jewellers
engrave it, and somebody, somewhere, is always squinting at dots on a bracelet wondering
what they say.</p>
<h2>What the site promises</h2>
<ul>
<li><b>Correctness first.</b> The character set follows ITU-R Recommendation M.1677-1, the
international standard, and the few widely used signs outside that core list are labelled
as extensions rather than passed off as standard.</li>
<li><b>Privacy by architecture.</b> Conversion and sound run in your browser. There is no
account system because there is nothing to account for.</li>
<li><b>No invented authority.</b> No fake testimonials, no borrowed credentials, no ratings
nobody gave. The history pages say what is documented and flag what is folklore, like the
“save our souls” story.</li>
<li><b>Honest limits.</b> Characters Morse cannot represent are named, unknown code groups
are reported, and the practice quiz admits that multiple choice flatters you.</li>
</ul>
<h2>How it is made</h2>
<p>Plain HTML, CSS and JavaScript, with no heavy frameworks. Three Google Fonts families
(Plus Jakarta Sans for headings, Inter for text, JetBrains Mono for Morse code) keep
headings crisp and every dot and dash easy to count; if the fonts cannot load, the site
falls back to clean system fonts and every tool keeps working. The conversion engine is a small
shared module covered by automated tests — round-trip encoding, punctuation, messy pasted
code, timing schedules — so a change that broke a letter would be caught before it reached
you. The <a href="../methodology/">methodology page</a> describes the standard, timing
ratios and testing in more detail, and <a href="../sources/">sources</a> lists what the
factual pages rest on.</p>
<p>If you spot an error — a wrong code, a doubtful date, a page that misbehaves on your
phone — the <a href="../contact/">contact page</a> has the fastest ways to reach the
operator. Corrections are welcome and acted on; a reference tool that cannot be corrected
is just a rumour with good typography.</p>
""")

company("contact", "Contact — Morse Code Translator",
        "Contact Morse Code Translator by WhatsApp or phone. Corrections, suggestions and bug reports welcome.",
        "Contact",
        "Corrections, suggestions, or a page misbehaving on your phone — WhatsApp is fastest, and the phone number is the same.",
        f"""
{contact_icons()}
<h2>What to send</h2>
<p>The most useful messages are specific. If a code looks wrong, say which character and
what you expected. If a page misbehaves, mention your phone or browser and what you tapped
before it went wrong. If a historical claim seems doubtful, point at the sentence. Vague
reports (“the site is broken”) force a round of questions; precise ones usually get fixed
the same day they are read.</p>
<p>Suggestions are equally welcome: a character set you need, a practice mode you wish
existed, a language you would like the interface in. Not every suggestion can be built, but
every one is read by the person who would build it, because there is no support department
here — just Muhammad Mansoor Haidar, who operates the site.</p>
<h2>About email</h2>
<p>Email works too: <a href="mailto:mansoorchaudary71@gmail.com">mansoorchaudary71@gmail.com</a>.
The site's permanent domain is still being arranged, so for now the operator's real
Gmail address is published rather than an invented support address that might not
survive the move. Once the domain is settled, a proper support address will replace
it here and in the footer. WhatsApp remains the fastest route.</p>
<h2>Response expectations</h2>
<p>This is a free tool run alongside other work, so replies are not instant around the
clock. Messages are answered in the order they arrive, corrections first. If your question
is really “what does this code say”, the <a href="../morse-code-decoder/">decoder</a> will
answer faster than any human — paste it there, and only write in if the result looks wrong.</p>
""")

company("privacy", "Privacy Policy — Morse Code Translator",
        "Privacy policy: conversion runs in your browser, nothing you type is uploaded, and the site sets Google Analytics Cookies of its own.",
        "Privacy Policy",
        "The short version: what you type stays on your device. The longer version below explains the few places data exists at all.",
        """
<h2>What you type</h2>
<p>Text and Morse code entered into any tool on this site are processed entirely inside
your browser tab using JavaScript. They are not transmitted to a server, not stored in a
database, and not visible to the site operator. Closing or reloading the tab discards them.
The download buttons create files locally on your device; the copy buttons use your
clipboard locally. The practice quiz keeps its score in page memory only.</p>
<h2>Cookies and tracking</h2>
<p>The site itself sets no cookies and runs no analytics or advertising scripts at the time
of writing. Its typefaces (Plus Jakarta Sans, Inter and JetBrains Mono) are loaded from
Google Fonts, so your browser contacts Google's font servers when a page opens and Google
receives the technical details any font request carries, such as your IP address and
browser type. Nothing you type into a tool is sent with that request. If that ever changes — for example, if advertising is added to cover hosting
costs — this policy and the <a href="../cookie-policy/">cookie policy</a> will be updated
before or as the change happens, and any consent mechanism required by your region will be
put in place. You will not be tracked first and informed later.</p>
<h2>Hosting logs</h2>
<p>Like essentially every website, the hosting provider that serves these pages may keep
standard server logs: IP address, browser type, pages requested, timestamps. Those logs
exist for security and reliability, are controlled by the hosting provider under its own
policy, and are not used by this site to profile visitors. No account data exists to leak,
because there are no accounts.</p>
<h2>External links</h2>
<p>Some pages link outward, chiefly to sources and to WhatsApp on the contact page.
Following those links takes you to services with their own privacy policies, which this
site does not control. A WhatsApp message, for instance, is governed by WhatsApp's terms
once you choose to send it.</p>
<h2>Children</h2>
<p>The tools are suitable for classroom use and collect no personal information from anyone,
children included. Teachers can use the translator, chart and practice quiz without creating
accounts or handing over pupil data, because there is nowhere for such data to go.</p>
<h2>Changes</h2>
<p>If this policy changes materially, this page will be updated.
Questions about privacy can be sent through the
<a href="../contact/">contact page</a>.</p>
""")

company("terms", "Terms of Use — Morse Code Translator",
        "Terms of use for this free Morse code translator: fair use, no warranty, and your responsibility for how converted code is used.",
        "Terms of Use",
        "Plain terms for a free tool: use it freely, check important output, and do not misuse distress signals.",
        """
<h2>Using the site</h2>
<p>You may use the translator, chart, practice quiz and related pages free of charge, for
personal, educational and commercial purposes — including checking code before engraving,
printing classroom materials, or preparing a message to send. No account or permission is
needed. Automated scraping that burdens the hosting, attempts to disrupt the service, or
misrepresenting this site's output as an official standard are not permitted.</p>
<h2>Accuracy and your responsibility</h2>
<p>The character set follows ITU-R Recommendation M.1677-1 and the engine is covered by
automated tests, but the tools are provided “as is”, without warranty of any kind. Before
committing converted code to anything permanent or safety-related — metal, skin, signage,
a real transmission — verify it independently, for example by decoding it back and
comparing. The operator is not liable for losses arising from reliance on output that was
not checked.</p>
<h2>Distress signals</h2>
<p>The SOS page exists for education and practice within the page. Sending a real distress
signal by radio, light or sound when no emergency exists may be an offence where you live
and endangers others by diverting rescue resources. Nothing on this site authorises or
encourages that.</p>
<h2>Content and intellectual property</h2>
<p>Morse code itself belongs to everyone; it is a nineteenth-century standard. The writing,
design and code of this site belong to Muhammad Mansoor Haidar. Short quotations with
attribution and a link are welcome. Wholesale copying of pages to pass off as your own
site is not.</p>
<h2>Availability and changes</h2>
<p>The site may change, move to its permanent domain, or be unavailable during maintenance
without notice. These terms may be updated; continued use after an update means acceptance
of the new version, and material changes will be noted on this page.</p>
""")

company("cookie-policy", "Cookie Policy — Morse Code Translator",
        "Cookie policy: this site currently sets no cookies of its own and explains what would change if advertising or analytics were added.",
        "Cookie Policy",
        "Currently simple: this site sets no cookies of its own. Here is what that means and what would trigger an update.",
        """
<h2>The current position</h2>
<p>At present, this website does not set cookies, does not use local
storage to track you — the only thing stored is your Accept/Decline choice on the cookie
notice, kept in your browser so the notice does not nag you on every page — and loads no
third-party analytics or advertising scripts. The one
third-party load is Google Fonts, which serves the site's typefaces; it is not used by
this site to track you. Your
browser may still store ordinary cache files so pages load faster on a return visit; those
are under your browser's control and contain copies of public pages, not a profile of you.</p>
<h2>Why a policy exists anyway</h2>
<p>Because “no cookies today” is a statement with a shelf life. Free tools often add
advertising eventually to cover domain and hosting costs, and advertising networks
typically use cookies. If that day comes for this site, this page will be rewritten to name
what is set, by whom, for how long, and how to refuse it — and a consent banner will appear
where the law requires one, before non-essential cookies are placed. The
<a href="../privacy/">privacy policy</a> will be updated at the same time.</p>
<h2>What you can do regardless</h2>
<p>Your browser lets you block or delete cookies for any site, and this site's tools will
keep working with cookies fully blocked, because they never depended on them. Private or
incognito windows likewise work normally; conversion happens in the tab either way.</p>
<h2>Questions</h2>
<p>If you believe this site has set a cookie the policy does not mention, that is a bug
worth reporting through the <a href="../contact/">contact page</a>, ideally with the cookie
name your browser shows. Accuracy here is part of the site's basic promise: say what the
site does, do what the site says.</p>
""")

company("disclaimer", "Disclaimer — Morse Code Translator",
        "Disclaimer: educational tool, not an emergency service; verify code before permanent or safety-related use.",
        "Disclaimer",
        "What this site is — a free educational reference — and what it is not, stated plainly so nobody relies on it for the wrong thing.",
        """
<h2>Not an emergency service</h2>
<p>This website cannot receive, relay or respond to distress signals. The SOS player makes
sound and light on your own device only. In a genuine emergency, contact your local
emergency services by the fastest means available — phone, radio distress channels, or
physical signalling to people who can actually see or hear you. Do not practise distress
signals on real channels.</p>
<h2>Educational reference</h2>
<p>Historical and technical explanations are written for general education, based on the
sources listed on the <a href="../sources/">sources page</a>. They are summaries, not
replacements for the full ITU standard or for qualified instruction in radio procedure,
navigation or safety. Maritime and aviation signalling are regulated activities; follow
the rules and training of the relevant authority, not a web page.</p>
<h2>Verify before committing</h2>
<p>Converted code should be independently checked before it is engraved, tattooed, printed
in quantity, or transmitted where accuracy matters. The tools report characters they cannot
represent and groups they cannot decode, but they cannot know whether the text you typed
was the text you meant. The operator accepts no liability for outcomes of unchecked use.</p>
<h2>External content</h2>
<p>Links to outside sites are provided for reference. Their content, availability and
policies are outside this site's control, and a link is not an endorsement of everything
the destination publishes. If a linked source moves or changes, the
<a href="../contact/">contact page</a> is the place to flag it.</p>
""")

company("methodology", "Methodology — How This Morse Translator Works",
        "Methodology: ITU-R M.1677-1 character set, 1:3:7 timing ratios, PARIS speed standard, normalisation rules and automated tests.",
        "Methodology",
        "How the conversion, timing and cleanup actually work — the standard followed, the ratios used, and the tests that guard them.",
        """
<h2>The character set</h2>
<p>Letters A–Z, digits 0–9, the accented É, and punctuation follow ITU-R Recommendation
M.1677-1, “International Morse code”, the current international definition maintained by
the International Telecommunication Union. Three widely used signs outside that core list —
exclamation mark, ampersand and dollar sign — are supported but labelled “extended” on the
chart, so nobody mistakes common practice for the standard itself. Other accented letters
fold to their base letter, and characters with no mapping are reported rather than
invented.</p>
<h2>Timing and speed</h2>
<p>Playback uses the standard ratios: a dash is three dots; silence inside a character is
one dot, between characters three, between words seven. The SOS prosign is the deliberate
exception, sent with single-dot gaps throughout. Speed follows the PARIS reference word,
which occupies fifty units including its trailing word gap, giving a unit length of
1200 ÷ WPM milliseconds. Tones are sine waves generated with the Web Audio API, with short
gain ramps at each edge so elements start and stop without clicks.</p>
<h2>Normalisation of pasted code</h2>
<p>Before decoding, input is normalised: bullet and middle dots become dots; en dashes, em
dashes and underscores become dashes; vertical bars and line breaks become word dividers;
repeated spaces collapse. Word gaps may be written as a slash, three spaces, or a line
break. Unknown groups decode as � and are listed, because a visible failure is more useful
than a confident guess.</p>
<h2>Testing</h2>
<p>The shared engine is covered by automated Node tests: every character round-trips
through encode and decode; punctuation and digits match the standard; messy variants
normalise correctly; unknown groups are reported; SOS timing and the PARIS unit formula
produce exact expected durations; empty and unsupported input behave sanely. Site checks
additionally verify internal links, page word counts and content similarity, so cluster
pages stay genuinely distinct rather than reworded copies. Run details are in the project
README.</p>
<h2>What is not claimed</h2>
<p>No accuracy percentage is advertised, because conversion of well-formed input is exact
by construction, and malformed input is flagged rather than scored. The practice quiz is a
drill, not a certification. Historical statements rest on the
<a href="../sources/">listed sources</a>; where folklore and documentation differ — the SOS
backronyms above all — the documentation wins and the page says so.</p>
""")

company("sources", "Sources — Morse Code Translator",
        "Sources behind the factual pages: the ITU Morse standard, SOS adoption history and timing rules.",
        "Sources",
        "The documents the factual claims on this site rest on, so you can check them rather than take the site's word for anything.",
        """
<h2>The standard</h2>
<ul>
<li><b>ITU-R Recommendation M.1677-1, “International Morse code”</b> (International
Telecommunication Union, approved October 2009). Defines the characters, punctuation and
the 1:3:7 spacing ratios used by every tool here. A copy of the recommendation text is
available at <a href="https://www.morsecode.nl/ITU-R-M%201677-International-Morse-code.pdf"
rel="noopener">morsecode.nl</a>.</li>
</ul>
<h2>SOS history</h2>
<ul>
<li><b>SOS signal — history and adoption</b>, summarising the German regulations effective
1 April 1905, the International Radiotelegraph Convention signed in Berlin on 3 November
1906 and effective 1 July 1908, and the replacement of maritime Morse watchkeeping by
GMDSS in 1999: <a href="https://en.wikipedia.org/wiki/SOS_signal" rel="noopener">
en.wikipedia.org/wiki/SOS_signal</a>. The SOS page follows this account, including that the
signal was specified as a sequence, not as initials.</li>
</ul>
<h2>Card photographs</h2>
<p>The “Keep going” card photographs are freely licensed Wikimedia Commons images,
converted to WebP and cropped for the cards. Credit is due to their creators:</p>
<ul>
<li>Translator — <a href="https://commons.wikimedia.org/wiki/File:Telegraph_key_found_in_Viet_Cong_tunnel.jpg" rel="noopener">telegraph key</a> by ArnoldReinhold, CC BY-SA 4.0.</li>
<li>Morse Code to Text — <a href="https://commons.wikimedia.org/wiki/File:Wireless_Operator_Sending_Messages_from_SS_Olympic_Radio_Station.jpg" rel="noopener">wireless operator, SS Olympic</a>, public domain (1912).</li>
<li>Text to Morse Code — <a href="https://commons.wikimedia.org/wiki/File:Writing_the_Moment_(Unsplash).jpg" rel="noopener">Writing the Moment</a> by rawpixel.com, CC0.</li>
<li>Chart — <a href="https://commons.wikimedia.org/wiki/File:EB1911_Telegraph_-_Morse_alphabets_-_international_code.jpg" rel="noopener">Morse alphabets, Encyclopaedia Britannica 1911</a>, public domain.</li>
<li>Decoder — <a href="https://commons.wikimedia.org/wiki/File:Old_vintage_radio_-_Offenburg.jpg" rel="noopener">old vintage radio</a> by th_norge, CC BY 4.0.</li>
<li>Encoder — <a href="https://commons.wikimedia.org/wiki/File:Telegraph_Key_%26_Relay_-_Victorian_Telegraph_Service,_1860s.jpg" rel="noopener">telegraph key and relay, 1860s</a>, Museums Victoria, CC BY 4.0.</li>
<li>Practice — <a href="https://commons.wikimedia.org/wiki/File:Man_listening_to_regenerative_receiver_1922.jpg" rel="noopener">listening to a regenerative receiver, 1922</a>, public domain.</li>
<li>Your Name — <a href="https://commons.wikimedia.org/wiki/File:Bracelet_with_Grapevine_Pattern_MET_DP30625_17.190.148.jpg" rel="noopener">bracelet with grapevine pattern</a>, Metropolitan Museum of Art, CC0.</li>
<li>SOS — <a href="https://commons.wikimedia.org/wiki/File:Aldis_Signal_Lamp_IBCC.jpg" rel="noopener">Aldis signal lamp</a> by Catlemur, CC BY-SA 4.0.</li>
<li>Contact — <a href="https://commons.wikimedia.org/wiki/File:House_interior_with_an_old_wall-mounted_telephone,_%C3%8Ele_d%27Orl%C3%A9ans.jpg" rel="noopener">old wall-mounted telephone</a> by Wilfredo Rodríguez, CC0.</li>
</ul>
<h2>How sources are used</h2>
<p>Character codes and timing come from the standard, not from other translator websites,
which is why the three extended signs are labelled instead of silently included. Dates on
the SOS page are the documented regulatory dates; phrases like “save our souls” are
identified as later backronyms. The 1844 Washington–Baltimore message, “What hath God
wrought”, and the roles of Samuel Morse and Alfred Vail are matters of settled historical
record and are stated without embellishment — no invented quotations, no dramatised
details.</p>
<p>If you find a claim here that the sources do not support, or a better primary source
that contradicts one, send it through the <a href="../contact/">contact page</a>.
Corrections with sources are the fastest kind to act on.</p>
""")



# --- Company-page SEO completion (2026-12-28): fuller titles/descriptions,
# unique extra sections, FAQs with schema, per-page schema type and related
# links. Facts only: every feature named below exists on the site today. ---
_COMPANY_SEO = {
 "about": dict(schema_type="AboutPage",
   title="About Morse Code Translator — Free, Private, Standards-Based",
   desc="About Morse Code Translator: who operates it, the nine free tools it offers, and its promises on correctness, privacy and honest limits.",
   related=[("", "Morse Code Translator", "Text to Morse and back, with sound."),
            ("morse-code-practice", "Morse Code Practice", "Learn by ear with the quiz."),
            ("morse-code-chart", "Morse Code Chart", "The full reference chart.")],
   body="""
<h2>The nine tools</h2>
<p>The site is organised as one cluster, so each job has its own page:
<a href="../">translator</a> for both directions,
<a href="../morse-code-to-text/">Morse to text</a> and
<a href="../text-to-morse-code/">text to Morse</a> for single-direction work, the
<a href="../morse-code-chart/">chart</a> as the printable reference, the
<a href="../morse-code-decoder/">decoder</a> for messy pasted code, tap input and audio
files, the <a href="../morse-code-encoder/">encoder</a> with its character breakdown,
<a href="../morse-code-practice/">practice</a> for learning by ear,
<a href="../your-name-in-morse-code/">your name in Morse</a> for gifts and engraving, and
<a href="../sos-in-morse-code/">SOS</a> explained properly. Every tool can play sound;
most can also flash the message as light, vibrate it on supported phones, repeat it,
download it as a WAV file, or copy a share link.</p>
<h2>Update policy</h2>
<p>Pages carry a visible last-updated date, and material changes to the privacy, cookie
or terms pages are dated on the page itself. Features are only described once they work:
if a button is on a page, it does what its label says, and known limits — such as
iPhones blocking website vibration — are stated where you meet them, not buried here.</p>
""",
   faqs=[("Who operates Morse Code Translator?",
          "Muhammad Mansoor Haidar builds and operates the site. There is no company or support department behind it; corrections go to him directly through the contact page."),
         ("Is the translator really free?",
          "Yes. All nine tools are free with no account and no sign-up. If advertising is ever added to cover costs, the privacy and cookie policies will say so before it happens."),
         ("Why does Morse code have its own site?",
          "Because it is still used — in classrooms, amateur radio, jewellery, puzzles and games — and a single-purpose site can keep the standard, timing and history accurate instead of treating Morse as a novelty widget."),
         ("How do I report a mistake?",
          "Use the contact page and name the character, page or sentence that looks wrong. Corrections with a source are the fastest to act on.")]),
 "contact": dict(schema_type="ContactPage",
   title="Contact Morse Code Translator — WhatsApp, Phone and Email",
   desc="Contact Morse Code Translator by WhatsApp, phone or email for corrections, bug reports and suggestions. WhatsApp is the fastest route.",
   related=[("", "Morse Code Translator", "Back to the translator."),
            ("morse-code-decoder", "Morse Code Decoder", "Decode a message instantly."),
            ("morse-code-chart", "Morse Code Chart", "Every character, click to hear.")],
   body="""
<h2>Before you write</h2>
<p>Three questions answer themselves faster here than by message. “What does this code
say?” — paste it into the <a href="../morse-code-decoder/">decoder</a>, which also
accepts tap input and audio files. “Is this letter right?” — the
<a href="../morse-code-chart/">chart</a> shows every character with its spoken form, and
clicking a card plays it. “How do I learn this?” — start with
<a href="../morse-code-practice/">practice</a> listening mode at a comfortable speed.
Write in when the answer those pages give looks wrong; that is exactly the report that
improves the site.</p>
<h2>What not to send</h2>
<p>Never send passwords, payment details, identity documents or one-time codes — nothing
on this site needs them, and anyone asking for them in this site's name is not the
operator. Do not use these contact routes for emergencies: this site cannot receive or
relay distress signals, as the <a href="../disclaimer/">disclaimer</a> explains. For a
genuine emergency, contact your local emergency services directly.</p>
""",
   faqs=[("What is the fastest way to contact the operator?",
          "WhatsApp, using the button on this page. The phone number is the same; email also works but is usually slower."),
         ("Can you decode a message for me personally?",
          "The decoder does it instantly and privately, including messy pasted code, tap input and clean audio recordings. Write in only if its result looks wrong."),
         ("Do you accept feature suggestions?",
          "Yes — a character set, practice mode or language you need is useful to know about. Not every suggestion can be built, but every one is read."),
         ("How quickly will I get a reply?",
          "The site is run alongside other work, so replies are not instant around the clock. Corrections are answered first, in the order messages arrive.")]),
 "privacy": dict(schema_type="WebPage",
   title="Privacy Policy — Morse Code Translator",
   desc="Privacy policy for Morse Code Translator: conversion, sound, flash, WAV downloads and audio decoding all run in your browser; nothing you type is uploaded.",
   related=[("", "Morse Code Translator", "Back to the translator."),
            ("morse-code-decoder", "Morse Code Decoder", "Tap, paste or audio input."),
            ("contact", "Contact", "Privacy questions and corrections.")],
   body="""
<h2>Share links, downloads and audio files</h2>
<p>The share-link button copies a link whose message sits after the # in the address.
That fragment is read by the page in the recipient's browser; browsers do not send the
fragment to the hosting server. Treat a share link like the message itself: anyone who
has the link can read it. WAV and text downloads are generated on your device. An audio
file chosen on the <a href="../morse-code-decoder/">decoder</a> page is decoded by your
browser's audio engine and analysed locally; the file is not uploaded. Flash, vibration
and repeat playback likewise happen entirely on your device, and the site search runs
against an index that ships with the page — your search words are not sent anywhere.</p>
<h2>Your choices</h2>
<p>Because the tools hold nothing about you, there is no account to delete and no profile
to export. Clearing your browser's site data removes the cookie-notice preference and
cached pages. Blocking cookies entirely still leaves every tool working, as the
<a href="../cookie-policy/">cookie policy</a> describes.</p>
""",
   faqs=[("Is my text sent to a server?",
          "No. Conversion, playback, flash, vibration, WAV generation, audio-file decoding and site search all run in your browser tab. Closing the tab discards what you typed."),
         ("Does a share link expose my message?",
          "The message is inside the link after the #, so anyone with the link can read it. The fragment is not sent to the hosting server, but share links should still be treated like the message itself."),
         ("Are uploaded audio files stored?",
          "No. The decoder reads the file with your browser's audio engine and analyses it locally. Nothing is uploaded or kept."),
         ("Does the site use analytics or advertising trackers?",
          "Not at the time of writing. The only third-party load is Google Fonts. If that changes, this policy and the cookie policy will be updated before or as it happens.")]),
 "terms": dict(schema_type="WebPage",
   title="Terms of Use — Morse Code Translator (Free Tools, Fair Use)",
   desc="Terms of use for the free Morse Code Translator tools: permitted personal, educational and commercial use, accuracy limits, and distress-signal rules.",
   related=[("", "Morse Code Translator", "Back to the translator."),
            ("morse-code-chart", "Morse Code Chart", "Every character, click to hear."),
            ("sos-in-morse-code", "SOS in Morse Code", "The signal, explained properly.")],
   body="""
<h2>Files, share links and audio</h2>
<p>Files you generate here — WAV sound, text downloads, printed charts — are yours to
use, including commercially, without attribution, though a link back is appreciated.
Share links you create are your responsibility: they contain the message in readable
form, so send them only to people you intend to read it. Only decode audio recordings
you have the right to use, and remember the audio decoder is tuned for clean beeps; its
output on noisy recordings must be checked before you rely on it, exactly like any
other output under the accuracy section above.</p>
<h2>Flash and vibration safety</h2>
<p>Full-screen flash playback is deliberately capped at a slow signalling speed and can
be stopped with a tap or the Escape key. Even so, if flashing light affects you, do not
use flash mode; sound and vibration carry the same message. Never flash or sound a
distress pattern where it could be mistaken for a real call for help.</p>
""",
   faqs=[("Can I use the output commercially?",
          "Yes. Converted code, WAV files, text downloads and printed charts may be used for personal, educational and commercial purposes without permission or payment."),
         ("Is the output guaranteed correct?",
          "The character set follows ITU-R M.1677-1 and the engine is test-covered, but the tools are provided as is. Verify code independently before engraving, printing in quantity or transmitting where accuracy matters."),
         ("Can I copy the site's pages to my own site?",
          "Short quotations with attribution and a link are welcome. Wholesale copying to pass the pages off as your own is not permitted; Morse code itself belongs to everyone."),
         ("What happens if the terms change?",
          "Material changes are noted on this page with its last-updated date. Continued use after an update means acceptance of the new version.")]),
 "cookie-policy": dict(schema_type="WebPage",
   title="Cookie Policy — Morse Code Translator",
   desc="Cookie policy for Morse Code Translator: Google Analytics Cookies, one stored cookie-notice preference, Google Fonts explained, and what would change with ads.",
   related=[("", "Morse Code Translator", "Back to the translator."),
            ("morse-code-practice", "Morse Code Practice", "Learn by ear with the quiz."),
            ("contact", "Contact", "Report a cookie we did not mention.")],
   body="""
<h2>Exactly what is stored</h2>
<table><thead><tr><th>Item</th><th>Where</th><th>Why</th><th>How long</th></tr></thead>
<tbody>
<tr><td><span class="mono">morse-cookie-consent</span></td><td>Browser local storage</td>
<td>Remembers your Accept/Decline choice so the notice does not reappear on every page</td>
<td>Until you clear this site's data in your browser</td></tr>
<tr><td>Cached pages, fonts and images</td><td>Browser cache</td>
<td>Faster repeat visits; copies of public files, not a profile</td>
<td>Controlled by your browser settings</td></tr>
</tbody></table>
<p>No advertising, analytics or social-media cookies are set, and no tool input —
text, Morse, audio files or search words — is stored at all. The
<a href="../privacy/">privacy policy</a> covers the one third-party request, Google
Fonts, in full.</p>
""",
   faqs=[("Does this site set tracking cookies?",
          "No. The only stored item is your cookie-notice choice in local storage, kept so the banner does not nag you on every page."),
         ("Will the tools work with cookies blocked?",
          "Yes. Conversion, sound, flash, downloads and search never depended on cookies, so blocking them changes nothing."),
         ("How do I remove the stored preference?",
          "Clear this site's data in your browser settings. The cookie notice will simply appear once more on your next visit."),
         ("What if advertising is added later?",
          "This page will be rewritten first to name what is set, by whom, for how long and how to refuse it, with a consent mechanism where the law requires one.")]),
 "disclaimer": dict(schema_type="WebPage",
   title="Disclaimer — Morse Code Translator",
   desc="Disclaimer for Morse Code Translator: an educational reference, not an emergency service; verify code and audio-decoder output before relying on it.",
   related=[("sos-in-morse-code", "SOS in Morse Code", "Sound, light and history."),
            ("morse-code-chart", "Morse Code Chart", "Every character, click to hear."),
            ("morse-code-decoder", "Morse Code Decoder", "Tap, paste or audio input.")],
   body="""
<h2>Audio decoding and flash limits</h2>
<p>The audio-file decoder is tuned for clean, steady beeps in a quiet recording. Music,
speech, echo, weak signals or uneven hand-keying can produce wrong letters, and the
tool cannot know it has misheard. Read the dots and dashes it reports, compare them
against the recording, and treat doubtful output as a starting point, not a transcript.
Flash playback is capped at a slow signalling speed for safety and stops on tap or
Escape, but people affected by flashing light should use sound or vibration instead.</p>
<h2>No professional advice</h2>
<p>Nothing here is legal, medical, navigational or radio-operating advice. Licensing,
transmission rules and distress procedure are set by your national authority and the
international regulations; follow those, and qualified instruction, over any summary on
this site. Historical pages are educational summaries of the
<a href="../sources/">listed sources</a>, not primary documents.</p>
""",
   faqs=[("Can this site receive or relay an SOS?",
          "No. The SOS player makes sound and light on your own device only. In a real emergency, contact local emergency services by the fastest means available."),
         ("How accurate is the audio decoder?",
          "On clean beeps it is exact by timing; on noisy, musical or echoing recordings it can misread. Always check its dots and dashes against the recording."),
         ("Is flash mode safe for everyone?",
          "It is capped at a slow signalling speed and stops instantly, but anyone affected by flashing light should use sound or vibration instead."),
         ("Can I rely on converted code for a tattoo or engraving?",
          "Only after independent checking — decode it back, compare letter by letter against the chart, and show the checker the exact spelling you intend.")]),
 "methodology": dict(schema_type="WebPage",
   title="Methodology — How the Morse Translator Works",
   desc="Methodology: ITU-R M.1677-1 character set, 1:3:7 timing, PARIS and Farnsworth speed, WAV generation, tap timing, audio analysis and automated tests.",
   related=[("contact", "Contact", "WhatsApp and phone details."),
            ("morse-code-chart", "Morse Code Chart", "Every character, click to hear."),
            ("morse-code-decoder", "Morse Code Decoder", "Tap, paste or audio input.")],
   body="""
<h2>Farnsworth spacing, volume and WAV files</h2>
<p>Learners often need characters sent briskly with longer thinking gaps. The letter
spacing control does exactly that: character elements keep the chosen speed while
letter and word gaps stretch toward the slower effective speed you set — the Farnsworth
method. Volume and tone pitch are independent controls, and the WAV download renders
the same schedule you hear — same speed, spacing, pitch and volume — as a 16-bit mono
sound file generated in the browser, capped at ten minutes so a pasted book cannot
produce an enormous file.</p>
<h2>Tap input and audio analysis</h2>
<p>The tap key treats a press under about a fifth of a second as a dot and a longer
press as a dash; a pause adds a letter space and a longer pause a word divider, so the
decoded text appears as you key. The audio decoder builds a loudness envelope from the
recording, thresholds it against the loudest beep, measures tone and silence runs,
estimates the dot length from the shortest tones, and classifies dashes and gaps by
ratio. Silence or unclear audio returns nothing rather than a guess. Flash playback
reuses the same schedule at a fixed slow speed for light safety, and vibration maps the
schedule to buzz lengths on phones that support it.</p>
""",
   faqs=[("Which Morse standard does the site follow?",
          "ITU-R Recommendation M.1677-1 for letters, digits, É and punctuation. Exclamation mark, ampersand and dollar sign are supported as labelled extensions."),
         ("How is playback speed calculated?",
          "By the PARIS reference word: one unit lasts 1200 divided by the WPM setting, in milliseconds. Dashes are three units; letter gaps three; word gaps seven."),
         ("What does the Farnsworth control change?",
          "Only the gaps. Characters keep the chosen speed while letter and word spacing stretches to a slower effective speed, the standard way to learn by ear."),
         ("How does the audio decoder decide dots and dashes?",
          "It measures tone and silence runs against an adaptive threshold, estimates the dot length from the shortest tones, and classifies by ratio. Unclear audio returns nothing instead of a guess.")]),
 "sources": dict(schema_type="WebPage",
   title="Sources — Morse Code Translator",
   desc="Sources for Morse Code Translator: ITU-R M.1677-1, documented SOS adoption history, timing rules and photograph credits, so claims can be checked.",
   related=[("contact", "Contact", "WhatsApp and phone details."),
            ("sos-in-morse-code", "SOS in Morse Code", "The documented history."),
            ("", "Morse Code Translator", "Back to the translator.")],
   body="""
<h2>What rests on which source</h2>
<p>Every code on the <a href="../morse-code-chart/">chart</a>, every conversion and every
timing ratio rests on the ITU recommendation above — not on other translator websites,
which is why extended signs are labelled. The <a href="../sos-in-morse-code/">SOS
page</a> dates rest on the documented regulatory history. The PARIS speed convention
and Farnsworth spacing are long-established operating practice, described on the
<a href="../methodology/">methodology page</a> with the exact formulas the code uses, so
they can be checked arithmetically rather than trusted. Where a claim is folklore —
“save our souls” above all — the page says so in those words.</p>
<h2>Corrections</h2>
<p>A source that contradicts a page is the most useful message this site can receive.
Send it through the <a href="../contact/">contact page</a> with the sentence it
contradicts; if the source is stronger, the page changes and its last-updated date
moves with it.</p>
""",
   faqs=[("Where do the character codes come from?",
          "ITU-R Recommendation M.1677-1, the international definition of Morse code. Three widely used signs outside it are labelled extended on the chart."),
         ("Are the SOS dates documented or folklore?",
          "Documented: German regulations in 1905, the Berlin Radiotelegraph Convention signed in 1906 and effective in 1908, and GMDSS replacing maritime Morse watchkeeping in 1999."),
         ("Why are photograph credits listed here?",
          "The card photographs are freely licensed Wikimedia Commons images; their creators and licences are credited on this page as those licences require."),
         ("What if a source contradicts this site?",
          "Send it via the contact page. If it is the stronger source, the page is corrected and its last-updated date is moved.")]),
}
for _page in PAGES:
    _seo = _COMPANY_SEO.get(_page["slug"])
    if _seo:
        _page["title"] = _seo["title"]
        _page["desc"] = _seo["desc"]
        _page["schema_type"] = _seo["schema_type"]
        _page["faqs"] = _seo["faqs"]
        _page["related"] = _seo["related"]
        _page["body"] = _page["body"] + _seo["body"]

SEARCH_KEYWORDS = {
    "": ["translator", "convert", "both directions", "sound", "audio"],
    "morse-code-to-text": ["decode", "read", "dots dashes to words"],
    "text-to-morse-code": ["encode", "convert", "words to dots dashes"],
    "morse-code-chart": ["alphabet", "letters", "numbers", "reference", "a to z"],
    "morse-code-decoder": ["decoder", "messy", "clean", "normalise", "unknown"],
    "morse-code-encoder": ["encoder", "breakdown", "character by character"],
    "morse-code-practice": ["practice", "quiz", "listen", "learn", "drill", "score"],
    "your-name-in-morse-code": ["name", "bracelet", "tattoo", "letter cards"],
    "sos-in-morse-code": ["sos", "distress", "emergency", "signal", "lamp", "flash"],
}


def _plain(fragment):
    fragment = re.sub(r"<script.*?</script>|<style.*?</style>", " ",
                      fragment, flags=re.S | re.I)
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


def write_search_index():
    """Search backend: index generated at build time from the pages."""
    entries = []
    for page in PAGES:
        slug = page["slug"]
        path = os.path.join(ROOT, "index.html") if not slug else \
            os.path.join(ROOT, slug, "index.html")
        with open(path, encoding="utf-8") as fh:
            source = fh.read()
        m = re.search(r"<main.*?</main>", source, flags=re.S | re.I)
        main_html = m.group(0) if m else source
        headings = [_plain(h) for h in re.findall(
            r"<h[123][^>]*>(.*?)</h[123]>", main_html, flags=re.S | re.I)]
        is_tool = slug in SEARCH_KEYWORDS
        entries.append({
            "title": page["h1"],
            "url": (slug + "/") if slug else "",
            "category": "Tool" if is_tool else "Page",
            "description": page["desc"],
            "keywords": SEARCH_KEYWORDS.get(slug, [page["h1"]]) +
                        ["morse code", "free"],
            "headings": [h for h in headings if h],
            "body": _plain(main_html)[:16000],
        })
    out = os.path.join(ROOT, "assets", "search-index.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"version": DATE, "entries": entries},
                            ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    slugs = [p["slug"] for p in PAGES]
    assert len(slugs) == len(set(slugs)), "duplicate slug"
    for page in PAGES:
        out_dir = ROOT if page["slug"] == "" else os.path.join(ROOT, page["slug"])
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(render(page))

    # 404 page (no mode, not in sitemap)
    not_found = dict(slug="404", mode=None,
                     title="Page Not Found — Morse Code Translator",
                     desc="That page does not exist. Head back to the Morse code translator.",
                     h1="404 — Page not found",
                     lede="This frequency is silent. The page you asked for is not here, but the translator is one click away.",
                     body="""<p class="big-morse">- .... .. ... / .--. .- --. . / .. ... / --. --- -. .</p>
<p style="text-align:center">THIS PAGE IS GONE — decoded for you, free of charge.</p>
<p style="text-align:center"><a class="btn brass" href="./">Open the translator</a></p>""",
                     faqs=[], related=[])
    # 404 is served from arbitrary depths on some hosts; keep links root-relative-safe
    # by rendering with slug "" prefix behaviour via a small patch:
    html404 = render(not_found).replace('href="../', 'href="./').replace('src="../', 'src="./')
    html404 = html404.replace('<link rel="canonical" href="./404/">',
                              '<link rel="canonical" href="./">')
    html404 = html404.replace(f'<link rel="canonical" href="{BASE}/404/">\n', '')
    html404 = html404.replace('<meta name="robots" content="index, follow, max-image-preview:large">',
                              '<meta name="robots" content="noindex, follow">')
    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(html404)

    urls = "\n".join(
        f'  <url><loc>{BASE}/{(s + "/") if s else ""}</loc><lastmod>{DATE}</lastmod></url>'
        for s in slugs)
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'

                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f"{urls}\n</urlset>\n")
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\n"

                f"Sitemap: {BASE}/sitemap.xml\n\n# LLM-friendly summaries\n# {BASE}/llms.txt\n# {BASE}/llms-full.txt\n")
    manifest = {
        "name": "Morse Code Translator", "short_name": "Morse Translator",
        "description": "Text to Morse and Morse to text, with sound, in your browser.",
        "start_url": ".", "display": "standalone",
        "background_color": "#eef2fb", "theme_color": "#171e3d",
        "icons": [{"src": "icon-192.png", "sizes": "192x192",
                   "type": "image/png", "purpose": "any"},
                  {"src": "icon-512.png", "sizes": "512x512",
                   "type": "image/png", "purpose": "any"},
                  {"src": "assets/favicon.svg", "sizes": "any",
                   "type": "image/svg+xml", "purpose": "any"}],
    }
    with open(os.path.join(ROOT, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    write_search_index()
    print(f"Built {len(PAGES)} pages + 404. Placeholder domain: {PLACEHOLDER}")


if __name__ == "__main__":
    main()
