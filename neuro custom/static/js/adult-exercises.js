// adult-exercises.js — one generic rep/hold-tracking engine shared by all
// 7 exercises. Which joint metric to watch, and its up/down thresholds,
// come entirely from catalog.py (passed in as window.NEUROPULSE_EXERCISE),
// so adding an 8th exercise is a catalog entry, not new tracking code.
(function () {
  const ex = window.NEUROPULSE_EXERCISE;
  const motivationLines = window.NEUROPULSE_MOTIVATION_LINES || ["Keep going!"];

  const videoEl = document.getElementById("webcam-stream");
  const repCountEl = document.getElementById("rep-count");
  const formScoreEl = document.getElementById("form-score");
  const sessionXpEl = document.getElementById("session-xp");
  const sessionCalEl = document.getElementById("session-cal");
  const motivationBanner = document.getElementById("motivation-banner");
  const cameraGate = document.getElementById("camera-gate");
  const enableBtn = document.getElementById("enable-camera-btn");
  const cameraError = document.getElementById("camera-error");
  const endBtn = document.getElementById("end-session-btn");

  let reps = 0;
  let sessionXp = 0;
  let sessionStart = null;
  let orb = null;
  let repState = "up"; // generic state machine: up <-> down
  let holdSeconds = 0;
  let lastTick = performance.now();
  let lastCoachAt = 0;
  let latestFrame = null;
  let engine = null;

  // Biomechanics accumulators for the Growth & Health page.
  let symmetrySamples = [];
  let kneeMin = null;
  let hipAlignmentSamples = [];

  function metricValue(angles) {
    switch (ex.metric) {
      case "knee_angle":
        return angles.leftKnee ?? angles.rightKnee ?? null;
      case "elbow_angle":
        return angles.leftElbow ?? angles.rightElbow ?? null;
      case "arm_extension":
        return angles.leftElbowShoulderHip ?? angles.rightElbowShoulderHip ?? null;
      case "wrist_shoulder_gap":
        return angles.leftWristShoulderGap ?? angles.rightWristShoulderGap ?? null;
      case "hold_timer":
        return angles.hipLineDeviation ?? null;
      default:
        return null;
    }
  }

  function addXp(amount) {
    sessionXp += amount;
    sessionXpEl.textContent = sessionXp;
    const cal = (ex.calories_per_rep || ex.calories_per_second || 0) * (ex.metric === "hold_timer" ? 1 : 1);
    sessionCalEl.textContent = ((sessionXp / (ex.xp_per_rep || ex.xp_per_second || 1)) * (ex.calories_per_rep || ex.calories_per_second || 0.25)).toFixed(1);
    window.NPAudio.playRepTick();
    if (orb) orb.pulse();
  }

  function rotateMotivation() {
    motivationBanner.style.opacity = "0";
    setTimeout(() => {
      motivationBanner.textContent = motivationLines[Math.floor(Math.random() * motivationLines.length)];
      motivationBanner.style.opacity = "1";
    }, 350);
  }
  setInterval(rotateMotivation, 8000);

  function updateRepStateMachine(value, dtSeconds) {
    if (value === null) return;

    if (ex.metric === "hold_timer") {
      const aligned = value <= ex.hip_alignment_threshold;
      if (aligned) {
        holdSeconds += dtSeconds;
        repCountEl.textContent = Math.floor(holdSeconds);
        if (Math.floor(holdSeconds) > 0 && Math.floor(holdSeconds) % 5 === 0) {
          addXp((ex.xp_per_second || 1) * 5);
        }
      }
      formScoreEl.textContent = aligned ? "Aligned ✅" : "Adjust hips";
      formScoreEl.style.color = aligned ? "var(--emerald)" : "var(--coral)";
      return;
    }

    // Pull-up's gap metric is inverted: "down" (low pull) = large gap, "up"
    // (chin over bar) = small gap. Everything else: down = small angle.
    const inverted = ex.metric === "wrist_shoulder_gap";
    const isDownPose = inverted ? value >= ex.down_threshold : value <= ex.down_threshold;
    const isUpPose = inverted ? value <= ex.up_threshold : value >= ex.up_threshold;

    const now = performance.now();
    if (repState === "up" && isDownPose) {
      repState = "down";
      if (now - lastCoachAt > 3000) {
        window.NPVoice.speak(`Nice ${ex.name.toLowerCase()} depth, control the movement.`);
        lastCoachAt = now;
      }
    } else if (repState === "down" && isUpPose) {
      repState = "up";
      reps++;
      repCountEl.textContent = reps;
      addXp(ex.xp_per_rep || 10);
      if (now - lastCoachAt > 3000) {
        window.NPVoice.speak("Great rep! Keep that pace.");
        lastCoachAt = now;
      }
    }

    formScoreEl.textContent = `${Math.round(value)}°`;
  }

  function onFrame(frame) {
    latestFrame = frame;
    const now = performance.now();
    const dtSeconds = (now - lastTick) / 1000;
    lastTick = now;

    const value = metricValue(frame.angles);
    updateRepStateMachine(value, dtSeconds);

    if (ex.metric !== "hold_timer") {
      formScoreEl.style.color = frame.form.accuracyScore >= 70 ? "var(--emerald)" : "var(--coral)";
    }

    if (frame.angles.wristBalance !== null) {
      symmetrySamples.push(Math.max(0, 100 - frame.angles.wristBalance));
    }
    const knee = frame.angles.leftKnee ?? frame.angles.rightKnee;
    if (knee !== null) kneeMin = kneeMin === null ? knee : Math.min(kneeMin, knee);
    if (ex.metric === "hold_timer" && frame.angles.hipLineDeviation !== null) {
      hipAlignmentSamples.push(Math.max(0, 100 - frame.angles.hipLineDeviation));
    }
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
      window.NPCameraEngineInstance = engine;
      cameraGate.style.display = "none";
      sessionStart = performance.now();
      lastTick = performance.now();
      const mascotStage = document.getElementById("mascot-stage");
      if (window.NPMascot) {
        orb = window.NPMascot.mountEnergyOrb(mascotStage);
        orb.setColor(ex.color);
      } else {
        window.addEventListener("npmascotready", () => {
          orb = window.NPMascot.mountEnergyOrb(mascotStage);
          orb.setColor(ex.color);
        }, { once: true });
      }
      window.NPVoice.speak(`${ex.name} tracker ready. Let's see a full rep.`, { force: true });
      rotateMotivation();
    } catch (err) {
      cameraError.textContent = err.message || "Couldn't access the camera on this computer. Check it isn't in use by another app.";
      enableBtn.disabled = false;
      enableBtn.textContent = "Turn on Camera";
    }
  });

  endBtn.addEventListener("click", async () => {
    const durationSeconds = sessionStart ? Math.round((performance.now() - sessionStart) / 1000) : 0;
    const avg = (arr) => (arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : null);
    await window.NPFetch("/api/log-activity", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        activity_id: ex.id,
        activity_name: ex.name,
        category: "adult_exercise",
        reps: ex.metric === "hold_timer" ? Math.floor(holdSeconds) : reps,
        duration_seconds: durationSeconds,
        xp_earned: sessionXp,
        accuracy: latestFrame ? latestFrame.form.accuracyScore : 0,
        knee_min_angle: kneeMin,
        symmetry_avg: avg(symmetrySamples),
        reaction_ms_avg: null,
        jump_explosion_avg: null,
        hip_alignment_avg: avg(hipAlignmentSamples),
      }),
    });
    if (engine) engine.stop();
    window.NPCameraEngineInstance = null;
    window.location.href = "/dashboard";
  });
})();
