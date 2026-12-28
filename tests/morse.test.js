"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const M = require("../assets/morse.js");

test("encodes letters, words and the classic sample", () => {
  assert.equal(M.encode("Hello world").morse,
    ".... . .-.. .-.. --- / .-- --- .-. .-.. -..");
  assert.equal(M.encode("SOS").morse, "... --- ...");
  assert.equal(M.encode("CQ").morse, "-.-. --.-");
  assert.equal(M.encode("").morse, "");
  assert.equal(M.encode("   ").morse, "");
});

test("case does not matter; extra whitespace collapses", () => {
  assert.equal(M.encode("  hello\t WORLD\n").morse, M.encode("Hello world").morse);
});

test("digits use five symbols in the standard sweep", () => {
  assert.equal(M.encode("1234567890").morse,
    ".---- ..--- ...-- ....- ..... -.... --... ---.. ----. -----");
});

test("punctuation follows the international set", () => {
  assert.equal(M.encode("Hi, there?").morse, ".... .. --..-- / - .... . .-. . ..--..");
  assert.equal(M.encode("a@b").morse, ".- .--.-. -...");
  assert.equal(M.encodeChar("É"), "..-..");
});

test("unsupported characters are skipped and reported, never guessed", () => {
  const r = M.encode("Hi #there%");
  assert.deepEqual(r.unsupported, ["#", "%"]);
  assert.equal(r.morse, ".... .. / - .... . .-. .");
});

test("accented letters fold to their base letter", () => {
  assert.equal(M.encode("À").morse, ".-");
  assert.equal(M.encode("Ñ").morse, "-.");
});

test("word separator options", () => {
  assert.equal(M.encode("HI THERE", { wordSeparator: "   " }).morse,
    ".... ..   - .... . .-. .");
  assert.equal(M.encode("HI THERE", { wordSeparator: " | " }).morse,
    ".... .. | - .... . .-. .");
});

test("decodes slash, triple-space and newline word gaps", () => {
  assert.equal(M.decode(".... .. / - .... . .-. .").text, "HI THERE");
  assert.equal(M.decode(".... ..   - .... . .-. .").text, "HI THERE");
  assert.equal(M.decode(".... ..\n- .... . .-. .").text, "HI THERE");
  assert.equal(M.decode("").text, "");
});

test("decodes messy pasted variants", () => {
  assert.equal(M.decode("•••• −−−").text, "HO");
  assert.equal(M.decode(".... .. | - .... . .-. .").text, "HI THERE");
  assert.equal(M.decode("...___...").unknown.length, 1); // fused SOS is one unknown group
  assert.equal(M.normalizeMorse("• – _"), ". - -");
});

test("unknown groups are flagged, surrounding letters still decode", () => {
  const r = M.decode(".... . .-..-- .-.. ---");
  assert.equal(r.text, "HE�LO");
  assert.deepEqual(r.unknown, [".-..--"]);
});

test("every character in the table round-trips", () => {
  for (const ch of Object.keys(M.TABLE)) {
    assert.equal(M.decode(M.encode(ch).morse).text, ch, `round-trip ${ch}`);
  }
  const msg = "WHAT HATH GOD WROUGHT 1844?";
  assert.equal(M.decode(M.encode(msg).morse).text, msg);
});

test("looksLikeMorse distinguishes code from prose", () => {
  assert.equal(M.looksLikeMorse("... --- ..."), true);
  assert.equal(M.looksLikeMorse("hello world"), false);
  assert.equal(M.looksLikeMorse(""), false);
});

test("timing schedule follows 1:3:7 ratios", () => {
  const ev = M.schedule(". / -"); // dot, word gap, dash
  assert.deepEqual(ev.map((e) => [e.on, e.units]),
    [[true, 1], [false, 7], [true, 3]]);
  const a = M.schedule(".-"); // dot, inner gap, dash
  assert.deepEqual(a.map((e) => [e.on, e.units]),
    [[true, 1], [false, 1], [true, 3]]);
  const ee = M.schedule(". ."); // letter gap 3
  assert.deepEqual(ee.map((e) => [e.on, e.units]),
    [[true, 1], [false, 3], [true, 1]]);
});

test("SOS prosign runs together with single-unit gaps", () => {
  const units = M.schedule(M.SOS, { prosign: true })
    .reduce((sum, e) => sum + e.units, 0);
  // 3 dots + 3 dashes + 3 dots = 3 + 9 + 3 = 15 on-units, 8 inner gaps
  assert.equal(units, 23);
  const letters = M.schedule(M.SOS).reduce((sum, e) => sum + e.units, 0);
  assert.equal(letters, 27); // letter gaps add 2+2 extra units
});

test("PARIS speed standard: unit = 1200/WPM ms", () => {
  assert.equal(M.unitMs(20), 60);
  assert.equal(M.unitMs(5), 240);
  assert.equal(M.durationMs(".", 20), 60);
  assert.equal(M.durationMs("-", 20), 180);
  assert.equal(M.unitMs(1000), 20); // clamped to 60 WPM
});

test("stats count characters, dots, dashes and seconds", () => {
  const s = M.stats("SOS", "... --- ...", 20);
  assert.equal(s.characters, 3);
  assert.equal(s.words, 1);
  assert.equal(s.dots, 6);
  assert.equal(s.dashes, 3);
  assert.ok(s.seconds > 1 && s.seconds < 2);
});

test("Farnsworth spacing stretches letter/word gaps, not characters", () => {
  const ev = M.schedule(". . / .", { wpm: 20, farnsworthWpm: 10 });
  assert.deepEqual(ev.map((e) => [e.on, e.units]),
    [[true, 1], [false, 6], [true, 1], [false, 14], [true, 1]]);
  const plain = M.schedule(". .", { wpm: 20, farnsworthWpm: 20 });
  assert.deepEqual(plain.map((e) => e.units), [1, 3, 1]); // no stretch when equal
});

test("analyzeSamples decodes clean beeps and rejects silence", () => {
  const rate = 8000, unit = 0.08; // 80 ms unit
  function synth(morse) {
    const out = [];
    const push = (on, units) => {
      const n = Math.round(rate * unit * units);
      for (let i = 0; i < n; i++) out.push(on ? Math.sin(2 * Math.PI * 600 * i / rate) * 0.8 : 0);
    };
    morse.split("").forEach((ch, i, arr) => {
      if (ch === ".") push(true, 1);
      else if (ch === "-") push(true, 3);
      else if (ch === " ") push(false, arr[i + 1] === "/" ? 7 : 3);
      else if (ch === "/") { /* gap already added */ }
      if ((ch === "." || ch === "-") && arr[i + 1] && arr[i + 1] !== " ") push(false, 1);
    });
    return new Float32Array(out);
  }
  assert.equal(M.analyzeSamples(synth("... --- ..."), rate), "... --- ...");
  assert.equal(M.decode(M.analyzeSamples(synth(".... .. / - .... . .-. ."), rate)).text, "HI THERE");
  assert.equal(M.analyzeSamples(new Float32Array(rate), rate), "");
  assert.equal(M.analyzeSamples(null, rate), "");
});
