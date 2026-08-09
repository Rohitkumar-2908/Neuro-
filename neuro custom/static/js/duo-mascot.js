// duo-mascot.js — a friendly, bouncy CSS-driven mascot for the login and
// register pages, in the spirit of Duolingo's owl: no heavy 3D needed here,
// just a character with personality that makes the auth flow feel less
// like a form and more like the app itself. Pupils track the cursor for a
// little extra life; the speech bubble cycles through short, warm lines.
(function () {
  const LOGIN_LINES = [
    "Hi there! Ready to move? 👋",
    "I missed you! Let's go!",
    "Games, exercises, and puzzles await!",
    "Your streak is waiting for you 🔥",
  ];
  const REGISTER_LINES = [
    "Let's set you up! 🚀",
    "Kid or grown-up — pick your side!",
    "This'll only take a minute!",
    "So excited to meet you!",
  ];

  function init() {
    const mascot = document.getElementById("duo-mascot");
    const bubble = document.getElementById("duo-speech");
    if (!mascot || !bubble) return;

    const lines = mascot.dataset.variant === "register" ? REGISTER_LINES : LOGIN_LINES;
    let i = 0;

    function showLine() {
      bubble.style.opacity = "0";
      setTimeout(() => {
        bubble.textContent = lines[i % lines.length];
        bubble.style.opacity = "1";
        i++;
      }, 250);
    }
    showLine();
    setInterval(showLine, 3200);

    // Occasional friendly "wave" — a quick rotation wiggle.
    setInterval(() => {
      mascot.classList.add("duo-wave");
      setTimeout(() => mascot.classList.remove("duo-wave"), 600);
    }, 5000);

    // Pupils gently track the cursor.
    const pupils = mascot.querySelectorAll(".duo-pupil");
    document.addEventListener("mousemove", (e) => {
      const rect = mascot.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = Math.max(-3, Math.min(3, (e.clientX - cx) / 60));
      const dy = Math.max(-2, Math.min(2, (e.clientY - cy) / 60));
      pupils.forEach((p) => { p.style.transform = `translate(${dx}px, ${dy}px)`; });
    });

    // Periodic blink.
    const eyes = mascot.querySelectorAll(".duo-eye");
    setInterval(() => {
      eyes.forEach((e) => e.classList.add("duo-blink"));
      setTimeout(() => eyes.forEach((e) => e.classList.remove("duo-blink")), 160);
    }, 3600);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
