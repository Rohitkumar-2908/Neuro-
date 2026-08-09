// stem-puzzles.js — turns body position into puzzle input. Grading always
// happens server-side (Flask's /api/stem/verify + stem_content.py); this
// file only ever reports "the player is standing under choice 2" or
// "the player reached the H2 chip," never whether that's correct.
(function () {
  const puzzle = window.NEUROPULSE_STEM_PUZZLE;
  const moveProblem = window.NEUROPULSE_MOVE_PROBLEM;
  const chemPuzzle = window.NEUROPULSE_CHEM_PUZZLE;

  const videoEl = document.getElementById("webcam-stream");
  const gameCanvas = document.getElementById("game-canvas");
  const gctx = gameCanvas.getContext("2d");

  const repCountEl = document.getElementById("rep-count");
  const sessionXpEl = document.getElementById("session-xp");
  const cameraGate = document.getElementById("camera-gate");
  const enableBtn = document.getElementById("enable-camera-btn");
  const cameraError = document.getElementById("camera-error");
  const endBtn = document.getElementById("end-session-btn");

  const storageKey = `np-stem-${puzzle.id}`;
  let solved = parseInt(sessionStorage.getItem(storageKey + "-solved") || "0", 10);
  let sessionXp = parseInt(sessionStorage.getItem(storageKey + "-xp") || "0", 10);
  repCountEl.textContent = solved;
  sessionXpEl.textContent = sessionXp;

  let mascot = null;
  let sessionStart = null;
  let engine = null;
  let particles = [];
  let feedbackMsg = "";
  let feedbackUntil = 0;

  function resizeGameCanvas() {
    const w = videoEl.clientWidth || 1280;
    const h = videoEl.clientHeight || 720;
    if (gameCanvas.width !== w || gameCanvas.height !== h) {
      gameCanvas.width = w;
      gameCanvas.height = h;
    }
  }

  function mirroredPoint(lm) {
    return { x: (1 - lm.x), y: lm.y };
  }

  function showFeedback(msg, ms = 1600) {
    feedbackMsg = msg;
    feedbackUntil = performance.now() + ms;
  }

  function drawFeedback() {
    if (performance.now() > feedbackUntil || !feedbackMsg) return;
    gctx.save();
    gctx.font = "bold 26px Inter, sans-serif";
    gctx.textAlign = "center";
    gctx.fillStyle = "rgba(15,23,42,0.7)";
    gctx.fillRect(gameCanvas.width / 2 - 220, gameCanvas.height - 90, 440, 50);
    gctx.fillStyle = "#ffffff";
    gctx.fillText(feedbackMsg, gameCanvas.width / 2, gameCanvas.height - 58);
    gctx.restore();
  }

  function spawnCelebration(x, y) {
    for (let i = 0; i < 26; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 90 + Math.random() * 200;
      particles.push({
        x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life: 1,
        color: ["#10B981", "#A855F7", "#FB7185", "#38BDF8"][i % 4],
      });
    }
  }

  function drawParticles() {
    particles = particles.filter((p) => p.life > 0);
    particles.forEach((p) => {
      p.x += p.vx / 60; p.y += p.vy / 60; p.vy += 8; p.life -= 0.02;
      gctx.globalAlpha = Math.max(0, p.life);
      gctx.fillStyle = p.color;
      gctx.fillRect(p.x - 3, p.y - 3, 6, 6);
      gctx.globalAlpha = 1;
    });
  }

  function celebrate(xp) {
    solved += 1;
    sessionXp += xp;
    repCountEl.textContent = solved;
    sessionXpEl.textContent = sessionXp;
    sessionStorage.setItem(storageKey + "-solved", solved);
    sessionStorage.setItem(storageKey + "-xp", sessionXp);
    window.NPAudio.playLevelUpFanfare();
    if (mascot) mascot.setExcited(true);
    setTimeout(() => mascot && mascot.setExcited(false), 1200);
  }

  async function verify(payload) {
    const durationSeconds = sessionStart ? Math.round((performance.now() - sessionStart) / 1000) : 0;
    const res = await window.NPFetch("/api/stem/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ puzzle_id: puzzle.id, duration_seconds: durationSeconds, ...payload }),
    });
    return res.json();
  }

  // ---- Math: move-select --------------------------------------------------
  let mathState = { holdZone: null, holdStart: 0, locked: false };

  function updateMathJump(frame) {
    const W = gameCanvas.width, H = gameCanvas.height;
    const choices = moveProblem.choices;
    const zoneW = W / choices.length;

    gctx.save();
    gctx.font = "bold 30px Inter, sans-serif";
    gctx.textAlign = "center";
    gctx.fillStyle = "#ffffff";
    gctx.shadowBlur = 10; gctx.shadowColor = puzzle.color;
    gctx.fillText(moveProblem.question, W / 2, 60);
    gctx.restore();

    choices.forEach((choice, i) => {
      const cx = zoneW * i + zoneW / 2;
      gctx.save();
      gctx.strokeStyle = "rgba(255,255,255,0.25)";
      gctx.lineWidth = 2;
      gctx.setLineDash([6, 8]);
      gctx.beginPath(); gctx.moveTo(zoneW * (i + 1), 0); gctx.lineTo(zoneW * (i + 1), H); gctx.stroke();
      gctx.setLineDash([]);
      gctx.font = "bold 46px 'Space Grotesk', sans-serif";
      gctx.textAlign = "center";
      gctx.fillStyle = "rgba(255,255,255,0.9)";
      gctx.fillText(choice, cx, H - 60);
      gctx.restore();
    });

    if (mathState.locked || !frame.landmarks) return;

    const nose = frame.landmarks[window.NPAngles.IDX.NOSE];
    if (!nose || (nose.visibility ?? 1) < 0.4) return;
    const px = mirroredPoint(nose).x * W;
    const zone = Math.min(choices.length - 1, Math.max(0, Math.floor(px / zoneW)));

    if (zone !== mathState.holdZone) {
      mathState.holdZone = zone;
      mathState.holdStart = performance.now();
    }
    const held = performance.now() - mathState.holdStart;
    const progress = Math.min(1, held / 900);

    gctx.save();
    gctx.fillStyle = puzzle.color;
    gctx.globalAlpha = 0.25;
    gctx.fillRect(zone * zoneW, H - 120, zoneW * progress / 1, 12);
    gctx.globalAlpha = 1;
    gctx.restore();

    if (progress >= 1) {
      mathState.locked = true;
      verify({ selected_index: zone }).then((data) => {
        if (data.correct) {
          celebrate(puzzle.xp_per_solve || 18);
          spawnCelebration(zone * zoneW + zoneW / 2, H - 60);
          showFeedback("Correct! Loading a new problem…");
          setTimeout(() => window.location.reload(), 1400);
        } else {
          showFeedback("Not quite — try again!");
          mathState.locked = false;
          mathState.holdZone = null;
        }
      });
    }
  }

  // ---- Chemistry: reach-to-balance -----------------------------------------
  let chemState = null;

  function initChemState() {
    const reactants = chemPuzzle.reactants.map((formula, i) => ({
      formula, coeff: 1, side: "reactant", index: i,
    }));
    const products = chemPuzzle.products.map((formula, i) => ({
      formula, coeff: 1, side: "product", index: i,
    }));
    chemState = { reactants, products, lastHitAt: {}, lastCheckAt: 0 };
  }

  function chipPositions(W, H) {
    const chips = [...chemState.reactants, ...chemState.products];
    const reactantCount = chemState.reactants.length;
    const productCount = chemState.products.length;
    return chips.map((chip, globalIdx) => {
      if (chip.side === "reactant") {
        const slot = chip.index;
        return { chip, x: W * (0.15 + (slot / Math.max(1, reactantCount)) * 0.3), y: H * 0.3 };
      }
      const slot = chip.index;
      return { chip, x: W * (0.58 + (slot / Math.max(1, productCount)) * 0.3), y: H * 0.3 };
    });
  }

  function updateChemistry(frame) {
    if (!chemState) initChemState();
    const W = gameCanvas.width, H = gameCanvas.height;

    gctx.save();
    gctx.font = "20px Inter, sans-serif";
    gctx.fillStyle = "rgba(255,255,255,0.85)";
    gctx.textAlign = "center";
    gctx.fillText(chemPuzzle.hint, W / 2, 40);
    gctx.font = "bold 28px 'Space Grotesk', sans-serif";
    gctx.fillStyle = "#ffffff";
    gctx.fillText("→", W / 2, H * 0.3 + 8);
    gctx.restore();

    const positions = chipPositions(W, H);
    positions.forEach(({ chip, x, y }) => {
      gctx.save();
      gctx.shadowBlur = 18;
      gctx.shadowColor = chip.side === "reactant" ? "#38BDF8" : "#A855F7";
      gctx.fillStyle = chip.side === "reactant" ? "#38BDF8" : "#A855F7";
      gctx.beginPath(); gctx.arc(x, y, 42, 0, Math.PI * 2); gctx.fill();
      gctx.fillStyle = "#0F172A";
      gctx.font = "bold 18px 'Space Grotesk', sans-serif";
      gctx.textAlign = "center";
      gctx.fillText(`${chip.coeff}×${chip.formula}`, x, y + 6);
      gctx.restore();
    });

    const hands = frame.landmarks
      ? [window.NPAngles.IDX.L_WRIST, window.NPAngles.IDX.R_WRIST]
          .map((i) => frame.landmarks[i])
          .filter((lm) => lm && (lm.visibility ?? 1) > 0.4)
          .map((lm) => ({ x: mirroredPoint(lm).x * W, y: mirroredPoint(lm).y * H }))
      : [];

    const now = performance.now();
    positions.forEach(({ chip, x, y }) => {
      const key = `${chip.side}-${chip.index}`;
      const cooldownOk = !chemState.lastHitAt[key] || now - chemState.lastHitAt[key] > 700;
      if (cooldownOk && hands.some((h) => Math.hypot(h.x - x, h.y - y) < 55)) {
        chip.coeff = Math.min(9, chip.coeff + 1);
        chemState.lastHitAt[key] = now;
        window.NPAudio.playRepTick();
        spawnCelebration(x, y);
      }
    });

    // Squat to check the current coefficients.
    const knee = frame.angles.leftKnee ?? frame.angles.rightKnee;
    if (knee !== null && knee < 120 && now - chemState.lastCheckAt > 1800) {
      chemState.lastCheckAt = now;
      verify({
        reactant_coeffs: chemState.reactants.map((r) => r.coeff),
        product_coeffs: chemState.products.map((p) => p.coeff),
      }).then((data) => {
        if (data.correct) {
          celebrate(puzzle.xp_per_solve || 26);
          spawnCelebration(W / 2, H * 0.3);
          showFeedback("Balanced! Great chemistry! 🎉");
          setTimeout(() => window.location.reload(), 1600);
        } else {
          showFeedback("Not balanced yet — keep adjusting!");
        }
      });
    }

    drawFeedback();
  }

  function onFrame(frame) {
    resizeGameCanvas();
    gctx.clearRect(0, 0, gameCanvas.width, gameCanvas.height);
    if (puzzle.mechanic === "move-select") updateMathJump(frame);
    else updateChemistry(frame);
    drawParticles();
    drawFeedback();
  }

  enableBtn.addEventListener("click", async () => {
    cameraError.textContent = "";
    enableBtn.disabled = true;
    enableBtn.textContent = "Starting…";
    try {
      engine = new window.PoseEngine({
        imgEl: videoEl,
        onFrame,
        onError: (msg) => {
          cameraError.textContent = msg || "Lost connection to the camera.";
          cameraGate.style.display = "flex";
          enableBtn.disabled = false;
          enableBtn.textContent = "Turn on Camera";
        },
      });
      await engine.start();
      cameraGate.style.display = "none";
      sessionStart = performance.now();
      const mascotStage = document.getElementById("mascot-stage");
      if (window.NPMascot) mascot = window.NPMascot.mountPulseBot(mascotStage);
      else window.addEventListener("npmascotready", () => { mascot = window.NPMascot.mountPulseBot(mascotStage); }, { once: true });
    } catch (err) {
      cameraError.textContent = err.message || "Couldn't access the camera on this computer. Check it isn't in use by another app.";
      enableBtn.disabled = false;
      enableBtn.textContent = "Turn on Camera";
    }
  });

  endBtn.addEventListener("click", async () => {
    if (engine) engine.stop();
    window.location.href = "/dashboard";
  });
})();
