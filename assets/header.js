
// Header navigation and site search. The search index is generated at
// build time from every published page, then ranked here in the browser.
const SEARCH_SYNONYMS = {
  decode: ["decoder", "to", "text", "read"],
  encode: ["encoder", "convert"],
  convert: ["translator", "encoder", "decoder"],
  alphabet: ["chart", "letters"],
  letters: ["chart", "alphabet"],
  learn: ["practice", "quiz"],
  quiz: ["practice", "listen"],
  listen: ["practice", "sound", "audio"],
  sound: ["audio", "play", "listen"],
  audio: ["sound", "play"],
  emergency: ["sos", "distress"],
  distress: ["sos", "emergency"],
  flash: ["sos", "lamp", "light"],
  lamp: ["sos", "flash"],
  bracelet: ["name"],
  tattoo: ["name"],
  messy: ["decoder", "clean"]
};
const SEARCH_STOPWORDS = new Set([
  "a", "an", "and", "are", "can", "do", "for", "how", "i", "in", "is",
  "me", "my", "of", "on", "or", "the", "to", "what", "with"
]);

function normalizeSearchText(value) {
  return String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .replace(/\s+/g, " ");
}

function searchTokens(query) {
  return [...new Set(normalizeSearchText(query).split(" ")
    .filter(token => token && !SEARCH_STOPWORDS.has(token)))];
}

function editDistance(a, b) {
  if (Math.abs(a.length - b.length) > 2) return 99;
  const row = Array.from({length: b.length + 1}, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    let previous = row[0];
    row[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const old = row[j];
      row[j] = Math.min(
        row[j] + 1,
        row[j - 1] + 1,
        previous + (a[i - 1] === b[j - 1] ? 0 : 1)
      );
      previous = old;
    }
  }
  return row[b.length];
}

function wordList(value) {
  return normalizeSearchText(value).split(" ").filter(Boolean);
}

function tokenFieldScore(token, value, exactScore) {
  const words = wordList(value);
  if (words.includes(token)) return exactScore;
  if (words.some(word => word.startsWith(token))) return exactScore * 0.72;
  if (normalizeSearchText(value).includes(token)) return exactScore * 0.45;
  return 0;
}

function scoreSearchEntry(entry, query) {
  const phrase = normalizeSearchText(query);
  const tokens = searchTokens(query);
  if (!phrase || !tokens.length) return 0;
  const title = normalizeSearchText(entry.title);
  const keywords = normalizeSearchText((entry.keywords || []).join(" "));
  const category = normalizeSearchText(entry.category);
  const description = normalizeSearchText(entry.description);
  const headings = normalizeSearchText((entry.headings || []).join(" "));
  const body = normalizeSearchText(entry.body);
  let score = 0;
  if (title === phrase) score += 140;
  else if (title.includes(phrase)) score += 90;
  if (keywords.includes(phrase)) score += 58;
  if (description.includes(phrase)) score += 36;
  if (headings.includes(phrase)) score += 32;
  if (body.includes(phrase)) score += 20;

  tokens.forEach(token => {
    score += tokenFieldScore(token, title, 34);
    score += tokenFieldScore(token, keywords, 20);
    score += tokenFieldScore(token, category, 12);
    score += tokenFieldScore(token, description, 11);
    score += tokenFieldScore(token, headings, 10);
    const occurrences = body.split(token).length - 1;
    score += Math.min(occurrences, 6) * 2;

    (SEARCH_SYNONYMS[token] || []).forEach(synonym => {
      score += tokenFieldScore(synonym, title, 15);
      score += tokenFieldScore(synonym, keywords, 9);
      score += tokenFieldScore(synonym, description, 5);
    });

    if (token.length >= 4) {
      const candidates = [...wordList(title), ...wordList(keywords)];
      const fuzzy = candidates.some(word =>
        editDistance(token, word) <= (token.length > 6 ? 2 : 1));
      if (fuzzy) score += 24;
    }
  });
  if (entry.category === "Tool") score += 4;
  return score;
}

function searchEntries(entries, query, limit = 8) {
  const clean = String(query || "").trim();
  if (!clean) {
    return entries.filter(entry => entry.category === "Tool").slice(0, 10)
      .map(entry => ({...entry, score: 0}));
  }
  const ranked = entries
    .map(entry => ({...entry, score: scoreSearchEntry(entry, clean)}))
    .filter(entry => entry.score > 0)
    .sort((a, b) => b.score - a.score ||
      String(a.title).localeCompare(String(b.title)));
  if (!ranked.length || ranked[0].score < 20) return [];
  const cutoff = Math.max(20, ranked[0].score * 0.2);
  return ranked.filter(entry => entry.score >= cutoff).slice(0, limit);
}

function makeSearchSnippet(entry, query) {
  const tokens = searchTokens(query);
  const description = String(entry.description || "");
  const body = String(entry.body || "");
  const normalizedDescription = normalizeSearchText(description);
  if (!tokens.length || tokens.some(token => normalizedDescription.includes(token))) {
    return description;
  }
  const normalizedBody = normalizeSearchText(body);
  let index = -1;
  tokens.forEach(token => {
    const found = normalizedBody.indexOf(token);
    if (found >= 0 && (index < 0 || found < index)) index = found;
  });
  if (index < 0) return description;
  const start = Math.max(0, index - 72);
  const end = Math.min(body.length, index + 150);
  return (start ? "…" : "") + body.slice(start, end).trim() +
    (end < body.length ? "…" : "");
}

if (typeof module !== "undefined") {
  module.exports = {
    normalizeSearchText, searchTokens, scoreSearchEntry,
    searchEntries, makeSearchSnippet
  };
}

if (typeof document !== "undefined") {
  const header = document.querySelector("[data-site-header]");
  const toolsMenu = document.querySelector("[data-tools-menu]");
  const toolsButton = document.querySelector("[data-tools-button]");
  const toolsDropdown = document.querySelector("[data-tools-dropdown]");
  const searchOpen = document.querySelector("[data-search-open]");
  const searchOverlay = document.querySelector("[data-search-overlay]");
  const searchPanel = document.querySelector("[data-search-panel]");
  const searchForm = document.querySelector("[data-search-form]");
  const searchInput = document.querySelector("[data-search-input]");
  const searchResults = document.querySelector("[data-search-results]");
  const searchStatus = document.querySelector("[data-search-status]");
  const searchClose = document.querySelector("[data-search-close]");
  const root = header ? (header.getAttribute("data-root") || "./") : "./";
  const indexUrl = header ? header.getAttribute("data-search-index") : "";
  let indexPromise = null;
  let indexLoaded = false;
  let activeIndex = -1;
  let currentResults = [];
  let lastFocused = null;
  let searchTimer = null;

  function setToolsOpen(open) {
    if (!toolsMenu || !toolsButton || !toolsDropdown) return;
    toolsMenu.classList.toggle("open", open);
    toolsButton.setAttribute("aria-expanded", open ? "true" : "false");
    toolsDropdown.hidden = !open;
  }

  if (toolsButton && toolsDropdown) {
    // Hover opens the menu on fine pointers; the click that follows must
    // not toggle it straight back shut (that made the button look dead).
    let toolsHoverOpen = false;
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      toolsMenu.addEventListener("mouseenter", () => {
        toolsHoverOpen = true;
        setToolsOpen(true);
      });
      toolsMenu.addEventListener("mouseleave", () => {
        toolsHoverOpen = false;
        setToolsOpen(false);
      });
    }
    toolsButton.addEventListener("click", event => {
      event.stopPropagation();
      if (toolsHoverOpen) {
        toolsHoverOpen = false;
        setToolsOpen(true);
        return;
      }
      setToolsOpen(toolsDropdown.hidden);
    });
    toolsDropdown.addEventListener("click", event => {
      if (event.target.closest("a")) setToolsOpen(false);
    });
    document.addEventListener("click", event => {
      if (!toolsMenu.contains(event.target)) setToolsOpen(false);
    });
    toolsMenu.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        setToolsOpen(false);
        toolsButton.focus();
      }
      if (event.key === "ArrowDown" && event.target === toolsButton) {
        event.preventDefault();
        setToolsOpen(true);
        const first = toolsDropdown.querySelector("a");
        if (first) first.focus();
      }
    });
  }

  function fallbackEntries() {
    if (!toolsDropdown) return [];
    return [...toolsDropdown.querySelectorAll("a")].map(link => {
      const name = link.querySelector(".tool-name");
      const title = name ? name.textContent.trim() : link.textContent.trim();
      let url = link.getAttribute("href") || "";
      if (url.startsWith(root)) url = url.slice(root.length);
      return {
        title, url, category: "Tool",
        description: "Open this free Morse code tool.",
        keywords: [title], headings: [], body: title
      };
    });
  }

  function loadSearchIndex() {
    if (indexPromise) return indexPromise;
    if (!indexUrl || typeof fetch !== "function") {
      indexLoaded = true;
      indexPromise = Promise.resolve(fallbackEntries());
      return indexPromise;
    }
    indexPromise = fetch(indexUrl, {credentials: "same-origin"})
      .then(response => {
        if (!response.ok) throw new Error("Search index unavailable");
        return response.json();
      })
      .then(data => Array.isArray(data.entries) ? data.entries : fallbackEntries())
      .catch(() => fallbackEntries())
      .then(entries => { indexLoaded = true; return entries; });
    return indexPromise;
  }

  function appendHighlighted(parent, text, query) {
    const tokens = searchTokens(query).filter(token => token.length >= 2)
      .sort((a, b) => b.length - a.length);
    if (!tokens.length) {
      parent.textContent = text;
      return;
    }
    const pattern = new RegExp("(" + tokens.map(token =>
      token.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")", "ig");
    let last = 0;
    String(text).replace(pattern, (match, _group, offset) => {
      if (offset > last) parent.append(document.createTextNode(text.slice(last, offset)));
      const mark = document.createElement("mark");
      mark.textContent = match;
      parent.append(mark);
      last = offset + match.length;
      return match;
    });
    if (last < text.length) parent.append(document.createTextNode(text.slice(last)));
  }

  function setActive(index) {
    const links = [...searchResults.querySelectorAll(".search-result")];
    if (!links.length) {
      activeIndex = -1;
      searchInput.removeAttribute("aria-activedescendant");
      return;
    }
    activeIndex = (index + links.length) % links.length;
    links.forEach((link, i) => {
      link.classList.toggle("active", i === activeIndex);
      link.setAttribute("aria-selected", i === activeIndex ? "true" : "false");
    });
    searchInput.setAttribute("aria-activedescendant", links[activeIndex].id);
    links[activeIndex].scrollIntoView({block: "nearest"});
  }

  function renderSearch(entries, query) {
    currentResults = searchEntries(entries, query, query.trim() ? 8 : 10);
    searchResults.innerHTML = "";
    activeIndex = -1;
    if (!query.trim()) {
      searchStatus.textContent = "Browse all 9 tools, or type to search every page.";
    } else if (currentResults.length) {
      searchStatus.textContent = currentResults.length +
        (currentResults.length === 1 ? " result" : " results") +
        " for “" + query.trim() + "”";
    } else {
      searchStatus.textContent = "No results for “" + query.trim() + "”.";
    }
    if (!currentResults.length) {
      const empty = document.createElement("div");
      empty.className = "search-empty";
      empty.textContent = "Try “sos”, “chart”, “name”, “decoder” or “practice”.";
      searchResults.append(empty);
      return;
    }
    currentResults.forEach((entry, i) => {
      const link = document.createElement("a");
      link.className = "search-result";
      link.id = "site-search-result-" + i;
      link.href = root + (entry.url || "");
      link.setAttribute("role", "option");
      link.setAttribute("aria-selected", "false");
      const top = document.createElement("span");
      top.className = "search-result-top";
      const title = document.createElement("span");
      title.className = "search-result-title";
      appendHighlighted(title, entry.title, query);
      const category = document.createElement("span");
      category.className = "search-result-category";
      category.textContent = entry.category || "Page";
      top.append(title, category);
      const snippet = document.createElement("span");
      snippet.className = "search-result-snippet";
      appendHighlighted(snippet, makeSearchSnippet(entry, query), query);
      link.append(top, snippet);
      link.addEventListener("mouseenter", () => setActive(i));
      searchResults.append(link);
    });
    if (query.trim()) setActive(0);
  }

  function runSearch() {
    const query = searchInput.value;
    searchStatus.textContent = "Searching…";
    // Skeleton rows reserve the results space only while the search
    // index is still loading; later searches render instantly.
    if (!indexLoaded && !searchResults.querySelector(".search-skeleton")) {
      searchResults.innerHTML = "";
      for (let i = 0; i < 3; i++) {
        const row = document.createElement("div");
        row.className = "search-skeleton";
        row.setAttribute("aria-hidden", "true");
        searchResults.append(row);
      }
    }
    loadSearchIndex().then(entries => {
      if (searchOverlay.hidden) return;
      renderSearch(entries, query);
    });
  }

  function openSearch(initialQuery) {
    if (!searchOverlay || !searchInput) return;
    setToolsOpen(false);
    lastFocused = document.activeElement;
    searchOverlay.hidden = false;
    document.body.classList.add("search-open");
    if (searchOpen) searchOpen.setAttribute("aria-expanded", "true");
    if (typeof initialQuery === "string") searchInput.value = initialQuery;
    runSearch();
    window.setTimeout(() => {
      searchInput.focus();
      searchInput.select();
    }, 30);
  }

  function closeSearch() {
    if (!searchOverlay || searchOverlay.hidden) return;
    searchOverlay.hidden = true;
    document.body.classList.remove("search-open");
    if (searchOpen) searchOpen.setAttribute("aria-expanded", "false");
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
  }

  if (searchOpen) searchOpen.addEventListener("click", () => openSearch());
  if (searchClose) searchClose.addEventListener("click", closeSearch);
  if (searchOverlay) {
    searchOverlay.addEventListener("click", event => {
      if (event.target === searchOverlay) closeSearch();
    });
  }
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(runSearch, 70);
    });
    searchInput.addEventListener("keydown", event => {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setActive(activeIndex + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        setActive(activeIndex - 1);
      }
    });
  }
  if (searchForm) {
    searchForm.addEventListener("submit", event => {
      event.preventDefault();
      const links = searchResults.querySelectorAll(".search-result");
      const target = links[activeIndex >= 0 ? activeIndex : 0];
      if (target) window.location.href = target.href;
      else runSearch();
    });
  }
  document.addEventListener("keydown", event => {
    const target = event.target;
    const typing = target && (target.matches("input, textarea, select") ||
      target.isContentEditable);
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      openSearch();
    } else if (event.key === "/" && !typing) {
      event.preventDefault();
      openSearch();
    } else if (event.key === "Escape" && searchOverlay && !searchOverlay.hidden) {
      closeSearch();
    } else if (event.key === "Tab" && searchOverlay && !searchOverlay.hidden &&
               searchPanel) {
      const focusable = [...searchPanel.querySelectorAll(
        "button, input, a[href]")].filter(el => !el.disabled && el.offsetParent);
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  });

  const initialQuery = new URLSearchParams(window.location.search).get("q");
  if (initialQuery) openSearch(initialQuery);
}

// ===== Motion (Small Text design): scroll reveal, count-up, header shadow.
// Hidden states are gated behind the .js class so no-JS still reads fully.
if (typeof document !== "undefined") {
  document.documentElement.classList.add("js");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const headerEl = document.querySelector("[data-site-header]");
  if (headerEl) {
    const onScroll = () => headerEl.classList.toggle("scrolled", window.scrollY > 8);
    window.addEventListener("scroll", onScroll, {passive: true});
    onScroll();
  }
  // Auto-reveal: headings, steps, FAQ items, stats, keep-going cards.
  const auto = document.querySelectorAll(
    "main h2, main ol li, .faq details, .hero-stats > div, .keep-card, .callout");
  auto.forEach((el, i) => {
    if (!el.classList.contains("reveal")) {
      el.classList.add("reveal");
      el.style.setProperty("--d", ((i % 4) * 0.08) + "s");
    }
  });
  const revealEls = document.querySelectorAll(".reveal");
  if (reduced || !("IntersectionObserver" in window)) {
    revealEls.forEach(el => el.classList.add("in"));
  } else {
    const io = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          io.unobserve(entry.target);
        }
      });
    }, {threshold: 0.12, rootMargin: "0px 0px -6% 0px"});
    revealEls.forEach(el => io.observe(el));
  }
  // Count-up for purely numeric hero stats (honest values only).
  document.querySelectorAll(".hero-stats b").forEach(el => {
    const target = Number(el.textContent.trim());
    if (!Number.isFinite(target) || target <= 0 || reduced) return;
    const io2 = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        io2.disconnect();
        const t0 = performance.now();
        const tick = now => {
          const k = Math.min(1, (now - t0) / 900);
          el.textContent = String(Math.round(target * (1 - Math.pow(1 - k, 3))));
          if (k < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
    }, {threshold: 0.4});
    io2.observe(el);
  });
}
