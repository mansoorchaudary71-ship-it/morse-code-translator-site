/* Tool UI wiring. All conversion lives in morse.js; this file only reads
   inputs, renders outputs and plays tones with the Web Audio API.
   Nothing typed here is sent anywhere. */
(function () {
  "use strict";
  var M = window.Morse;
  if (!M) return;
  var $ = function (id) { return document.getElementById(id); };

  /* ---------- audio player ---------- */
  var audioCtx = null, current = null;
  function ctx() {
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume();
    return audioCtx;
  }
  var flashOverlay = null;
  function stopPlayback() {
    if (navigator.vibrate) navigator.vibrate(0);
    if (flashOverlay) { flashOverlay.remove(); flashOverlay = null; }
    if (!current) return;
    current.timers.forEach(clearTimeout);
    try { current.osc.stop(); } catch (e) { /* already stopped */ }
    if (current.onDone) current.onDone(false);
    current = null;
  }
  /* Play a Morse string. opts: wpm, pitch, prosign, onSignal(on, charIndex), onDone(finished) */
  function playMorse(morse, opts) {
    opts = opts || {};
    stopPlayback();
    var events = M.schedule(morse, { prosign: !!opts.prosign, wpm: opts.wpm || 15, farnsworthWpm: opts.farnsworthWpm });
    if (!events.length) { if (opts.onDone) opts.onDone(false); return; }
    var ac = ctx(), unit = M.unitMs(opts.wpm || 15) / 1000;
    var osc = ac.createOscillator(), gain = ac.createGain();
    osc.type = "sine";
    osc.frequency.value = opts.pitch || 600;
    gain.gain.value = 0;
    osc.connect(gain); gain.connect(ac.destination);
    var t = ac.currentTime + 0.06, timers = [], elapsed = 60;
    events.forEach(function (ev) {
      var dur = ev.units * unit;
      if (ev.on) {
        gain.gain.setValueAtTime(0, t);
        gain.gain.linearRampToValueAtTime(opts.volume != null ? opts.volume : 0.22, t + 0.005);
        gain.gain.setValueAtTime(opts.volume != null ? opts.volume : 0.22, t + Math.max(0.006, dur - 0.005));
        gain.gain.linearRampToValueAtTime(0, t + dur);
      }
      if (opts.onSignal) {
        (function (on, idx, at) {
          timers.push(setTimeout(function () { opts.onSignal(on, idx); }, at));
        })(ev.on, ev.charIndex, elapsed);
      }
      t += dur; elapsed += dur * 1000;
    });
    osc.start(ac.currentTime + 0.06);
    osc.stop(t + 0.05);
    current = { osc: osc, timers: timers, onDone: opts.onDone };
    timers.push(setTimeout(function () {
      if (opts.onSignal) opts.onSignal(false, null);
      var done = current && current.onDone; current = null;
      if (done) done(true);
    }, elapsed + 60));
  }

  /* ---------- small helpers ---------- */
  function setStatus(el, msg, kind) {
    if (!el) return;
    el.textContent = msg || "";
    el.className = "status" + (kind ? " " + kind : "");
  }
  function copyText(text, statusEl, label) {
    if (!text) { setStatus(statusEl, "Nothing to copy yet — type something first.", "err"); return; }
    function ok() { setStatus(statusEl, (label || "Copied") + " to your clipboard.", "ok"); }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(ok, function () { fallback(); });
    } else fallback();
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); ok(); }
      catch (e) { setStatus(statusEl, "Copy failed — select the text and copy it manually.", "err"); }
      ta.remove();
    }
  }
  function downloadTxt(filename, text, statusEl) {
    if (!text) { setStatus(statusEl, "Nothing to download yet.", "err"); return; }
    var blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = filename;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    setStatus(statusEl, "Downloaded " + filename + ".", "ok");
  }
  function bindRange(id, outId, suffix) {
    var r = $(id), o = $(outId);
    if (!r) return function () { return null; };
    function show() { if (o) o.textContent = r.value + suffix; }
    r.addEventListener("input", show); show();
    return function () { return Number(r.value); };
  }
  function wirePlayStop(playId, stopId, getMorse, getOpts, statusEl) {
    var play = $(playId), stop = $(stopId);
    if (!play) return;
    play.addEventListener("click", function () {
      var morse = getMorse();
      if (!M.normalizeMorse(morse)) { setStatus(statusEl, "Nothing to play yet.", "err"); return; }
      play.disabled = true; if (stop) stop.disabled = false;
      setStatus(statusEl, "Playing…");
      (function run() {
        var opts = getOpts ? getOpts() : {};
        opts.onDone = function (finished) {
          if (finished && repeatOn) { setStatus(statusEl, "Repeating… press Stop to end."); run(); return; }
          play.disabled = false; if (stop) stop.disabled = true;
          setStatus(statusEl, finished ? "Finished playing." : "Stopped.", finished ? "ok" : "");
        };
        playMorse(morse, opts);
      })();
    });
    if (stop) stop.addEventListener("click", stopPlayback);
  }
  function renderStats(el, text, morse, wpm) {
    if (!el) return;
    var s = M.stats(text, morse, wpm);
    el.innerHTML =
      '<span class="stat"><b>' + s.characters + "</b> characters</span>" +
      '<span class="stat"><b>' + s.words + "</b> words</span>" +
      '<span class="stat"><b>' + s.dots + "</b> dots</span>" +
      '<span class="stat"><b>' + s.dashes + "</b> dashes</span>" +
      '<span class="stat">about <b>' + s.seconds.toFixed(1) + " s</b> to send</span>";
  }


  /* ---------- repeat / flash / vibrate / WAV / share ---------- */
  var repeatOn = false;
  function flashScreen(morse, statusEl) {
    stopPlayback();
    if (!M.normalizeMorse(morse)) { setStatus(statusEl, "Nothing to flash yet.", "err"); return; }
    var ov = document.createElement("div");
    ov.className = "flash-overlay"; ov.setAttribute("role", "button");
    ov.setAttribute("aria-label", "Flashing Morse light. Activate to stop.");
    ov.tabIndex = 0;
    ov.innerHTML = '<span class="flash-hint">Flashing slowly for safety — tap or press Esc to stop</span>';
    document.body.appendChild(ov); flashOverlay = ov;
    var events = M.schedule(morse, {});
    var unit = M.unitMs(6), at = 250, timers = []; /* 6 WPM safety cap */
    events.forEach(function (ev) {
      timers.push(setTimeout(function () { ov.classList.toggle("on", !!ev.on); }, at));
      at += ev.units * unit;
    });
    timers.push(setTimeout(function () {
      stopPlayback(); setStatus(statusEl, "Flash finished.", "ok");
    }, at + 100));
    current = { osc: { stop: function () {} }, timers: timers, onDone: function () {} };
    function end() { stopPlayback(); setStatus(statusEl, "Flash stopped."); }
    ov.addEventListener("click", end);
    ov.addEventListener("keydown", function (e) { if (e.key === "Escape" || e.key === "Enter") end(); });
    ov.focus();
    setStatus(statusEl, "Flashing at a safe slow speed. Tap the screen to stop.");
  }
  function vibrateMorse(morse, statusEl) {
    if (!navigator.vibrate) {
      setStatus(statusEl, "This browser/phone does not support vibration (iPhones block it for websites).", "err");
      return;
    }
    if (!M.normalizeMorse(morse)) { setStatus(statusEl, "Nothing to vibrate yet.", "err"); return; }
    var unit = M.unitMs(Math.min(getWpm() || 15, 20));
    var pattern = M.schedule(morse, {}).map(function (ev) { return Math.round(ev.units * unit); });
    navigator.vibrate(pattern);
    setStatus(statusEl, "Vibrating the message — short buzz = dot, long buzz = dash.", "ok");
  }
  function downloadWav(morse, statusEl) {
    if (!M.normalizeMorse(morse)) { setStatus(statusEl, "Nothing to download yet.", "err"); return; }
    var opts = audioOpts();
    var events = M.schedule(morse, { wpm: opts.wpm, farnsworthWpm: opts.farnsworthWpm });
    var unit = M.unitMs(opts.wpm) / 1000, rate = 22050;
    var total = events.reduce(function (a, e) { return a + e.units; }, 0) * unit + 0.2;
    if (total > 600) { setStatus(statusEl, "Message is over 10 minutes of audio — shorten it or raise the speed.", "err"); return; }
    var frames = Math.ceil(total * rate);
    var buf = new ArrayBuffer(44 + frames * 2), view = new DataView(buf);
    function wstr(off, str) { for (var i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i)); }
    wstr(0, "RIFF"); view.setUint32(4, 36 + frames * 2, true); wstr(8, "WAVEfmt ");
    view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
    view.setUint32(24, rate, true); view.setUint32(28, rate * 2, true);
    view.setUint16(32, 2, true); view.setUint16(34, 16, true);
    wstr(36, "data"); view.setUint32(40, frames * 2, true);
    var t = 0.1, amp = Math.min(0.9, (opts.volume || 0.22) * 3);
    events.forEach(function (ev) {
      var dur = ev.units * unit;
      if (ev.on) {
        var start = Math.floor(t * rate), end = Math.floor((t + dur) * rate);
        for (var i = start; i < end && i < frames; i++) {
          var fade = Math.min(1, (i - start) / (rate * 0.005), (end - i) / (rate * 0.005));
          var sample = Math.sin(2 * Math.PI * opts.pitch * (i / rate)) * amp * Math.max(0, fade);
          view.setInt16(44 + i * 2, Math.max(-32767, Math.min(32767, sample * 32767)), true);
        }
      }
      t += dur;
    });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([buf], { type: "audio/wav" }));
    a.download = "morse-code.wav";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
    setStatus(statusEl, "Downloaded morse-code.wav (" + total.toFixed(1) + " seconds).", "ok");
  }
  function shareLink(text, morse, statusEl) {
    var payload = text && text.trim() ? "t=" + encodeURIComponent(text.trim())
      : "m=" + encodeURIComponent(morse || "");
    if (payload.length < 3) { setStatus(statusEl, "Type a message first, then share it.", "err"); return; }
    var url = location.origin + location.pathname + "#" + payload;
    copyText(url, statusEl, "Share link copied");
  }
  function wireExtras(getMorse, getText, statusEl) {
    var rb = $("repeat-btn");
    if (rb) rb.addEventListener("click", function () {
      repeatOn = !repeatOn;
      rb.setAttribute("aria-pressed", String(repeatOn));
      rb.textContent = "Repeat: " + (repeatOn ? "on" : "off");
      setStatus(statusEl, repeatOn ? "Repeat on — playback will loop until you press Stop." : "Repeat off.");
    });
    if ($("flash-screen-btn")) $("flash-screen-btn").addEventListener("click", function () { flashScreen(getMorse(), statusEl); });
    if ($("vibrate-btn")) $("vibrate-btn").addEventListener("click", function () { vibrateMorse(getMorse(), statusEl); });
    if ($("wav-btn")) $("wav-btn").addEventListener("click", function () { downloadWav(getMorse(), statusEl); });
    if ($("share-btn")) $("share-btn").addEventListener("click", function () { shareLink(getText(), getMorse(), statusEl); });
  }
  function sharedPayload() {
    var h = location.hash.replace(/^#/, "");
    if (h.indexOf("t=") === 0) return { text: decodeURIComponent(h.slice(2)) };
    if (h.indexOf("m=") === 0) return { morse: decodeURIComponent(h.slice(2)) };
    return null;
  }

  var card = document.querySelector("[data-mode]");
  if (!card) return;
  var mode = card.getAttribute("data-mode");
  var status = $("tool-status");
  var getWpm = bindRange("wpm", "wpm-out", " WPM");
  var getPitch = bindRange("pitch", "pitch-out", " Hz");
  var getVolume = bindRange("volume", "volume-out", "%");
  var getFarnsworth = bindRange("farnsworth", "farnsworth-out", " WPM");
  function audioOpts(extra) {
    var o = { wpm: getWpm() || 15, pitch: getPitch() || 600,
      volume: ((getVolume() || 70) / 100) * 0.32,
      farnsworthWpm: getFarnsworth() || null };
    if (extra) for (var k in extra) o[k] = extra[k];
    return o;
  }

  /* ---------- two-way translator (home) ---------- */
  if (mode === "translator") {
    var inText = $("in-text"), outMorse = $("out-morse"), statsEl = $("stats");
    function fromText() {
      var r = M.encode(inText.value);
      outMorse.value = r.morse;
      renderStats(statsEl, inText.value, r.morse, getWpm() || 15);
      setStatus(status, r.unsupported.length
        ? "Skipped characters with no Morse code: " + r.unsupported.join(" ") : "", r.unsupported.length ? "err" : "");
    }
    function fromMorse() {
      var r = M.decode(outMorse.value);
      inText.value = r.text;
      renderStats(statsEl, r.text, outMorse.value, getWpm() || 15);
      setStatus(status, r.unknown.length
        ? "Unknown Morse groups shown as �: " + r.unknown.join("  ") : "", r.unknown.length ? "err" : "");
    }
    inText.addEventListener("input", fromText);
    outMorse.addEventListener("input", fromMorse);
    if ($("wpm")) $("wpm").addEventListener("input", function () {
      renderStats(statsEl, inText.value, outMorse.value, getWpm() || 15);
    });
    wirePlayStop("play-btn", "stop-btn", function () { return outMorse.value; },
      function () { return audioOpts(); }, status);
    $("copy-morse").addEventListener("click", function () { copyText(outMorse.value, status, "Morse code copied"); });
    $("copy-text").addEventListener("click", function () { copyText(inText.value, status, "Text copied"); });
    $("download-btn").addEventListener("click", function () {
      downloadTxt("morse-code.txt", inText.value + "\n\n" + outMorse.value + "\n", status);
    });
    $("clear-btn").addEventListener("click", function () {
      stopPlayback(); inText.value = ""; outMorse.value = "";
      renderStats(statsEl, "", "", 15); setStatus(status, "Cleared."); inText.focus();
    });
    $("sample-btn").addEventListener("click", function () {
      inText.value = "What hath God wrought"; fromText();
      setStatus(status, "Sample loaded — the first US telegraph message, 1844.", "ok");
    });
    wireExtras(function () { return outMorse.value; }, function () { return inText.value; }, status);
    var shared = sharedPayload();
    if (shared && shared.text) { inText.value = shared.text; fromText(); }
    else if (shared && shared.morse) { outMorse.value = shared.morse; fromMorse(); }
    else fromText();
  }

  /* ---------- one-direction pages ---------- */
  if (mode === "to-text" || mode === "decoder") {
    var inM = $("in-morse"), outT = $("out-text");
    function decodeNow() {
      var r = M.decode(inM.value);
      outT.value = r.text;
      if (!inM.value.trim()) setStatus(status, "");
      else if (r.unknown.length)
        setStatus(status, "Decoded, but these groups match no character (shown as �): " + r.unknown.join("  "), "err");
      else setStatus(status, "Decoded " + r.text.replace(/\s/g, "").length + " characters.", "ok");
      var norm = $("normalized");
      if (norm) norm.textContent = M.normalizeMorse(inM.value) || "—";
    }
    inM.addEventListener("input", decodeNow);
    if ($("normalize-btn")) $("normalize-btn").addEventListener("click", function () {
      inM.value = M.normalizeMorse(inM.value); decodeNow();
      setStatus(status, "Tidied into plain dots, dashes, spaces and slashes.", "ok");
    });
    wirePlayStop("play-btn", "stop-btn", function () { return inM.value; },
      function () { return audioOpts(); }, status);
    $("copy-btn").addEventListener("click", function () { copyText(outT.value, status, "Decoded text copied"); });
    $("clear-btn").addEventListener("click", function () {
      stopPlayback(); inM.value = ""; decodeNow(); inM.focus();
    });
    if ($("sample-btn")) $("sample-btn").addEventListener("click", function () {
      inM.value = ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."; decodeNow();
    });
    wireExtras(function () { return inM.value; }, function () { return outT.value; }, status);
    /* Tap key: short press = dot, long press = dash; pauses add spaces. */
    var tapBtn = $("tap-btn");
    if (tapBtn) {
      var pressAt = 0, letterTimer = null, wordTimer = null;
      function tapDown(e) {
        if (e.repeat) return;
        e.preventDefault(); pressAt = Date.now();
        clearTimeout(letterTimer); clearTimeout(wordTimer);
        tapBtn.classList.add("tapping");
      }
      function tapUp() {
        if (!pressAt) return;
        var held = Date.now() - pressAt; pressAt = 0;
        tapBtn.classList.remove("tapping");
        inM.value = inM.value + (held >= 220 ? "-" : ".");
        decodeNow();
        letterTimer = setTimeout(function () {
          if (!/\s$/.test(inM.value)) { inM.value += " "; decodeNow(); }
          wordTimer = setTimeout(function () {
            inM.value = inM.value.replace(/\s+$/, "") + " / "; decodeNow();
          }, 1100);
        }, 750);
      }
      tapBtn.addEventListener("pointerdown", tapDown);
      tapBtn.addEventListener("pointerup", tapUp);
      tapBtn.addEventListener("pointerleave", tapUp);
      tapBtn.addEventListener("keydown", function (e) { if (e.key === " " || e.key === "Enter") tapDown(e); });
      tapBtn.addEventListener("keyup", function (e) { if (e.key === " " || e.key === "Enter") tapUp(); });
    }
    /* Audio-file decoder: clean beeps -> Morse, entirely on-device. */
    var audioFile = $("audio-file");
    if (audioFile) audioFile.addEventListener("change", function () {
      var file = audioFile.files && audioFile.files[0];
      if (!file) return;
      setStatus(status, "Reading " + file.name + " on your device…");
      file.arrayBuffer().then(function (buf) {
        return ctx().decodeAudioData(buf);
      }).then(function (audio) {
        var ch = audio.getChannelData(0), mono = ch;
        if (audio.numberOfChannels > 1) {
          var ch2 = audio.getChannelData(1);
          mono = new Float32Array(ch.length);
          for (var i = 0; i < ch.length; i++) mono[i] = (ch[i] + ch2[i]) / 2;
        }
        var morse = M.analyzeSamples(mono, audio.sampleRate);
        if (!morse) {
          setStatus(status, "No clear Morse beeps found in that file. Try a clean recording with a steady tone and quiet background.", "err");
          return;
        }
        inM.value = morse; decodeNow();
        setStatus(status, "Decoded from audio: " + outT.value + "  (check the dots and dashes — noisy recordings can mislead).", "ok");
      }).catch(function () {
        setStatus(status, "That file could not be read as audio in this browser. Try WAV or MP3.", "err");
      });
    });
    var shared2 = sharedPayload();
    if (shared2 && shared2.morse) { inM.value = shared2.morse; }
    else if (shared2 && shared2.text) { inM.value = M.encode(shared2.text).morse; }
    decodeNow();
  }

  if (mode === "text-to-morse" || mode === "encoder") {
    var inT = $("in-text"), outM = $("out-morse"), sep = $("word-sep"), stats2 = $("stats");
    function encodeNow() {
      var r = M.encode(inT.value, { wordSeparator: sep ? sep.value : " / " });
      outM.value = r.morse;
      renderStats(stats2, inT.value, r.morse, getWpm() || 15);
      setStatus(status, r.unsupported.length
        ? "Skipped characters with no Morse code: " + r.unsupported.join(" ") : "", r.unsupported.length ? "err" : "");
      var body = $("breakdown-body");
      if (body) {
        body.innerHTML = "";
        Array.from(inT.value.toUpperCase()).forEach(function (ch) {
          if (ch === " ") return;
          var code = M.encodeChar(ch);
          var tr = document.createElement("tr");
          tr.innerHTML = "<td></td><td class=\"code\"></td><td></td>";
          tr.cells[0].textContent = ch;
          tr.cells[1].textContent = code || "no code";
          tr.cells[2].textContent = code
            ? code.split("").map(function (s) { return s === "." ? "dit" : "dah"; }).join(" ") : "skipped";
          body.appendChild(tr);
        });
        if (!body.children.length)
          body.innerHTML = '<tr><td colspan="3">Type above and each character appears here.</td></tr>';
      }
    }
    inT.addEventListener("input", encodeNow);
    if (sep) sep.addEventListener("change", encodeNow);
    if ($("wpm")) $("wpm").addEventListener("input", encodeNow);
    wirePlayStop("play-btn", "stop-btn", function () { return outM.value; },
      function () { return audioOpts(); }, status);
    $("copy-btn").addEventListener("click", function () { copyText(outM.value, status, "Morse code copied"); });
    $("download-btn").addEventListener("click", function () {
      downloadTxt("morse-code.txt", inT.value + "\n\n" + outM.value + "\n", status);
    });
    $("clear-btn").addEventListener("click", function () {
      stopPlayback(); inT.value = ""; encodeNow(); inT.focus();
    });
    wireExtras(function () { return outM.value; }, function () { return inT.value; }, status);
    var shared3 = sharedPayload();
    if (shared3 && shared3.text) inT.value = shared3.text;
    else if (shared3 && shared3.morse) inT.value = M.decode(shared3.morse).text;
    encodeNow();
  }

  /* ---------- chart ---------- */
  if (mode === "chart") {
    var search = $("chart-search");
    var cells = Array.prototype.slice.call(document.querySelectorAll(".chart-cell"));
    cells.forEach(function (cell) {
      cell.addEventListener("click", function (ev) {
        var code = cell.getAttribute("data-code"), ch = cell.getAttribute("data-char");
        if (ev.altKey) { copyText(code, status, "Code for " + ch + " copied"); return; }
        setStatus(status, ch + "  =  " + code + "   (Alt-click a card to copy its code)");
        playMorse(code, audioOpts());
      });
    });
    if ($("print-chart-btn")) $("print-chart-btn").addEventListener("click", function () { window.print(); });
    if (search) search.addEventListener("input", function () {
      var q = search.value.trim().toLowerCase(), shown = 0;
      cells.forEach(function (cell) {
        var hit = !q || cell.getAttribute("data-char").toLowerCase() === q ||
          cell.getAttribute("data-code").indexOf(q) !== -1 ||
          (cell.getAttribute("data-name") || "").toLowerCase().indexOf(q) !== -1;
        cell.style.display = hit ? "" : "none";
        if (hit) shown++;
      });
      setStatus(status, q ? shown + " matching card" + (shown === 1 ? "" : "s") + "." : "");
    });
  }

  /* ---------- practice quiz ---------- */
  if (mode === "practice") {
    var LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("");
    var DIGITS = "0123456789".split("");
    var WORDS = ["CQ", "SOS", "RST", "QTH", "NAME", "RADIO", "SIGNAL", "MORSE",
      "PARIS", "HELLO", "WORLD", "KEY", "WIRE", "DIT", "DAH", "CODE", "TONE", "COPY"];
    var level = $("quiz-level"), kind = $("quiz-kind"), prompt = $("quiz-prompt");
    var optionsEl = $("quiz-options"), scoreEl = $("quiz-score");
    var answer = "", answered = true, score = 0, total = 0, streak = 0;
    function pool() {
      return level.value === "digits" ? DIGITS : level.value === "words" ? WORDS : LETTERS;
    }
    function pick(arr) { return arr[Math.floor(Math.random() * arr.length)]; }
    function shuffle(a) {
      for (var i = a.length - 1; i > 0; i--) {
        var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t;
      }
      return a;
    }
    function showScore() {
      scoreEl.textContent = "Score " + score + " / " + total + " · streak " + streak;
    }
    function newQuestion() {
      stopPlayback();
      var p = pool();
      answer = pick(p); answered = false;
      var choices = [answer];
      while (choices.length < 4) { var c = pick(p); if (choices.indexOf(c) === -1) choices.push(c); }
      shuffle(choices);
      var morse = M.encode(answer).morse;
      if (kind.value === "listen") {
        prompt.textContent = "Listen, then choose what you heard.";
        playMorse(morse, audioOpts());
      } else {
        prompt.innerHTML = "Which one is this? &nbsp;<span class=\"mono\" style=\"font-size:1.4rem\">" +
          morse + "</span>";
      }
      optionsEl.innerHTML = "";
      choices.forEach(function (c) {
        var b = document.createElement("button");
        b.type = "button"; b.textContent = c;
        b.addEventListener("click", function () {
          if (answered) return;
          answered = true; total++;
          var right = c === answer;
          if (right) { score++; streak++; b.className = "right"; }
          else { streak = 0; b.className = "wrong"; }
          Array.prototype.forEach.call(optionsEl.children, function (x) {
            if (x.textContent === answer) x.className = "right";
            x.disabled = true;
          });
          setStatus(status, (right ? "Correct. " : "Not quite. ") + answer + " is " +
            M.encode(answer).morse + ". Press Next question.", right ? "ok" : "err");
          showScore();
        });
        optionsEl.appendChild(b);
      });
      setStatus(status, "");
      showScore();
    }
    $("quiz-play").addEventListener("click", function () {
      if (!answer) { newQuestion(); return; }
      playMorse(M.encode(answer).morse, audioOpts());
    });
    $("quiz-next").addEventListener("click", newQuestion);
    $("quiz-reveal").addEventListener("click", function () {
      if (!answer) return;
      setStatus(status, "Answer: " + answer + "  =  " + M.encode(answer).morse);
    });
    level.addEventListener("change", newQuestion);
    kind.addEventListener("change", newQuestion);
    newQuestion();
  }

  /* ---------- your name ---------- */
  if (mode === "name") {
    var nameIn = $("name-input"), big = $("name-morse"), cards = $("name-cards");
    var SAY = { ".": "dit", "-": "dah" };
    function renderName() {
      var name = nameIn.value.trim();
      var r = M.encode(name);
      big.textContent = r.morse || "· · ·";
      cards.innerHTML = "";
      Array.from(name.toUpperCase()).forEach(function (ch) {
        if (ch === " ") return;
        var code = M.encodeChar(ch);
        var d = document.createElement("div");
        d.className = "name-card";
        d.innerHTML = '<div class="ch"></div><div class="code"></div><div class="say"></div>';
        d.children[0].textContent = ch;
        d.children[1].textContent = code || "—";
        d.children[2].textContent = code
          ? code.split("").map(function (s) { return SAY[s]; }).join(" ") : "no code";
        cards.appendChild(d);
      });
      setStatus(status, r.unsupported.length
        ? "No Morse code for: " + r.unsupported.join(" ") + " — those letters were skipped."
        : name ? name.toUpperCase() + " in Morse is ready below." : "",
        r.unsupported.length ? "err" : "");
    }
    nameIn.addEventListener("input", renderName);
    wirePlayStop("play-btn", "stop-btn", function () { return M.encode(nameIn.value).morse; },
      function () { return audioOpts(); }, status);
    $("copy-btn").addEventListener("click", function () {
      copyText(M.encode(nameIn.value).morse, status, "Your name in Morse copied");
    });
    $("download-btn").addEventListener("click", function () {
      downloadTxt("my-name-in-morse.txt",
        nameIn.value.trim() + "\n" + M.encode(nameIn.value).morse + "\n", status);
    });
    wireExtras(function () { return M.encode(nameIn.value).morse; },
      function () { return nameIn.value; }, status);
    var shared4 = sharedPayload();
    if (shared4 && shared4.text) nameIn.value = shared4.text;
    renderName();
  }

  /* ---------- SOS ---------- */
  if (mode === "sos") {
    var lamp = $("sos-lamp");
    function lampSignal(on) { if (lamp) lamp.className = "signal-lamp" + (on ? " on" : ""); }
    wirePlayStop("play-btn", "stop-btn", function () { return M.SOS; },
      function () { return audioOpts({ prosign: true, onSignal: lampSignal }); }, status);
    var flashBtn = $("flash-btn");
    if (flashBtn) flashBtn.addEventListener("click", function () {
      /* Visual-only signalling: reuse the scheduler with a silent tone
         path by driving the lamp from the same event timings. */
      stopPlayback();
      var events = M.schedule(M.SOS, { prosign: true });
      var unit = M.unitMs(getWpm() || 12), at = 0, timers = [];
      events.forEach(function (ev) {
        timers.push(setTimeout(function () { lampSignal(ev.on); }, at));
        at += ev.units * unit;
      });
      timers.push(setTimeout(function () {
        lampSignal(false); setStatus(status, "SOS flash finished.", "ok");
      }, at + 50));
      current = { osc: { stop: function () {} }, timers: timers, onDone: function () { lampSignal(false); } };
      setStatus(status, "Flashing SOS: three short, three long, three short.");
    });
    $("copy-btn").addEventListener("click", function () {
      copyText("...---...", status, "SOS copied (written as one unbroken signal)");
    });
    wireExtras(function () { return M.SOS; }, function () { return "SOS"; }, status);
  }
})();
