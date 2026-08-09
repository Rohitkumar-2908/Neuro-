// angles.js — joint-angle math, ported 1:1 from the Python reference
// implementation so both the browser (live tracking) and any future
// Python tooling agree on the same numbers.
(function () {
  const MIN_VISIBILITY = 0.4;

  function visible(lm) {
    return !!lm && (lm.visibility ?? 1) >= MIN_VISIBILITY;
  }

  function angleBetween(a, b, c) {
    const abx = a.x - b.x, aby = a.y - b.y;
    const cbx = c.x - b.x, cby = c.y - b.y;
    const dot = abx * cbx + aby * cby;
    const magAB = Math.hypot(abx, aby);
    const magCB = Math.hypot(cbx, cby);
    if (magAB === 0 || magCB === 0) return 0;
    const cos = Math.min(1, Math.max(-1, dot / (magAB * magCB)));
    return (Math.acos(cos) * 180) / Math.PI;
  }

  // BlazePose 33-point indices we care about.
  const IDX = {
    NOSE: 0,
    L_SHOULDER: 11, R_SHOULDER: 12,
    L_ELBOW: 13, R_ELBOW: 14,
    L_WRIST: 15, R_WRIST: 16,
    L_HIP: 23, R_HIP: 24,
    L_KNEE: 25, R_KNEE: 26,
    L_ANKLE: 27, R_ANKLE: 28,
  };

  function computeJointAngles(landmarks) {
    const empty = {
      leftKnee: null, rightKnee: null,
      leftElbow: null, rightElbow: null,
      leftElbowShoulderHip: null, rightElbowShoulderHip: null,
      wristBalance: null,
      leftWristShoulderGap: null, rightWristShoulderGap: null,
      hipLineDeviation: null,
    };
    if (!landmarks || landmarks.length < 33) return empty;

    const lHip = landmarks[IDX.L_HIP], lKnee = landmarks[IDX.L_KNEE], lAnkle = landmarks[IDX.L_ANKLE];
    const rHip = landmarks[IDX.R_HIP], rKnee = landmarks[IDX.R_KNEE], rAnkle = landmarks[IDX.R_ANKLE];
    const lShoulder = landmarks[IDX.L_SHOULDER], lElbow = landmarks[IDX.L_ELBOW], lWrist = landmarks[IDX.L_WRIST];
    const rShoulder = landmarks[IDX.R_SHOULDER], rElbow = landmarks[IDX.R_ELBOW], rWrist = landmarks[IDX.R_WRIST];
    const nose = landmarks[IDX.NOSE];

    const leftKnee = (visible(lHip) && visible(lKnee) && visible(lAnkle)) ? angleBetween(lHip, lKnee, lAnkle) : null;
    const rightKnee = (visible(rHip) && visible(rKnee) && visible(rAnkle)) ? angleBetween(rHip, rKnee, rAnkle) : null;

    const leftElbow = (visible(lShoulder) && visible(lElbow) && visible(lWrist)) ? angleBetween(lShoulder, lElbow, lWrist) : null;
    const rightElbow = (visible(rShoulder) && visible(rElbow) && visible(rWrist)) ? angleBetween(rShoulder, rElbow, rWrist) : null;

    const leftESH = (visible(lWrist) && visible(lShoulder) && visible(lHip)) ? angleBetween(lWrist, lShoulder, lHip) : null;
    const rightESH = (visible(rWrist) && visible(rShoulder) && visible(rHip)) ? angleBetween(rWrist, rShoulder, rHip) : null;

    let wristBalance = null;
    if (visible(lWrist) && visible(rWrist) && visible(lShoulder) && visible(rShoulder)) {
      const shoulderSpan = Math.hypot(lShoulder.x - rShoulder.x, lShoulder.y - rShoulder.y) || 1;
      wristBalance = (Math.abs(lWrist.y - rWrist.y) / shoulderSpan) * 100;
    }

    // Normalized vertical gap between wrist and shoulder — used for pull-ups
    // (chin-over-bar proxy: wrist rises close to / above shoulder height).
    const leftWristShoulderGap = (visible(lWrist) && visible(lShoulder)) ? Math.abs(lWrist.y - lShoulder.y) : null;
    const rightWristShoulderGap = (visible(rWrist) && visible(rShoulder)) ? Math.abs(rWrist.y - rShoulder.y) : null;

    // Plank alignment: how far the hip deviates from the shoulder-ankle line, in degrees.
    let hipLineDeviation = null;
    if (visible(lShoulder) && visible(lHip) && visible(lAnkle)) {
      const straight = angleBetween(lShoulder, lHip, lAnkle);
      hipLineDeviation = Math.abs(180 - straight);
    }

    return {
      leftKnee, rightKnee, leftElbow, rightElbow,
      leftElbowShoulderHip: leftESH, rightElbowShoulderHip: rightESH,
      wristBalance, leftWristShoulderGap, rightWristShoulderGap, hipLineDeviation,
      nose,
    };
  }

  const SQUAT_DEPTH_THRESHOLD = 100;
  const JUMPING_JACK_THRESHOLD = 150;
  const BALANCE_TOLERANCE = 12;

  function assessForm(angles) {
    const kneeAngles = [angles.leftKnee, angles.rightKnee].filter((a) => a !== null);
    const squatDepthOk = kneeAngles.length > 0 && kneeAngles.some((a) => a <= SQUAT_DEPTH_THRESHOLD);

    const armAngles = [angles.leftElbowShoulderHip, angles.rightElbowShoulderHip].filter((a) => a !== null);
    const jumpingJackOk = armAngles.length > 0 && armAngles.every((a) => a >= JUMPING_JACK_THRESHOLD);

    const lateralBalanceOk = angles.wristBalance === null || angles.wristBalance <= BALANCE_TOLERANCE;

    const tracked = [kneeAngles.length > 0, armAngles.length > 0, angles.wristBalance !== null].filter(Boolean).length;
    const passed = [
      kneeAngles.length > 0 && squatDepthOk,
      armAngles.length > 0 && jumpingJackOk,
      angles.wristBalance !== null && lateralBalanceOk,
    ].filter(Boolean).length;

    const accuracyScore = tracked === 0 ? 0 : Math.round((passed / tracked) * 100);
    return { squatDepthOk, jumpingJackOk, lateralBalanceOk, accuracyScore };
  }

  window.NPAngles = { angleBetween, computeJointAngles, assessForm, IDX };
})();
