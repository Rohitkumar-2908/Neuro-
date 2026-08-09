// login-animation.js — lightweight floating-particle canvas for the auth
// pages. Deliberately simple (no dependency) so the login page loads instantly.
(function () {
  const canvas = document.getElementById("login-particles");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");

  const COLORS = ["#A855F7", "#10B981", "#FB7185", "#38BDF8", "#F59E0B"];
  let particles = [];
  let w, h;

  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
  }

  function makeParticles(count) {
    particles = Array.from({ length: count }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      r: 1.5 + Math.random() * 2.5,
      vx: (Math.random() - 0.5) * 0.25,
      vy: (Math.random() - 0.5) * 0.25,
      color: COLORS[Math.floor(Math.random() * COLORS.length)],
      twinkle: Math.random() * Math.PI * 2,
    }));
  }

  function tick() {
    ctx.clearRect(0, 0, w, h);
    const t = performance.now() / 1000;

    for (const p of particles) {
      p.x += p.vx;
      p.y += p.vy;
      if (p.x < 0) p.x = w;
      if (p.x > w) p.x = 0;
      if (p.y < 0) p.y = h;
      if (p.y > h) p.y = 0;

      const alpha = 0.35 + Math.sin(t * 1.5 + p.twinkle) * 0.25;
      ctx.beginPath();
      ctx.fillStyle = p.color;
      ctx.globalAlpha = Math.max(0.1, alpha);
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    // Connect nearby particles with faint lines — subtle "constellation" feel.
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const a = particles[i], b = particles[j];
        const dist = Math.hypot(a.x - b.x, a.y - b.y);
        if (dist < 120) {
          ctx.beginPath();
          ctx.strokeStyle = "rgba(148,163,184,0.12)";
          ctx.lineWidth = 1;
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        }
      }
    }

    requestAnimationFrame(tick);
  }

  resize();
  makeParticles(Math.min(70, Math.floor((w * h) / 18000)));
  window.addEventListener("resize", () => {
    resize();
    makeParticles(Math.min(70, Math.floor((w * h) / 18000)));
  });
  requestAnimationFrame(tick);
})();
