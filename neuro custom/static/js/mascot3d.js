// mascot3d.js — the only "3D animation" file in the project, built with
// plain Three.js (no React Three Fiber / JSX). Exposes two mount functions
// on window.NPMascot; both are deliberately self-contained so
// kids-games.js / adult-exercises.js can call them without importing
// modules themselves.
import * as THREE from "three";

function baseScene(container) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, container.clientWidth / container.clientHeight, 0.1, 100);
  camera.position.set(0, 0.3, 3.4);

  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio));
  renderer.setSize(container.clientWidth, container.clientHeight);
  container.innerHTML = "";
  container.appendChild(renderer.domElement);

  const resize = () => {
    const w = container.clientWidth, h = container.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  };
  window.addEventListener("resize", resize);

  return { scene, camera, renderer, resize };
}

function mountPulseBot(container) {
  const { scene, camera, renderer } = baseScene(container);

  scene.add(new THREE.AmbientLight(0xffffff, 0.8));
  const p1 = new THREE.PointLight(0xa855f7, 1.4);
  p1.position.set(2, 2, 2);
  scene.add(p1);
  const p2 = new THREE.PointLight(0x10b981, 0.7);
  p2.position.set(-2, -1, 1);
  scene.add(p2);

  const group = new THREE.Group();

  const head = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.55, 0),
    new THREE.MeshStandardMaterial({ color: 0xa855f7, emissive: 0x7c3aed, emissiveIntensity: 0.4, flatShading: true })
  );
  head.position.set(0, 0.55, 0);
  group.add(head);

  const eyeGeo = new THREE.SphereGeometry(0.09, 12, 12);
  const eyeMat = new THREE.MeshStandardMaterial({ color: 0x10b981, emissive: 0x10b981, emissiveIntensity: 1.2 });
  const eyeL = new THREE.Mesh(eyeGeo, eyeMat.clone());
  eyeL.position.set(-0.2, 0.62, 0.48);
  const eyeR = new THREE.Mesh(eyeGeo, eyeMat.clone());
  eyeR.position.set(0.2, 0.62, 0.48);
  group.add(eyeL, eyeR);

  const antenna = new THREE.Mesh(
    new THREE.CylinderGeometry(0.02, 0.02, 0.35, 6),
    new THREE.MeshStandardMaterial({ color: 0x94a3b8, flatShading: true })
  );
  antenna.position.set(0, 1.05, 0);
  const antennaTip = new THREE.Mesh(
    new THREE.SphereGeometry(0.07, 8, 8),
    new THREE.MeshStandardMaterial({ color: 0xfb7185, emissive: 0xfb7185, emissiveIntensity: 0.8 })
  );
  antennaTip.position.set(0, 1.28, 0);
  group.add(antenna, antennaTip);

  const body = new THREE.Mesh(
    new THREE.BoxGeometry(0.7, 0.6, 0.5),
    new THREE.MeshStandardMaterial({ color: 0x152238, emissive: 0x10b981, emissiveIntensity: 0.15, flatShading: true })
  );
  body.position.set(0, -0.35, 0);
  group.add(body);

  const armGeo = new THREE.CapsuleGeometry(0.08, 0.35, 4, 8);
  const armMat = new THREE.MeshStandardMaterial({ color: 0xa855f7, flatShading: true });
  const armL = new THREE.Mesh(armGeo, armMat.clone());
  armL.position.set(-0.5, -0.3, 0);
  armL.rotation.z = 0.3;
  const armR = new THREE.Mesh(armGeo, armMat.clone());
  armR.position.set(0.5, -0.3, 0);
  armR.rotation.z = -0.3;
  group.add(armL, armR);

  scene.add(group);

  let excited = false;
  const clock = new THREE.Clock();
  let sparkles = [];

  function spawnSparkle() {
    const geo = new THREE.SphereGeometry(0.035, 6, 6);
    const mat = new THREE.MeshBasicMaterial({ color: 0xa855f7, transparent: true, opacity: 1 });
    const mesh = new THREE.Mesh(geo, mat);
    const angle = Math.random() * Math.PI * 2;
    mesh.userData = { angle, radius: 0.6, speed: 0.7 + Math.random() * 0.6, life: 1 };
    mesh.position.set(Math.cos(angle) * 0.6, 0.3 + Math.random() * 0.4, Math.sin(angle) * 0.6);
    scene.add(mesh);
    sparkles.push(mesh);
  }

  function animate() {
    const t = clock.getElapsedTime();
    group.rotation.y = Math.sin(t * 0.6) * 0.35;
    group.position.y = excited ? Math.sin(t * 8) * 0.12 : Math.sin(t * 1.6) * 0.05;

    const eyeScale = excited ? 1 + Math.sin(t * 10) * 0.15 : 1;
    eyeL.scale.setScalar(eyeScale);
    eyeR.scale.setScalar(eyeScale);

    if (excited && Math.random() < 0.15) spawnSparkle();
    sparkles.forEach((s) => {
      s.userData.radius += s.userData.speed * 0.01;
      s.userData.life -= 0.02;
      s.position.y += 0.01;
      s.material.opacity = Math.max(0, s.userData.life);
    });
    sparkles = sparkles.filter((s) => {
      if (s.userData.life <= 0) {
        scene.remove(s);
        return false;
      }
      return true;
    });

    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  animate();

  return {
    setExcited(value) { excited = value; },
  };
}

function mountEnergyOrb(container) {
  const { scene, camera, renderer } = baseScene(container);

  scene.add(new THREE.AmbientLight(0xffffff, 0.6));
  const light = new THREE.PointLight(0x10b981, 1.6);
  light.position.set(1.5, 1.5, 2);
  scene.add(light);

  const coreGeo = new THREE.IcosahedronGeometry(0.7, 2);
  const coreMat = new THREE.MeshStandardMaterial({
    color: 0x10b981, emissive: 0x10b981, emissiveIntensity: 0.5,
    metalness: 0.2, roughness: 0.25, wireframe: false,
  });
  const core = new THREE.Mesh(coreGeo, coreMat);
  scene.add(core);

  const wireGeo = new THREE.IcosahedronGeometry(0.92, 1);
  const wireMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8, wireframe: true, transparent: true, opacity: 0.35 });
  const wire = new THREE.Mesh(wireGeo, wireMat);
  scene.add(wire);

  const clock = new THREE.Clock();
  let pulseAmount = 0;

  function animate() {
    const t = clock.getElapsedTime();
    core.rotation.y = t * 0.4;
    core.rotation.x = t * 0.15;
    wire.rotation.y = -t * 0.25;

    pulseAmount *= 0.9;
    const scale = 1 + Math.sin(t * 1.5) * 0.04 + pulseAmount * 0.25;
    core.scale.setScalar(scale);
    wire.scale.setScalar(scale * 1.02);

    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  animate();

  return {
    pulse() { pulseAmount = 1; },
    setColor(hex) {
      coreMat.color.set(hex);
      coreMat.emissive.set(hex);
    },
  };
}

window.NPMascot = { mountPulseBot, mountEnergyOrb };
window.dispatchEvent(new Event("npmascotready"));
