import { loadCatalog, loadStory, tUI } from "./data.js";
import { StoryAudioPlayer } from "./player.js";

const PLAY_SVG = `<svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor"><path d="M8 5.14v13.72a1 1 0 0 0 1.53.85l11.02-6.86a1 1 0 0 0 0-1.7L9.53 4.29A1 1 0 0 0 8 5.14z"/></svg>`;
const PAUSE_SVG = `<svg viewBox="0 0 24 24" width="26" height="26" fill="currentColor"><rect x="6" y="5" width="4.5" height="14" rx="1.5"/><rect x="13.5" y="5" width="4.5" height="14" rx="1.5"/></svg>`;

const state = {
  catalog: null,
  lang: localStorage.getItem("storykids_lang") || "en",
  story: null,
  sceneIndex: 0,
  autoAdvance: true,
  slowMode: false,
  autoTimer: null,
};

const els = {
  libraryView: document.getElementById("libraryView"),
  readerView: document.getElementById("readerView"),
  finishView: document.getElementById("finishView"),
  brandTagline: document.getElementById("brandTagline"),
  libLangSwitcher: document.getElementById("libLangSwitcher"),
  shelfTitle: document.getElementById("shelfTitle"),
  shelfCount: document.getElementById("shelfCount"),
  storyGrid: document.getElementById("storyGrid"),
  backBtn: document.getElementById("backBtn"),
  readerTitle: document.getElementById("readerTitle"),
  sceneCounter: document.getElementById("sceneCounter"),
  readerLangSwitcher: document.getElementById("readerLangSwitcher"),
  progressDots: document.getElementById("progressDots"),
  artCard: document.getElementById("artCard"),
  sceneImage: document.getElementById("sceneImage"),
  scenePromptCard: document.getElementById("scenePromptCard"),
  promptMood: document.getElementById("promptMood"),
  promptSceneTitle: document.getElementById("promptSceneTitle"),
  promptSceneText: document.getElementById("promptSceneText"),
  playingIndicator: document.getElementById("playingIndicator"),
  edgePrev: document.getElementById("edgePrev"),
  edgeNext: document.getElementById("edgeNext"),
  captionHintText: document.getElementById("captionHintText"),
  captionWords: document.getElementById("captionWords"),
  prevBtn: document.getElementById("prevBtn"),
  nextBtn: document.getElementById("nextBtn"),
  replayBtn: document.getElementById("replayBtn"),
  playPauseBtn: document.getElementById("playPauseBtn"),
  playIcon: document.getElementById("playIcon"),
  speedBtn: document.getElementById("speedBtn"),
  autoBtn: document.getElementById("autoBtn"),
  finishHeading: document.getElementById("finishHeading"),
  finishTitle: document.getElementById("finishTitle"),
  moralLabel: document.getElementById("moralLabel"),
  moralText: document.getElementById("moralText"),
  wordExplorerTitle: document.getElementById("wordExplorerTitle"),
  wordExplorerGrid: document.getElementById("wordExplorerGrid"),
  tryAnotherLangLabel: document.getElementById("tryAnotherLangLabel"),
  finishLangSwitcher: document.getElementById("finishLangSwitcher"),
  readAgainBtn: document.getElementById("readAgainBtn"),
  moreStoriesBtn: document.getElementById("moreStoriesBtn"),
};

const player = new StoryAudioPlayer({
  onWordChange: (idx) => highlightActiveWord(idx),
  onStateChange: ({ playing }) => {
    els.playIcon.innerHTML = playing ? PAUSE_SVG : PLAY_SVG;
    els.playingIndicator.classList.toggle("visible", playing);
  },
  onEnded: () => {
    if (state.autoAdvance && state.story) {
      clearTimeout(state.autoTimer);
      state.autoTimer = setTimeout(() => {
        if (state.sceneIndex < state.story.scenes.length - 1) {
          goToScene(state.sceneIndex + 1, { autoPlay: true });
        } else {
          showFinishScreen();
        }
      }, 950);
    }
  },
});

function showView(name) {
  els.libraryView.classList.toggle("active", name === "library");
  els.readerView.classList.toggle("active", name === "reader");
  els.finishView.classList.toggle("active", name === "finish");
}

function getAvailableLanguages() {
  if (state.story) return state.story.languages;
  const map = new Map();
  for (const s of state.catalog?.stories || []) {
    for (const l of s.languages || []) {
      map.set(l.code, l);
    }
  }
  return Array.from(map.values());
}

function renderLangSwitcher(container, languages, onSelect) {
  container.innerHTML = "";
  for (const l of languages) {
    const btn = document.createElement("button");
    btn.className = `lang-pill${l.code === state.lang ? " active" : ""}`;
    btn.textContent = l.short === l.native ? l.short : l.native;
    btn.title = l.label;
    btn.addEventListener("click", () => onSelect(l.code));
    container.appendChild(btn);
  }
}

function setLanguage(langCode, { replayIfReading = false } = {}) {
  state.lang = langCode;
  localStorage.setItem("storykids_lang", langCode);
  document.documentElement.lang = langCode;

  if (els.libraryView.classList.contains("active")) {
    renderLibrary();
  } else if (els.readerView.classList.contains("active")) {
    renderReaderChrome();
    renderScene({ autoPlay: replayIfReading });
  } else if (els.finishView.classList.contains("active")) {
    showFinishScreen();
  }
}

/* ---------- Library ---------- */

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderLibrary() {
  const ui = tUI(state.lang);
  const stories = state.catalog?.stories || [];
  els.brandTagline.textContent = ui.tagline;
  els.shelfTitle.textContent = ui.shelfTitle;
  els.shelfCount.textContent = ui.storiesCount(stories.length);

  renderLangSwitcher(els.libLangSwitcher, getAvailableLanguages(), (code) => setLanguage(code));

  els.storyGrid.innerHTML = "";
  for (const st of stories) {
    const trans = st.translations[state.lang] || st.translations[st.default_lang] || Object.values(st.translations)[0];
    const title = trans?.title || st.slug;
    const coverHtml = st.cover_image
      ? `<img class="story-cover" src="${escapeHtml(st.cover_image)}" alt="${escapeHtml(title)}" loading="lazy" />`
      : `<div class="story-cover-prompt">
           <span class="story-cover-prompt-badge">🎨 Storyboard Prompts</span>
           <p class="story-cover-prompt-text">${escapeHtml(st.cover_prompt || trans?.summary || "")}</p>
         </div>`;
    const card = document.createElement("button");
    card.className = "story-card";
    card.innerHTML = `
      <div class="story-cover-wrap">
        ${coverHtml}
        <span class="story-age-pill">${escapeHtml(ui.ages(st.age_group))}</span>
      </div>
      <div class="story-card-body">
        <h3 class="story-card-title">${escapeHtml(title)}</h3>
        <p class="story-card-sub">${escapeHtml(trans?.summary || trans?.subtitle || "")}</p>
        <div class="story-card-footer">
          <div class="story-meta-chips">
            <span class="chip">${escapeHtml(ui.scenesCount(st.scene_count))}</span>
            ${(st.languages || []).map((l) => `<span class="chip">${escapeHtml(l.native)}</span>`).join("")}
          </div>
          <span class="read-cta">${escapeHtml(ui.readListen)} →</span>
        </div>
      </div>
    `;
    card.addEventListener("click", () => openStory(st.slug));
    els.storyGrid.appendChild(card);
  }
}

/* ---------- Reader ---------- */

async function openStory(slug, sceneIdx = 0) {
  clearTimeout(state.autoTimer);
  state.story = await loadStory(slug);
  // Ensure selected language exists in this story
  if (!state.story.translations[state.lang]) {
    state.lang = state.story.default_lang;
  }
  state.sceneIndex = sceneIdx;
  showView("reader");
  renderReaderChrome();
  renderScene({ autoPlay: true });
}

function renderReaderChrome() {
  const ui = tUI(state.lang);
  const trans = state.story.translations[state.lang] || state.story.translations[state.story.default_lang];
  els.readerTitle.textContent = trans?.title || state.story.slug;
  els.captionHintText.textContent = ui.tapHint;
  els.autoBtn.textContent = ui.autoLabel;
  renderLangSwitcher(els.readerLangSwitcher, state.story.languages, (code) =>
    setLanguage(code, { replayIfReading: true })
  );
}

function renderProgressDots() {
  els.progressDots.innerHTML = "";
  const total = state.story.scenes.length;
  for (let i = 0; i < total; i++) {
    const dot = document.createElement("button");
    dot.className = `progress-dot${i < state.sceneIndex ? " done" : ""}${i === state.sceneIndex ? " active" : ""}`;
    dot.setAttribute("aria-label", `Scene ${i + 1}`);
    dot.addEventListener("click", () => goToScene(i, { autoPlay: true }));
    els.progressDots.appendChild(dot);
  }
}

function renderScene({ autoPlay = false } = {}) {
  clearTimeout(state.autoTimer);
  const ui = tUI(state.lang);
  const scenes = state.story.scenes;
  const sc = scenes[state.sceneIndex];
  const content = sc.content[state.lang] || sc.content[state.story.default_lang] || Object.values(sc.content)[0];

  els.sceneCounter.textContent = ui.sceneOf(state.sceneIndex + 1, scenes.length);
  renderProgressDots();

  // Artwork or illustration prompt storyboard card
  if (sc.image?.url) {
    els.scenePromptCard.hidden = true;
    els.sceneImage.hidden = false;
    els.sceneImage.classList.add("entering");
    els.sceneImage.src = sc.image.url;
    els.sceneImage.alt = sc.title;
    requestAnimationFrame(() => {
      setTimeout(() => els.sceneImage.classList.remove("entering"), 35);
    });
  } else {
    els.sceneImage.hidden = true;
    els.sceneImage.removeAttribute("src");
    els.scenePromptCard.hidden = false;
    els.scenePromptCard.scrollTop = 0;
    els.promptSceneTitle.textContent = sc.title || `Scene ${state.sceneIndex + 1}`;
    els.promptMood.textContent = sc.mood ? sc.mood.charAt(0).toUpperCase() + sc.mood.slice(1) : "";
    els.promptMood.hidden = !sc.mood;
    els.promptSceneText.textContent = sc.image_prompt?.prompt_text || sc.setting || "";
  }

  // Preload next scene's image for instant page turns
  const nextSc = scenes[state.sceneIndex + 1];
  if (nextSc?.image?.url) {
    const pre = new Image();
    pre.src = nextSc.image.url;
  }

  // Render interactive tappable word tokens
  els.captionWords.innerHTML = "";
  const words = content?.words || [];
  words.forEach((w, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "word-token";
    btn.dataset.index = String(idx);
    btn.textContent = w.display;
    btn.addEventListener("click", async () => {
      clearTimeout(state.autoTimer);
      clearWordHighlights();
      btn.classList.add("tapped-word");
      await player.playWordSegment({
        audioUrl: content.audio_url,
        startMs: w.start_ms,
        endMs: w.end_ms,
        spokenText: w.spoken || w.display,
        lang: state.lang,
      });
      setTimeout(() => btn.classList.remove("tapped-word"), 160);
    });
    els.captionWords.appendChild(btn);
  });

  // Update navigation buttons
  const isFirst = state.sceneIndex === 0;
  els.prevBtn.disabled = isFirst;
  els.edgePrev.disabled = isFirst;

  // Load audio into player
  player.loadSceneAudio(content?.audio_url, words, state.lang);
  if (autoPlay) {
    player.play();
  }
}

function clearWordHighlights() {
  els.captionWords.querySelectorAll(".word-token").forEach((el) => {
    el.classList.remove("active-word", "tapped-word");
  });
}

function highlightActiveWord(activeIdx) {
  const tokens = els.captionWords.querySelectorAll(".word-token");
  tokens.forEach((el, idx) => {
    el.classList.toggle("active-word", idx === activeIdx);
    el.classList.toggle("spoken", activeIdx >= 0 && idx < activeIdx);
  });
}

function goToScene(idx, { autoPlay = true } = {}) {
  clearTimeout(state.autoTimer);
  if (!state.story) return;
  if (idx < 0) return;
  if (idx >= state.story.scenes.length) {
    showFinishScreen();
    return;
  }
  state.sceneIndex = idx;
  renderScene({ autoPlay });
}

/* ---------- End-of-Story Celebration ---------- */

function showFinishScreen() {
  clearTimeout(state.autoTimer);
  player.stop();
  showView("finish");

  const ui = tUI(state.lang);
  const trans = state.story.translations[state.lang] || state.story.translations[state.story.default_lang];
  els.finishHeading.textContent = ui.greatJob;
  els.finishTitle.textContent = trans?.title || "";
  els.moralLabel.textContent = ui.storyMoral;
  els.moralText.textContent = trans?.moral || "";
  els.wordExplorerTitle.textContent = ui.wordExplorer;
  els.tryAnotherLangLabel.textContent = ui.tryAnotherLang;
  els.readAgainBtn.textContent = ui.readAgain;
  els.moreStoriesBtn.textContent = ui.moreStories;

  // Render Word Explorer chips
  const words = (state.story.featured_words || {})[state.lang] || [];
  els.wordExplorerGrid.innerHTML = "";
  for (const item of words) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "explorer-chip";
    chip.textContent = `🔊 ${item.word}`;
    chip.addEventListener("click", async () => {
      chip.classList.add("playing");
      await player.playWordSegment({
        audioUrl: item.audio_url,
        startMs: item.start_ms,
        endMs: item.end_ms,
        spokenText: item.word,
        lang: state.lang,
      });
      chip.classList.remove("playing");
    });
    els.wordExplorerGrid.appendChild(chip);
  }

  renderLangSwitcher(els.finishLangSwitcher, state.story.languages, (code) => {
    state.lang = code;
    localStorage.setItem("storykids_lang", code);
    openStory(state.story.slug, 0);
  });
}

/* ---------- Controls & Gestures ---------- */

els.backBtn.addEventListener("click", () => {
  clearTimeout(state.autoTimer);
  player.stop();
  state.story = null;
  showView("library");
  renderLibrary();
});

els.playPauseBtn.addEventListener("click", () => {
  clearTimeout(state.autoTimer);
  player.togglePlay();
});

els.replayBtn.addEventListener("click", () => {
  clearTimeout(state.autoTimer);
  player.replay();
});

els.prevBtn.addEventListener("click", () => goToScene(state.sceneIndex - 1, { autoPlay: true }));
els.edgePrev.addEventListener("click", () => goToScene(state.sceneIndex - 1, { autoPlay: true }));
els.nextBtn.addEventListener("click", () => goToScene(state.sceneIndex + 1, { autoPlay: true }));
els.edgeNext.addEventListener("click", () => goToScene(state.sceneIndex + 1, { autoPlay: true }));

els.speedBtn.addEventListener("click", () => {
  state.slowMode = !state.slowMode;
  const rate = state.slowMode ? 0.8 : 1.0;
  player.setRate(rate);
  els.speedBtn.textContent = state.slowMode ? "0.8x" : "1.0x";
  els.speedBtn.classList.toggle("active", state.slowMode);
});

els.autoBtn.addEventListener("click", () => {
  state.autoAdvance = !state.autoAdvance;
  els.autoBtn.classList.toggle("active", state.autoAdvance);
});

els.readAgainBtn.addEventListener("click", () => openStory(state.story.slug, 0));
els.moreStoriesBtn.addEventListener("click", () => {
  state.story = null;
  showView("library");
  renderLibrary();
});

// Touch swipe navigation on artwork card
let touchStartX = 0;
let touchStartY = 0;
els.artCard.addEventListener("touchstart", (e) => {
  touchStartX = e.changedTouches[0].clientX;
  touchStartY = e.changedTouches[0].clientY;
}, { passive: true });

els.artCard.addEventListener("touchend", (e) => {
  const dx = e.changedTouches[0].clientX - touchStartX;
  const dy = e.changedTouches[0].clientY - touchStartY;
  if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.4) {
    if (dx < 0) goToScene(state.sceneIndex + 1, { autoPlay: true });
    else if (state.sceneIndex > 0) goToScene(state.sceneIndex - 1, { autoPlay: true });
  }
}, { passive: true });

// Keyboard navigation for desktop testing
window.addEventListener("keydown", (e) => {
  if (!els.readerView.classList.contains("active")) return;
  if (e.key === "ArrowRight") goToScene(state.sceneIndex + 1, { autoPlay: true });
  else if (e.key === "ArrowLeft" && state.sceneIndex > 0) goToScene(state.sceneIndex - 1, { autoPlay: true });
  else if (e.key === " ") {
    e.preventDefault();
    player.togglePlay();
  }
});

/* ---------- Boot ---------- */

async function init() {
  state.catalog = await loadCatalog();
  const avail = getAvailableLanguages().map((l) => l.code);
  if (avail.length && !avail.includes(state.lang)) {
    state.lang = avail[0];
  }
  showView("library");
  renderLibrary();
}

init().catch((err) => {
  els.storyGrid.innerHTML = `<p style="padding:16px;color:#b91c1c">Could not load stories: ${err.message}</p>`;
});
