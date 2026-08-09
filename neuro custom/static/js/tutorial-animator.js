// tutorial-animator.js — a self-contained, original animated stick-figure
// demonstration for each exercise, so anyone who doesn't want their camera
// on can still learn correct form. No external video files, no camera
// access at all — just canvas drawing driven by a looping phase value.
(function () {
  function lerp(a, b, t) { return a + (b - a) * t; }
  // Smooth 0->1->0 easing so the loop doesn't snap at the ends.
  function bounce(t) { return (1 - Math.cos(t * Math.PI * 2)) / 2; }

  function drawLimb(ctx, x1, y1, x2, y2, color) {
    ctx.strokeStyle = color;
    ctx.lineWidth = 10;
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }

  function drawFigure(ctx, joints, color) {
    const { head, neck, hip, lShoulder, rShoulder, lElbow, rElbow, lHand, rHand, lKnee, rKnee, lFoot, rFoot } = joints;
    drawLimb(ctx, neck.x, neck.y, hip.x, hip.y, color);       // torso
    drawLimb(ctx, lShoulder.x, lShoulder.y, lElbow.x, lElbow.y, color);
    drawLimb(ctx, lElbow.x, lElbow.y, lHand.x, lHand.y, color);
    drawLimb(ctx, rShoulder.x, rShoulder.y, rElbow.x, rElbow.y, color);
    drawLimb(ctx, rElbow.x, rElbow.y, rHand.x, rHand.y, color);
    drawLimb(ctx, hip.x, hip.y, lKnee.x, lKnee.y, color);
    drawLimb(ctx, lKnee.x, lKnee.y, lFoot.x, lFoot.y, color);
    drawLimb(ctx, hip.x, hip.y, rKnee.x, rKnee.y, color);
    drawLimb(ctx, rKnee.x, rKnee.y, rFoot.x, rFoot.y, color);

    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(head.x, head.y, 22, 0, Math.PI * 2);
    ctx.fill();
  }

  // Each pose function returns a joints object for a given phase [0,1] and
  // a base origin {x, y}. Loosely proportioned, illustrative rather than
  // biomechanically exact — the point is to convey the movement pattern.
  const POSES = {
    squat: (p, o) => {
      const t = bounce(p);
      const dip = lerp(0, 55, t);
      const hipY = o.y - 90 + dip;
      return {
        head: { x: o.x, y: hipY - 90 },
        neck: { x: o.x, y: hipY - 70 },
        hip: { x: o.x, y: hipY },
        lShoulder: { x: o.x - 18, y: hipY - 65 }, rShoulder: { x: o.x + 18, y: hipY - 65 },
        lElbow: { x: o.x - 40, y: hipY - 90 + t * 20 }, rElbow: { x: o.x + 40, y: hipY - 90 + t * 20 },
        lHand: { x: o.x - 55, y: hipY - 110 + t * 20 }, rHand: { x: o.x + 55, y: hipY - 110 + t * 20 },
        lKnee: { x: o.x - 26, y: hipY + 45 + dip * 0.3 }, rKnee: { x: o.x + 26, y: hipY + 45 + dip * 0.3 },
        lFoot: { x: o.x - 28, y: o.y + 60 }, rFoot: { x: o.x + 28, y: o.y + 60 },
      };
    },
    jumping_jack: (p, o) => {
      const t = bounce(p);
      const spread = lerp(14, 55, t);
      const armY = lerp(o.y - 30, o.y - 130, t);
      return {
        head: { x: o.x, y: o.y - 170 },
        neck: { x: o.x, y: o.y - 150 },
        hip: { x: o.x, y: o.y - 90 },
        lShoulder: { x: o.x - 18, y: o.y - 145 }, rShoulder: { x: o.x + 18, y: o.y - 145 },
        lElbow: { x: o.x - spread, y: armY }, rElbow: { x: o.x + spread, y: armY },
        lHand: { x: o.x - spread * 1.3, y: armY - 25 }, rHand: { x: o.x + spread * 1.3, y: armY - 25 },
        lKnee: { x: o.x - spread * 0.7, y: o.y - 40 }, rKnee: { x: o.x + spread * 0.7, y: o.y - 40 },
        lFoot: { x: o.x - spread, y: o.y + 60 }, rFoot: { x: o.x + spread, y: o.y + 60 },
      };
    },
    pushup: (p, o) => {
      const t = bounce(p);
      const dip = lerp(0, 26, t);
      const baseY = o.y - 20;
      return {
        head: { x: o.x - 110, y: baseY - 6 + dip },
        neck: { x: o.x - 90, y: baseY + dip },
        hip: { x: o.x + 10, y: baseY + 4 + dip * 0.6 },
        lShoulder: { x: o.x - 85, y: baseY + 4 + dip }, rShoulder: { x: o.x - 85, y: baseY + 4 + dip },
        lElbow: { x: o.x - 75, y: baseY + 35 + dip * 0.5 }, rElbow: { x: o.x - 95, y: baseY + 35 + dip * 0.5 },
        lHand: { x: o.x - 70, y: baseY + 60 }, rHand: { x: o.x - 100, y: baseY + 60 },
        lKnee: { x: o.x + 75, y: baseY + 20 + dip * 0.6 }, rKnee: { x: o.x + 75, y: baseY + 20 + dip * 0.6 },
        lFoot: { x: o.x + 130, y: baseY + 55 }, rFoot: { x: o.x + 130, y: baseY + 55 },
      };
    },
    pullup: (p, o) => {
      const t = bounce(p);
      const rise = lerp(0, 60, t);
      const barY = o.y - 190;
      return {
        head: { x: o.x, y: barY + 30 - rise },
        neck: { x: o.x, y: barY + 50 - rise },
        hip: { x: o.x, y: barY + 140 - rise * 0.4 },
        lShoulder: { x: o.x - 18, y: barY + 55 - rise }, rShoulder: { x: o.x + 18, y: barY + 55 - rise },
        lElbow: { x: o.x - 30, y: barY + (10 - rise * 0.7) }, rElbow: { x: o.x + 30, y: barY + (10 - rise * 0.7) },
        lHand: { x: o.x - 22, y: barY }, rHand: { x: o.x + 22, y: barY },
        lKnee: { x: o.x - 14, y: barY + 190 - rise * 0.4 }, rKnee: { x: o.x + 14, y: barY + 190 - rise * 0.4 },
        lFoot: { x: o.x - 16, y: barY + 230 - rise * 0.4 }, rFoot: { x: o.x + 16, y: barY + 230 - rise * 0.4 },
      };
    },
    lunge: (p, o) => {
      const t = bounce(p);
      const step = lerp(10, 60, t);
      const dip = lerp(0, 40, t);
      const hipY = o.y - 90 + dip * 0.5;
      return {
        head: { x: o.x, y: hipY - 90 },
        neck: { x: o.x, y: hipY - 70 },
        hip: { x: o.x, y: hipY },
        lShoulder: { x: o.x - 18, y: hipY - 65 }, rShoulder: { x: o.x + 18, y: hipY - 65 },
        lElbow: { x: o.x - 30, y: hipY - 40 }, rElbow: { x: o.x + 30, y: hipY - 40 },
        lHand: { x: o.x - 35, y: hipY - 10 }, rHand: { x: o.x + 35, y: hipY - 10 },
        lKnee: { x: o.x - step, y: hipY + 45 + dip * 0.3 }, rKnee: { x: o.x + 22, y: hipY + 55 },
        lFoot: { x: o.x - step - 6, y: o.y + 60 }, rFoot: { x: o.x + 30, y: o.y + 40 },
      };
    },
    lateral_raise: (p, o) => {
      const t = bounce(p);
      const armY = lerp(o.y - 55, o.y - 130, t);
      const spread = lerp(10, 70, t);
      return {
        head: { x: o.x, y: o.y - 170 },
        neck: { x: o.x, y: o.y - 150 },
        hip: { x: o.x, y: o.y - 90 },
        lShoulder: { x: o.x - 18, y: o.y - 145 }, rShoulder: { x: o.x + 18, y: o.y - 145 },
        lElbow: { x: o.x - spread, y: armY }, rElbow: { x: o.x + spread, y: armY },
        lHand: { x: o.x - spread * 1.2, y: armY - 5 }, rHand: { x: o.x + spread * 1.2, y: armY - 5 },
        lKnee: { x: o.x - 14, y: o.y - 40 }, rKnee: { x: o.x + 14, y: o.y - 40 },
        lFoot: { x: o.x - 16, y: o.y + 60 }, rFoot: { x: o.x + 16, y: o.y + 60 },
      };
    },
    plank: (p, o) => {
      const breathe = Math.sin(p * Math.PI * 2) * 3;
      const baseY = o.y - 20 + breathe;
      return {
        head: { x: o.x - 110, y: baseY - 4 },
        neck: { x: o.x - 90, y: baseY },
        hip: { x: o.x + 10, y: baseY + 2 },
        lShoulder: { x: o.x - 85, y: baseY + 4 }, rShoulder: { x: o.x - 85, y: baseY + 4 },
        lElbow: { x: o.x - 78, y: baseY + 35 }, rElbow: { x: o.x - 92, y: baseY + 35 },
        lHand: { x: o.x - 75, y: baseY + 55 }, rHand: { x: o.x - 95, y: baseY + 55 },
        lKnee: { x: o.x + 75, y: baseY + 18 }, rKnee: { x: o.x + 75, y: baseY + 18 },
        lFoot: { x: o.x + 130, y: baseY + 50 }, rFoot: { x: o.x + 130, y: baseY + 50 },
      };
    },
  };

  function startTutorialAnimation(canvas, animationType, color) {
    const ctx = canvas.getContext("2d");
    const pose = POSES[animationType] || POSES.squat;
    let raf = null;
    let start = performance.now();
    const cycleMs = 2600;

    function frame(now) {
      const elapsed = (now - start) % cycleMs;
      const p = elapsed / cycleMs;
      const w = canvas.width, h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      // Floor line for visual grounding.
      ctx.strokeStyle = "rgba(148,163,184,0.35)";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(20, h - 40);
      ctx.lineTo(w - 20, h - 40);
      ctx.stroke();

      const origin = { x: w / 2, y: h - 40 };
      const joints = pose(p, origin);
      drawFigure(ctx, joints, color || "#10B981");

      raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
    return { stop: () => raf && cancelAnimationFrame(raf) };
  }

  window.NPTutorialAnimator = { start: startTutorialAnimation };
})();
