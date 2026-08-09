// audio.js — synthesized SFX (Web Audio oscillators, no audio files) +
// a throttled Web Speech API voice coach. Attached to window.NPAudio /
// window.NPVoice so every page can use them without a bundler.
(function () {
  let ctx = null;
  function getCtx() {
    if (!ctx) ctx = new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  function tone(freq, startOffset, duration, gain = 0.15, type = "sine") {
    const c = getCtx();
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = type;
    osc.frequency.value = freq;
    const t0 = c.currentTime + startOffset;
    g.gain.setValueAtTime(0, t0);
    g.gain.linearRampToValueAtTime(gain, t0 + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
    osc.connect(g).connect(c.destination);
    osc.start(t0);
    osc.stop(t0 + duration + 0.05);
  }

  window.NPAudio = {
    playSuccessChime() {
      tone(523.25, 0, 0.18, 0.14, "triangle");
      tone(659.25, 0.08, 0.2, 0.12, "triangle");
      tone(783.99, 0.16, 0.28, 0.12, "triangle");
    },
    playWarningBlip() {
      tone(392.0, 0, 0.15, 0.08, "sine");
      tone(311.13, 0.05, 0.2, 0.07, "sine");
    },
    playLevelUpFanfare() {
      [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => tone(f, i * 0.09, 0.3, 0.13, "square"));
    },
    playRepTick() {
      tone(880, 0, 0.08, 0.06, "sine");
    },
  };

  let lastSpokenAt = 0;
  window.NPVoice = {
    speak(text, { force = false, minGapMs = 3000 } = {}) {
      if (!window.speechSynthesis) return;
      const now = performance.now();
      if (!force && now - lastSpokenAt < minGapMs) return;
      lastSpokenAt = now;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.rate = 1.02;
      u.pitch = 1.0;
      u.volume = 0.9;
      window.speechSynthesis.speak(u);
    },
  };
})();
