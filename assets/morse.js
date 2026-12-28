/* International Morse code engine.
   Character set follows ITU-R Recommendation M.1677-1 for letters, figures
   and punctuation, plus a small set of widely used signs (! & $) that are
   flagged as extended in the chart. Pure functions: no DOM, no network.
   Works in the browser (window.Morse) and in Node (module.exports). */
(function (global) {
  "use strict";

  var TABLE = {
    A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.", G: "--.",
    H: "....", I: "..", J: ".---", K: "-.-", L: ".-..", M: "--", N: "-.",
    O: "---", P: ".--.", Q: "--.-", R: ".-.", S: "...", T: "-", U: "..-",
    V: "...-", W: ".--", X: "-..-", Y: "-.--", Z: "--..",
    "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....",
    "6": "-....", "7": "--...", "8": "---..", "9": "----.", "0": "-----",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.", "/": "-..-.",
    "(": "-.--.", ")": "-.--.-", ":": "---...", ";": "-.-.-.", "=": "-...-",
    "+": ".-.-.", "-": "-....-", "_": "..--.-", '"': ".-..-.", "@": ".--.-.",
    "!": "-.-.--", "&": ".-...", "$": "...-..-"
  };
  var EXTENDED = { "!": true, "&": true, "$": true };

  var REVERSE = {};
  Object.keys(TABLE).forEach(function (ch) { REVERSE[TABLE[ch]] = ch; });

  /* Accented letters fold to their base letter, except É which the ITU
     standard lists as ..-.. ; that sequence is not in REVERSE above, so
     decoding ..-.. yields É explicitly below. */
  var FOLD = {
    "À": "A", "Á": "A", "Â": "A", "Ä": "A", "Å": "A", "Æ": "A",
    "Ç": "C", "È": "E", "Ê": "E", "Ë": "E", "Ì": "I", "Í": "I", "Î": "I",
    "Ï": "I", "Ñ": "N", "Ò": "O", "Ó": "O", "Ô": "O", "Ö": "O", "Ø": "O",
    "Ù": "U", "Ú": "U", "Û": "U", "Ü": "U", "Ý": "Y", "Ÿ": "Y", "ß": "S"
  };
  REVERSE["..-.."] = "É";

  function encodeChar(ch) {
    var up = String(ch).toUpperCase();
    if (up === "É") return "..-..";
    if (TABLE[up]) return TABLE[up];
    if (FOLD[up]) return TABLE[FOLD[up]];
    return null;
  }

  /* encode(text, options)
     options.wordSeparator: " / " (default), "   " (three spaces) or " | "
     options.letterSeparator: " " (default)
     Returns { morse, unsupported: [chars...] } — unsupported characters are
     skipped and reported, never silently replaced with a guess. */
  function encode(text, options) {
    var opts = options || {};
    var wordSep = opts.wordSeparator != null ? opts.wordSeparator : " / ";
    var letterSep = opts.letterSeparator != null ? opts.letterSeparator : " ";
    var unsupported = [];
    var words = String(text == null ? "" : text).trim().split(/\s+/).filter(Boolean);
    var outWords = words.map(function (word) {
      var codes = [];
      Array.from(word).forEach(function (ch) {
        var code = encodeChar(ch);
        if (code) codes.push(code);
        else if (unsupported.indexOf(ch) === -1) unsupported.push(ch);
      });
      return codes.join(letterSep);
    }).filter(Boolean);
    return { morse: outWords.join(wordSep), unsupported: unsupported };
  }

  /* Normalise the many ways people paste Morse: bullet/middle dots,
     en/em dashes, underscores for dashes, vertical bars for word gaps,
     newlines. Returns a canonical string of . - space and / only. */
  function normalizeMorse(input) {
    return String(input == null ? "" : input)
      .replace(/[•·∙⋅]/g, ".")
      .replace(/[−–—_]/g, "-")
      .replace(/\|/g, " / ")
      .replace(/\r\n?/g, "\n")
      .replace(/[^\.\-\s\/]/g, " ")
      .replace(/[ \t]{3,}/g, " / ")
      .replace(/[ \t]+/g, " ")
      .trim();
  }

  /* decode(morse) -> { text, unknown: [tokens...] }
     Word gaps may be " / ", "|" (after normalising) or 3+ spaces/newlines.
     Unknown groups decode as � and are listed, so a typo is visible
     instead of turning into a wrong letter. */
  function decode(input) {
    var norm = normalizeMorse(input);
    if (!norm) return { text: "", unknown: [] };
    var unknown = [];
    var words = norm.split(/\s*\/\s*|\n+| {3,}/).filter(function (w) { return w.trim(); });
    var out = words.map(function (word) {
      return word.trim().split(/\s+/).filter(Boolean).map(function (token) {
        if (REVERSE[token]) return REVERSE[token];
        if (unknown.indexOf(token) === -1) unknown.push(token);
        return "�";
      }).join("");
    });
    return { text: out.join(" "), unknown: unknown };
  }

  function looksLikeMorse(input) {
    var s = normalizeMorse(input);
    if (!s) return false;
    var symbols = (s.match(/[\.\-]/g) || []).length;
    return symbols > 0 && symbols / s.replace(/\s/g, "").length > 0.7;
  }

  /* Timing schedule for playback. ITU ratios: dot 1, dash 3, gap inside a
     character 1, gap between characters 3, gap between words 7 units.
     Speed uses the PARIS standard: one unit = 1200 / WPM milliseconds.
     Returns [{ on: bool, units: n, charIndex: n|null }] with no trailing gap.
     charIndex counts characters of the decoded text (spaces included) so a
     UI can highlight what is sounding. SOS prosign mode: pass
     options.prosign = true to send a word's letters with 1-unit gaps. */
  function schedule(morse, options) {
    var opts = options || {};
    /* Farnsworth timing: characters keep the chosen speed while the gaps
       between letters/words stretch to a slower effective speed. */
    var gapScale = 1;
    if (opts.wpm && opts.farnsworthWpm && opts.farnsworthWpm < opts.wpm) {
      gapScale = opts.wpm / Math.max(3, opts.farnsworthWpm);
    }
    var norm = normalizeMorse(morse);
    var events = [];
    if (!norm) return events;
    var words = norm.split(/\s*\/\s*|\n+| {3,}/).filter(function (w) { return w.trim(); });
    var charIndex = 0;
    words.forEach(function (word, wi) {
      if (wi > 0) { events.push({ on: false, units: 7 * gapScale, charIndex: null }); charIndex += 1; }
      var letters = word.trim().split(/\s+/).filter(Boolean);
      letters.forEach(function (token, li) {
        if (li > 0) events.push({ on: false, units: opts.prosign ? 1 : 3 * gapScale, charIndex: null });
        Array.from(token).forEach(function (sym, si) {
          if (si > 0) events.push({ on: false, units: 1, charIndex: null });
          events.push({ on: true, units: sym === "-" ? 3 : 1, charIndex: charIndex });
        });
        charIndex += 1;
      });
    });
    return events;
  }

  function unitMs(wpm) {
    var w = Math.min(60, Math.max(3, Number(wpm) || 15));
    return 1200 / w;
  }

  function durationMs(morse, wpm, options) {
    var units = schedule(morse, options).reduce(function (a, e) { return a + e.units; }, 0);
    return units * unitMs(wpm);
  }

  /* Decode clean Morse beeps from raw audio samples (e.g. an uploaded
     WAV/MP3 decoded by Web Audio). Adaptive threshold, run-length timing:
     short tone = dot, long tone = dash, gaps split letters and words.
     Returns "" when no clear signal is present — never a guess. */
  function analyzeSamples(samples, sampleRate) {
    if (!samples || !samples.length || !sampleRate) return "";
    var win = Math.max(1, Math.round(sampleRate * 0.005)); // 5 ms envelope
    var env = [], peak = 0;
    for (var i = 0; i < samples.length; i += win) {
      var sum = 0, n = 0;
      for (var j = i; j < Math.min(samples.length, i + win); j++) { sum += Math.abs(samples[j]); n++; }
      var v = n ? sum / n : 0;
      env.push(v); if (v > peak) peak = v;
    }
    if (peak < 0.02) return "";
    var threshold = peak * 0.35;
    var runs = [];
    env.forEach(function (v) {
      var on = v > threshold;
      if (runs.length && runs[runs.length - 1].on === on) runs[runs.length - 1].ms += 5;
      else runs.push({ on: on, ms: 5 });
    });
    /* Drop clicks/dropouts shorter than 20 ms by merging neighbours. */
    var cleaned = [];
    runs.forEach(function (r) {
      if (r.ms < 20 && cleaned.length) cleaned[cleaned.length - 1].ms += r.ms;
      else if (cleaned.length && cleaned[cleaned.length - 1].on === r.on) cleaned[cleaned.length - 1].ms += r.ms;
      else cleaned.push({ on: r.on, ms: r.ms });
    });
    while (cleaned.length && !cleaned[0].on) cleaned.shift();
    while (cleaned.length && !cleaned[cleaned.length - 1].on) cleaned.pop();
    var tones = cleaned.filter(function (r) { return r.on; }).map(function (r) { return r.ms; })
      .sort(function (a, b) { return a - b; });
    if (!tones.length) return "";
    var unit = tones[Math.floor(tones.length * 0.25)] || tones[0];
    var out = "";
    cleaned.forEach(function (r) {
      if (r.on) out += r.ms < unit * 2 ? "." : "-";
      else if (r.ms < unit * 2) { /* inside a character */ }
      else if (r.ms < unit * 5) out += " ";
      else out += " / ";
    });
    return out.trim();
  }

  function stats(text, morse, wpm) {
    var clean = String(text || "").trim();
    return {
      characters: clean.replace(/\s/g, "").length,
      words: clean ? clean.split(/\s+/).length : 0,
      dots: (String(morse || "").match(/\./g) || []).length,
      dashes: (String(morse || "").match(/-/g) || []).length,
      seconds: durationMs(morse, wpm) / 1000
    };
  }

  var api = {
    TABLE: TABLE, EXTENDED: EXTENDED, REVERSE: REVERSE,
    encode: encode, encodeChar: encodeChar, decode: decode,
    normalizeMorse: normalizeMorse, looksLikeMorse: looksLikeMorse,
    schedule: schedule, unitMs: unitMs, durationMs: durationMs, stats: stats,
    analyzeSamples: analyzeSamples,
    SOS: "... --- ..."
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  global.Morse = api;
})(typeof window !== "undefined" ? window : globalThis);
