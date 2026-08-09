// kids-games.js — drives whichever game the player picked, using the shared
// PoseEngine for landmarks. Each "mechanic" is a small self-contained update
// function so adding a 7th game later means adding one function + one
// catalog entry (see catalog.py), not touching this file's plumbing.
(function () {
  const cfg = window.NEUROPULSE_GAME;
  const encouragement = window.NEUROPULSE_ENCOURAGEMENT || ["Great job!"];

  const videoEl = document.getElementById("webcam-stream");
  const gameCanvas = document.getElementById("game-canvas");
  const gctx = gameCanvas.getContext("2d");

  const repCountEl = document.getElementById("rep-count");
  const sessionXpEl = document.getElementById("session-xp");
  const encourageBanner = document.getElementById("encourage-banner");
  const cameraGate = document.getElementById("camera-gate");
  const enableBtn = document.getElementById("enable-camera-btn");
  const cameraError = document.getElementById("camera-error");
  const endBtn = document.getElementById("end-session-btn");

  let score = 0;
  let sessionXp = 0;
  let sessionStart = null;
  let mascot = null;
  let latestFrame = null;

  // Biomechanics accumulators — feed src/api/log-activity so the Growth &
  // Health page (biomechanics.py) has something to trend/flag.
  let reactionSamples = [];
  let symmetrySamples = [];
  let kneeMin = null;

  // ---- generic entities ----------------------------------------------------
  let targets = []; // { x, y, r, id, born, kind }
  let particles = [];
  let trail = [];
  let dodgeState = { blobs: [], streak: 0 };
  let mimicState = { pose: null, poseStartedAt: 0, holdNeeded: 1600, index: 0 };
  let jumpState = { baselineY: null, samples: [], lastJumpAt: 0 };
  let nextSpawnAt = 0;
  let idCounter = 0;

  const ANIMAL_POSES = [
    { name: "Flamingo", emoji: "🦩", check: (a, lm) => oneLegUp(lm) },
    { name: "Eagle", emoji: "🦅", check: (a) => armsWideOpen(a) },
    { name: "T-Rex", emoji: "🦖", check: (a, lm) => armsBentIn(lm) },
  ];

  function resizeGameCanvas() {
    const w = videoEl.clientWidth || 1280;
    const h = videoEl.clientHeight || 720;
    if (gameCanvas.width !== w || gameCanvas.height !== h) {
      gameCanvas.width = w;
      gameCanvas.height = h;
    }
  }

  function mirroredHandPositions(landmarks) {
    if (!landmarks) return [];
    const idxs = [window.NPAngles.IDX.L_WRIST, window.NPAngles.IDX.R_WRIST, window.NPAngles.IDX.NOSE];
    return idxs
      .map((i) => landmarks[i])
      .filter((lm) => lm && (lm.visibility ?? 1) > 0.4)
      .map((lm) => ({ x: 1 - lm.x, y: lm.y }));
  }

  function armsWideOpen(angles) {
    const a = [angles.leftElbowShoulderHip, angles.rightElbowShoulderHip].filter((x) => x !== null);
    return a.length > 0 && a.every((x) => x >= 140);
  }
  function armsBentIn(landmarks) {
    if (!landmarks) return false;
    const angles = window.NPAngles.computeJointAngles(landmarks);
    const a = [angles.leftElbow, angles.rightElbow].filter((x) => x !== null);
    return a.length > 0 && a.every((x) => x < 110);
  }
  function oneLegUp(landmarks) {
    if (!landmarks) return false;
    const lAnkle = landmarks[window.NPAngles.IDX.L_ANKLE];
    const rAnkle = landmarks[window.NPAngles.IDX.R_ANKLE];
    if (!lAnkle || !rAnkle) return false;
    return Math.abs(lAnkle.y - rAnkle.y) > 0.12;
  }

  function addXp(amount) {
    sessionXp += amount;
    sessionXpEl.textContent = sessionXp;
    if (mascot) mascot.setExcited(true);
    setTimeout(() => mascot && mascot.setExcited(false), 900);
    window.NPAudio.playSuccessChime();
    if (score % 5 === 0) window.NPAudio.playLevelUpFanfare();
    flashEncouragement();
  }

  function flashEncouragement() {
    encourageBanner.textContent = encouragement[Math.floor(Math.random() * encouragement.length)];
    encourageBanner.style.opacity = "1";
  }

  function spawnParticles(x, y, color) {
    for (let i = 0; i < 22; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 80 + Math.random() * 180;
      particles.push({ x, y, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life: 1, color });
    }
  }

  function drawGlowCircle(ctx, x, y, r, color) {
    ctx.save();
    ctx.shadowBlur = 22;
    ctx.shadowColor = color;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  // ---- mechanic: reach (Star Catcher) / reach-up (Balloon Pop) --------------
  function updateReach(frame, dtNow) {
    const W = gameCanvas.width, H = gameCanvas.height;
    if (dtNow > nextSpawnAt && targets.length < 3) {
      nextSpawnAt = dtNow + 900;
      targets.push({
        id: idCounter++,
        x: (0.12 + Math.random() * 0.76) * W,
        y: (cfg.mechanic === "reach-up" ? 0.75 : 0.15 + Math.random() * 0.6) * H,
        r: 22,
        born: dtNow,
        vy: cfg.mechanic === "reach-up" ? -40 : 0,
      });
    }
    const hands = mirroredHandPositions(frame.landmarks).map((h) => ({ x: h.x * W, y: h.y * H }));
    targets = targets.filter((t) => {
      t.y += t.vy * (1 / 60);
      const caught = hands.some((h) => Math.hypot(h.x - t.x, h.y - t.y) < 60);
      const expired = dtNow - t.born > 4500 || t.y < -40;
      if (caught) {
        score++;
        repCountEl.textContent = score;
        spawnParticles(t.x, t.y, cfg.color);
        addXp(cfg.xp_per_catch);
        reactionSamples.push(dtNow - t.born);
      }
      return !caught && !expired;
    });

    targets.forEach((t) => {
      const bob = Math.sin(dtNow / 300 + t.id) * 6;
      drawGlowCircle(gctx, t.x, t.y + bob, t.r, cfg.color);
    });
  }

  // ---- mechanic: dodge (Dodge the Blob) --------------------------------------
  function updateDodge(frame, dtNow) {
    const W = gameCanvas.width, H = gameCanvas.height;
    if (dtNow > nextSpawnAt) {
      nextSpawnAt = dtNow + 1400;
      const fromLeft = Math.random() < 0.5;
      dodgeState.blobs.push({
        id: idCounter++, x: fromLeft ? -40 : W + 40, y: 0.3 * H + Math.random() * 0.4 * H,
        vx: (fromLeft ? 1 : -1) * (220 + Math.random() * 100), hit: false,
      });
    }
    const bodyPts = (frame.landmarks || []).filter((lm) => (lm.visibility ?? 1) > 0.4)
      .map((lm) => ({ x: (1 - lm.x) * W, y: lm.y * H }));

    dodgeState.blobs = dodgeState.blobs.filter((b) => {
      b.x += b.vx * (1 / 60);
      const collided = bodyPts.some((p) => Math.hypot(p.x - b.x, p.y - b.y) < 46);
      const offscreen = b.x < -60 || b.x > W + 60;
      if (collided && !b.hit) {
        b.hit = true;
        window.NPAudio.playWarningBlip();
      }
      if (offscreen) {
        if (!b.hit) {
          score++;
          repCountEl.textContent = score;
          addXp(cfg.xp_per_catch);
        }
        return false;
      }
      return true;
    });

    dodgeState.blobs.forEach((b) => drawGlowCircle(gctx, b.x, b.y, 24, b.hit ? "#FB7185" : cfg.color));
  }

  // ---- mechanic: draw (Rainbow Trail) -----------------------------------------
  function updateDraw(frame, dtNow) {
    const W = gameCanvas.width, H = gameCanvas.height;
    const hand = mirroredHandPositions(frame.landmarks)[0];
    if (hand) {
      trail.push({ x: hand.x * W, y: hand.y * H, born: dtNow });
      if (trail.length % 20 === 0) {
        score++;
        repCountEl.textContent = score;
        addXp(cfg.xp_per_catch);
      }
    }
    trail = trail.filter((p) => dtNow - p.born < 2500);
    gctx.lineCap = "round";
    for (let i = 1; i < trail.length; i++) {
      const hue = (i * 6) % 360;
      gctx.strokeStyle = `hsl(${hue}, 90%, 60%)`;
      gctx.lineWidth = 8;
      gctx.beginPath();
      gctx.moveTo(trail[i - 1].x, trail[i - 1].y);
      gctx.lineTo(trail[i].x, trail[i].y);
      gctx.stroke();
    }
  }

  // ---- mechanic: pose-match (Animal Mimic) -----------------------------------
  function updatePoseMatch(frame, dtNow) {
    if (!mimicState.pose) {
      mimicState.pose = ANIMAL_POSES[mimicState.index % ANIMAL_POSES.length];
      mimicState.poseStartedAt = dtNow;
    }
    const target = mimicState.pose;
    gctx.save();
    gctx.font = "bold 42px 'Fredoka', sans-serif";
    gctx.fillStyle = "#ffffff";
    gctx.textAlign = "center";
    gctx.shadowBlur = 12;
    gctx.shadowColor = cfg.color;
    gctx.fillText(`${target.emoji} Make a ${target.name}!`, gameCanvas.width / 2, 70);
    gctx.restore();

    const matched = target.check(frame.angles, frame.landmarks);
    if (matched) {
      if (!mimicState.matchStart) mimicState.matchStart = dtNow;
      const held = dtNow - mimicState.matchStart;
      if (held > mimicState.holdNeeded) {
        score++;
        repCountEl.textContent = score;
        addXp(cfg.xp_per_catch);
        mimicState.index++;
        mimicState.pose = null;
        mimicState.matchStart = null;
      }
    } else {
      mimicState.matchStart = null;
    }
  }

  // ---- mechanic: jump (Bubble Jump) -------------------------------------------
  function updateJump(frame, dtNow) {
    const W = gameCanvas.width, H = gameCanvas.height;
    const nose = frame.landmarks ? frame.landmarks[window.NPAngles.IDX.NOSE] : null;

    if (nose && jumpState.baselineY === null) {
      jumpState.samples.push(nose.y);
      if (jumpState.samples.length > 30) {
        jumpState.baselineY = jumpState.samples.reduce((a, b) => a + b, 0) / jumpState.samples.length;
      }
    }

    if (dtNow > nextSpawnAt && targets.length < 3) {
      nextSpawnAt = dtNow + 1100;
      targets.push({ id: idCounter++, x: (0.15 + Math.random() * 0.7) * W, y: 0.12 * H + Math.random() * 40, born: dtNow });
    }

    const jumped = nose && jumpState.baselineY !== null && (jumpState.baselineY - nose.y) > 0.06;
    if (jumped && dtNow - jumpState.lastJumpAt > 500) {
      jumpState.lastJumpAt = dtNow;
      const headX = (1 - nose.x) * W, headY = nose.y * H;
      targets = targets.filter((t) => {
        const hit = Math.hypot(headX - t.x, headY - t.y) < 70;
        if (hit) {
          score++;
          repCountEl.textContent = score;
          spawnParticles(t.x, t.y, cfg.color);
          addXp(cfg.xp_per_catch);
          reactionSamples.push(dtNow - t.born);
        }
        return !hit;
      });
    }
    targets = targets.filter((t) => dtNow - t.born < 5000);
    targets.forEach((t) => drawGlowCircle(gctx, t.x, t.y + Math.sin(dtNow / 250 + t.id) * 5, 20, cfg.color));
  }

  const MECHANICS = {
    "reach": updateReach,
    "reach-up": updateReach,
    "dodge": updateDodge,
    "draw": updateDraw,
    "pose-match": updatePoseMatch,
    "jump": updateJump,
  };

  function drawParticles(dtNow) {
    particles = particles.filter((p) => p.life > 0);
    particles.forEach((p) => {
      p.x += p.vx / 60; p.y += p.vy / 60; p.vy += 8;
      p.life -= 0.025;
      gctx.globalAlpha = Math.max(0, p.life);
      gctx.fillStyle = p.color;
      gctx.fillRect(p.x - 3, p.y - 3, 6, 6);
      gctx.globalAlpha = 1;
    });
  }

  function onFrame(frame) {
    latestFrame = frame;
    resizeGameCanvas();
    gctx.clearRect(0, 0, gameCanvas.width, gameCanvas.height);
    const dtNow = performance.now();
    (MECHANICS[cfg.mechanic] || updateReach)(frame, dtNow);
    drawParticles(dtNow);

    if (frame.angles.wristBalance !== null) {
      symmetrySamples.push(Math.max(0, 100 - frame.angles.wristBalance));
    }
    const knee = frame.angles.leftKnee ?? frame.angles.rightKnee;
    if (knee !== null) kneeMin = kneeMin === null ? knee : Math.min(kneeMin, knee);
  }

  let engine = null;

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
      flashEncouragement();
    } catch (err) {
      cameraError.textContent = err.message || "Couldn't access the camera on this computer. Check it isn't in use by another app.";
      enableBtn.disabled = false;
      enableBtn.textContent = "Turn on Camera";
    }
  });

  endBtn.addEventListener("click", async () => {
    const durationSeconds = sessionStart ? Math.round((performance.now() - sessionStart) / 1000) : 0;
    const avg = (arr) => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : null);
    const reactionAvg = avg(reactionSamples);
    await window.NPFetch("/api/log-activity", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        activity_id: cfg.id,
        activity_name: cfg.name,
        category: "kids_game",
        reps: score,
        duration_seconds: durationSeconds,
        xp_earned: sessionXp,
        accuracy: latestFrame ? latestFrame.form.accuracyScore : 0,
        knee_min_angle: kneeMin,
        symmetry_avg: avg(symmetrySamples),
        reaction_ms_avg: reactionAvg,
        jump_explosion_avg: cfg.mechanic === "jump" && reactionAvg ? Math.max(0, 4000 / reactionAvg) : null,
        hip_alignment_avg: null,
      }),
    });
    if (engine) engine.stop();
    window.location.href = "/dashboard";
  });
})();
