/**
 * Interactive Story Audio Engine:
 * - Full-scene narration playback with 60fps word-level karaoke sync
 * - Instant, pop-free single-word replay via Web Audio API sub-clipping
 * - Graceful Web Speech API fallback if audio or buffer decoding is unavailable
 */

export class StoryAudioPlayer {
  constructor({ onWordChange, onStateChange, onEnded }) {
    this.onWordChange = onWordChange || (() => {});
    this.onStateChange = onStateChange || (() => {});
    this.onEnded = onEnded || (() => {});

    this.audio = new Audio();
    this.audio.preload = "auto";
    this.audioCtx = null;
    this.bufferCache = new Map();
    this.activeWordSource = null;

    this.words = [];
    this.currentUrl = null;
    this.currentLang = "en";
    this.playbackRate = 1.0;
    this.rafId = null;
    this.lastHighlightedIndex = -1;

    this.audio.addEventListener("play", () => {
      this.onStateChange({ playing: true });
      this._startSyncLoop();
    });

    this.audio.addEventListener("pause", () => {
      this.onStateChange({ playing: false });
      this._stopSyncLoop();
    });

    this.audio.addEventListener("ended", () => {
      this._stopSyncLoop();
      this.lastHighlightedIndex = -1;
      this.onWordChange(-1);
      this.onStateChange({ playing: false });
      this.onEnded();
    });
  }

  _ensureAudioContext() {
    if (!this.audioCtx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx) this.audioCtx = new Ctx();
    }
    if (this.audioCtx && this.audioCtx.state === "suspended") {
      this.audioCtx.resume().catch(() => {});
    }
    return this.audioCtx;
  }

  async _getDecodedBuffer(url) {
    if (!url) return null;
    if (this.bufferCache.has(url)) return this.bufferCache.get(url);
    const ctx = this._ensureAudioContext();
    if (!ctx) return null;
    try {
      const res = await fetch(url);
      if (!res.ok) return null;
      const arr = await res.arrayBuffer();
      const decoded = await ctx.decodeAudioData(arr);
      this.bufferCache.set(url, decoded);
      return decoded;
    } catch {
      return null;
    }
  }

  loadSceneAudio(url, words, lang = "en") {
    this.stop();
    this.currentUrl = url || null;
    this.words = Array.isArray(words) ? words : [];
    this.currentLang = lang;
    this.lastHighlightedIndex = -1;

    if (this.currentUrl) {
      this.audio.src = this.currentUrl;
      this.audio.playbackRate = this.playbackRate;
      this.audio.load();
      // Pre-warm decoded buffer in background for zero-latency word taps
      this._getDecodedBuffer(this.currentUrl);
    } else {
      this.audio.removeAttribute("src");
    }
  }

  setRate(rate) {
    this.playbackRate = rate;
    this.audio.playbackRate = rate;
  }

  async play() {
    this.stopWordClip();
    if (!this.currentUrl) return;
    this.audio.playbackRate = this.playbackRate;
    try {
      await this.audio.play();
    } catch {
      // Autoplay may be blocked before user gesture; user can tap Play.
      this.onStateChange({ playing: false });
    }
  }

  pause() {
    this.audio.pause();
  }

  togglePlay() {
    if (this.audio.paused) {
      if (this.audio.ended || (this.audio.duration && this.audio.currentTime >= this.audio.duration - 0.05)) {
        this.audio.currentTime = 0;
      }
      this.play();
    } else {
      this.pause();
    }
  }

  replay() {
    this.stopWordClip();
    if (!this.currentUrl) return;
    this.audio.currentTime = 0;
    this.lastHighlightedIndex = -1;
    this.onWordChange(-1);
    this.play();
  }

  stop() {
    this.stopWordClip();
    this.audio.pause();
    try {
      this.audio.currentTime = 0;
    } catch {
      // ignore if media not loaded yet
    }
    this._stopSyncLoop();
    this.lastHighlightedIndex = -1;
    this.onWordChange(-1);
    this.onStateChange({ playing: false });
  }

  stopWordClip() {
    if (this.activeWordSource) {
      try {
        this.activeWordSource.stop();
      } catch {
        // already stopped
      }
      this.activeWordSource.disconnect();
      this.activeWordSource = null;
    }
  }

  /**
   * Play a single tapped word cleanly using Web Audio API sub-clipping
   * with smooth fade-in/fade-out envelopes.
   */
  async playWordSegment({ audioUrl, startMs, endMs, spokenText, lang }) {
    // Pause full narration so the child hears the tapped word clearly
    if (!this.audio.paused) {
      this.audio.pause();
    }
    this.stopWordClip();

    const targetUrl = audioUrl || this.currentUrl;
    const ctx = this._ensureAudioContext();
    const buffer = targetUrl ? await this._getDecodedBuffer(targetUrl) : null;

    if (ctx && buffer && typeof startMs === "number" && typeof endMs === "number") {
      const padBefore = 0.028;
      const padAfter = 0.065;
      const startSec = Math.max(0, startMs / 1000 - padBefore);
      const rawDur = Math.max(0.14, (endMs - startMs) / 1000 + padBefore + padAfter);
      const safeDur = Math.min(rawDur, Math.max(0.05, buffer.duration - startSec));

      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.playbackRate.value = Math.min(1.0, this.playbackRate);

      const gain = ctx.createGain();
      const now = ctx.currentTime;
      const fadeIn = Math.min(0.015, safeDur * 0.2);
      const fadeOut = Math.min(0.03, safeDur * 0.25);
      const playDuration = safeDur / source.playbackRate.value;

      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(1.0, now + fadeIn);
      gain.gain.setValueAtTime(1.0, Math.max(now + fadeIn, now + playDuration - fadeOut));
      gain.gain.linearRampToValueAtTime(0.001, now + playDuration);

      source.connect(gain);
      gain.connect(ctx.destination);

      this.activeWordSource = source;
      return new Promise((resolve) => {
        source.onended = () => {
          if (this.activeWordSource === source) this.activeWordSource = null;
          resolve();
        };
        source.start(now, startSec, safeDur);
      });
    }

    // Fallback: browser Web Speech API
    if ("speechSynthesis" in window && spokenText) {
      return new Promise((resolve) => {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(spokenText);
        const langMap = { en: "en-US", hi: "hi-IN", es: "es-MX", fr: "fr-FR", de: "de-DE" };
        utter.lang = langMap[lang || this.currentLang] || "en-US";
        utter.rate = 0.9;
        utter.onend = () => resolve();
        utter.onerror = () => resolve();
        window.speechSynthesis.speak(utter);
      });
    }
  }

  _startSyncLoop() {
    this._stopSyncLoop();
    const tick = () => {
      if (this.audio.paused || this.audio.ended) return;
      const ms = this.audio.currentTime * 1000;
      let activeIdx = -1;
      for (let i = 0; i < this.words.length; i++) {
        const w = this.words[i];
        if (ms >= w.start_ms - 35 && ms <= w.end_ms + 60) {
          activeIdx = i;
          break;
        }
      }
      if (activeIdx !== this.lastHighlightedIndex) {
        this.lastHighlightedIndex = activeIdx;
        this.onWordChange(activeIdx);
      }
      this.rafId = requestAnimationFrame(tick);
    };
    this.rafId = requestAnimationFrame(tick);
  }

  _stopSyncLoop() {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }
}
