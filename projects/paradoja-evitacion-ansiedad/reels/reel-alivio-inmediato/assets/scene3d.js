import * as THREE from "./three.module.min.js";

function clamp01(v) {
  return Math.max(0, Math.min(1, v));
}

function smoothstep(edge0, edge1, x) {
  const t = clamp01((x - edge0) / Math.max(1e-5, edge1 - edge0));
  return t * t * (3 - 2 * t);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function buildStudioEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color("#0a0b0e");

  const warmStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.8, 1.05), side: THREE.DoubleSide }),
  );
  warmStrip.position.set(-6, 7, 5);
  warmStrip.lookAt(0, 0, 0);
  envScene.add(warmStrip);

  const redStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(9, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 0.4, 0.4), side: THREE.DoubleSide }),
  );
  redStrip.position.set(7, 5, -5);
  redStrip.lookAt(0, 0, 0);
  envScene.add(redStrip);

  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

function makeHumanPawn() {
  const g = new THREE.Group();
  const bodyMat = new THREE.MeshStandardMaterial({ color: "#1d2230", roughness: 0.42, metalness: 0.35 });
  const boneMat = new THREE.MeshStandardMaterial({
    color: "#f2efe9",
    roughness: 0.32,
    metalness: 0.1,
    emissive: new THREE.Color("#d4a359"),
    emissiveIntensity: 0.12,
  });

  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.34, 0.82, 24), bodyMat);
  base.position.y = 0.41;
  base.castShadow = true;
  g.add(base);

  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.46, 10, 20), bodyMat);
  torso.position.y = 1.02;
  torso.castShadow = true;
  g.add(torso);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.2, 24, 24), boneMat);
  head.position.y = 1.56;
  head.castShadow = true;
  g.add(head);

  return g;
}

export function createScene3D(container, config = {}) {
  const width = 1080;
  const height = 1920;

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0a0b0e");
  scene.fog = new THREE.FogExp2("#0a0b0e", 0.05);
  scene.environment = buildStudioEnvironment(renderer);

  const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 60);
  camera.position.set(0, 3.0, 7.6);

  scene.add(new THREE.HemisphereLight("#d4a359", "#0a0b0e", 0.55));

  const keyLight = new THREE.SpotLight("#ffedd5", 48, 22, Math.PI / 4, 0.45, 1.4);
  keyLight.position.set(-4, 7.2, 4.5);
  keyLight.castShadow = true;
  scene.add(keyLight);

  const alarmLight = new THREE.PointLight("#ef4444", 16, 14, 1.5);
  alarmLight.position.set(0, 2.8, 0);
  scene.add(alarmLight);

  // Obsidian studio floor + concentric reference rings
  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(14, 64),
    new THREE.MeshStandardMaterial({ color: "#0d0f16", roughness: 0.72, metalness: 0.25 }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  for (const r of [1.2, 2.0, 2.8, 3.6]) {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(r, 0.015, 10, 72),
      new THREE.MeshBasicMaterial({ color: "#d4a359", transparent: true, opacity: 0.24 }),
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 0.01;
    scene.add(ring);
  }

  // Center Human Pawn
  const pawn = makeHumanPawn();
  scene.add(pawn);

  // Emerald Relief Dome (flashes briefly on escape)
  const reliefMat = new THREE.MeshPhysicalMaterial({
    color: "#6ee7b7",
    emissive: new THREE.Color("#34d399"),
    emissiveIntensity: 0.8,
    roughness: 0.15,
    transparent: true,
    opacity: 0.0,
    side: THREE.DoubleSide,
  });
  const reliefDome = new THREE.Mesh(new THREE.SphereGeometry(1.35, 32, 24, 0, Math.PI * 2, 0, Math.PI * 0.52), reliefMat);
  scene.add(reliefDome);

  // 16 Golden Brass Vertical Cage Bars (start wide, contract tightly into a cage)
  const barCount = 16;
  const barMat = new THREE.MeshStandardMaterial({
    color: "#d4a359",
    roughness: 0.22,
    metalness: 0.92,
    emissive: new THREE.Color("#d4a359"),
    emissiveIntensity: 0.08,
  });
  const bars = [];
  const barGeo = new THREE.CylinderGeometry(0.036, 0.036, 3.2, 16);
  for (let i = 0; i < barCount; i++) {
    const a = (i / barCount) * Math.PI * 2;
    const bar = new THREE.Mesh(barGeo, barMat);
    bar.userData.angle = a;
    bar.position.set(Math.cos(a) * 3.6, 1.6, Math.sin(a) * 3.6);
    bar.castShadow = true;
    scene.add(bar);
    bars.push(bar);
  }

  // Top & Bottom Cage Rings
  const cageTopRing = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.045, 14, 64), barMat);
  cageTopRing.rotation.x = Math.PI / 2;
  cageTopRing.position.y = 3.2;
  scene.add(cageTopRing);

  // Expanding Crimson Alarm Shockwaves (2 waves: 1x and 2x)
  const alarmRings = [];
  for (let i = 0; i < 3; i++) {
    const m = new THREE.MeshBasicMaterial({ color: "#ef4444", transparent: true, opacity: 0.0, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.TorusGeometry(1.1 + i * 0.55, 0.045, 14, 64), m);
    mesh.rotation.x = Math.PI / 2;
    mesh.position.y = 0.8 + i * 0.65;
    scene.add(mesh);
    alarmRings.push({ mesh, mat: m, idx: i });
  }

  const tRelief = config.reliefStart ?? 10.5;
  const tRebound = config.reboundStart ?? 19.5;
  const tCage = config.cageStart ?? 28.0;

  return function render3D(t) {
    // Camera smoothly orbits & elevates as cage tightens
    const p1 = smoothstep(0, tRelief, t);
    const p2 = smoothstep(tRelief, tRebound, t);
    const p3 = smoothstep(tRebound, tCage + 6, t);

    const angle = lerp(-0.3, 0.35, p1) + lerp(0, 0.55, p2) + lerp(0, 0.5, p3);
    const camR = lerp(7.6, 6.2, p1) + lerp(0, 0.6, p2) - lerp(0, 0.8, p3);
    const camY = lerp(2.5, 2.2, p1) + lerp(0, 1.1, p2) + lerp(0, 1.2, p3);
    camera.position.set(Math.sin(angle) * camR, camY, Math.cos(angle) * camR);
    camera.lookAt(0, 1.2, 0);

    // Cage radius shrinks in 3 distinct stages
    const shrink1 = smoothstep(tRelief + 1.5, tRebound, t);
    const shrink2 = smoothstep(tRebound, tCage, t);
    const shrink3 = smoothstep(tCage, tCage + 6.5, t);
    const cageRadius = lerp(3.6, 2.55, shrink1) - lerp(0, 0.9, shrink2) - lerp(0, 0.68, shrink3);
    const barScaleY = lerp(0.55, 1.0, smoothstep(2.0, tCage, t));

    for (const bar of bars) {
      const a = bar.userData.angle;
      bar.position.set(Math.cos(a) * cageRadius, 1.6 * barScaleY, Math.sin(a) * cageRadius);
      bar.scale.set(1, barScaleY, 1);
    }
    cageTopRing.scale.setScalar(cageRadius);
    cageTopRing.position.y = 3.2 * barScaleY;

    // Brief emerald relief dome during escape phase
    const reliefWave = Math.sin(clamp01((t - tRelief) / 4.2) * Math.PI);
    reliefMat.opacity = reliefWave * 0.38;
    reliefDome.scale.setScalar(0.95 + reliefWave * 0.15);

    // Crimson alarm rings double in intensity after tRebound
    const doubleFactor = smoothstep(tRebound - 1.0, tRebound + 1.5, t);
    const speed = lerp(1.1, 2.2, doubleFactor);
    for (const r of alarmRings) {
      const phase = ((t * speed + r.idx * 0.33) % 1.0);
      r.mesh.scale.setScalar(0.55 + phase * lerp(1.2, 2.1, doubleFactor));
      r.mat.opacity = (1 - phase) * lerp(0.42, 0.92, doubleFactor);
    }

    alarmLight.color.set(reliefWave > 0.3 ? "#34d399" : "#ef4444");
    alarmLight.intensity = lerp(14, 34, doubleFactor) + Math.sin(t * 5.0) * 5;

    renderer.render(scene, camera);
  };
}
