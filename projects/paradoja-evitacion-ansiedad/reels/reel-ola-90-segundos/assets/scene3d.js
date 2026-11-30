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

  const goldStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.85, 1.1), side: THREE.DoubleSide }),
  );
  goldStrip.position.set(-6, 7, 5);
  goldStrip.lookAt(0, 0, 0);
  envScene.add(goldStrip);

  const redStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(8, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.45, 0.45), side: THREE.DoubleSide }),
  );
  redStrip.position.set(6, 5, -5);
  redStrip.lookAt(0, 0, 0);
  envScene.add(redStrip);

  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

export function createScene3D(container, config = {}) {
  const width = 1080;
  const height = 1920;

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.shadowMap.enabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0a0b0e");
  scene.fog = new THREE.FogExp2("#0a0b0e", 0.048);
  scene.environment = buildStudioEnvironment(renderer);

  const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 60);
  camera.position.set(0, 3.0, 8.2);

  scene.add(new THREE.HemisphereLight("#d4a359", "#0a0b0e", 0.55));
  const keyLight = new THREE.SpotLight("#fff3dc", 45, 22, Math.PI / 4, 0.45, 1.4);
  keyLight.position.set(-4, 7.5, 5);
  scene.add(keyLight);

  const orbLight = new THREE.PointLight("#ef4444", 24, 14, 1.5);
  orbLight.position.set(0, 3.4, 0);
  scene.add(orbLight);

  // Dark Timeline Floor Grid
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(24, 24),
    new THREE.MeshStandardMaterial({ color: "#0d0f16", roughness: 0.72, metalness: 0.2 }),
  );
  floor.rotation.x = -Math.PI / 2;
  scene.add(floor);

  const grid = new THREE.GridHelper(18, 28, "#d4a359", "#1d2130");
  grid.position.y = 0.005;
  grid.material.transparent = true;
  grid.material.opacity = 0.28;
  scene.add(grid);

  // Overhead Smoke Detector Orb (Randolph Nesse)
  const detectorGroup = new THREE.Group();
  detectorGroup.position.set(0, 3.35, 0);
  const darkMetal = new THREE.MeshStandardMaterial({ color: "#171a24", roughness: 0.3, metalness: 0.8 });
  const brassMat = new THREE.MeshStandardMaterial({ color: "#d4a359", roughness: 0.22, metalness: 0.92 });
  const lensMat = new THREE.MeshStandardMaterial({
    color: "#ef4444",
    emissive: new THREE.Color("#ef4444"),
    emissiveIntensity: 2.4,
    roughness: 0.15,
  });

  const orbBody = new THREE.Mesh(new THREE.SphereGeometry(0.56, 32, 24), darkMetal);
  const orbRing1 = new THREE.Mesh(new THREE.TorusGeometry(0.72, 0.035, 14, 64), brassMat);
  orbRing1.rotation.x = Math.PI / 2;
  const orbRing2 = new THREE.Mesh(new THREE.TorusGeometry(0.88, 0.025, 14, 64), lensMat);
  orbRing2.rotation.x = Math.PI / 2.4;
  const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.28, 0.12, 24), lensMat);
  lens.position.y = -0.52;
  detectorGroup.add(orbBody, orbRing1, orbRing2, lens);
  scene.add(detectorGroup);

  // Volumetric Alert Cone under Detector
  const coneMat = new THREE.MeshBasicMaterial({
    color: "#ef4444",
    transparent: true,
    opacity: 0.14,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const cone = new THREE.Mesh(new THREE.ConeGeometry(2.1, 3.2, 48, 1, true), coneMat);
  cone.position.set(0, 1.65, 0);
  scene.add(cone);

  // 3D Adrenaline Wave Ribbon (44 vertical PBR bars along X)
  const barCount = 44;
  const bars = [];
  const barGeo = new THREE.BoxGeometry(0.11, 1.0, 0.24);
  for (let i = 0; i < barCount; i++) {
    const u = i / (barCount - 1); // 0..1
    const x = lerp(-3.3, 3.3, u);
    const mat = new THREE.MeshStandardMaterial({
      color: "#d4a359",
      emissive: new THREE.Color("#d4a359"),
      emissiveIntensity: 0.55,
      roughness: 0.28,
      metalness: 0.55,
    });
    const m = new THREE.Mesh(barGeo, mat);
    m.position.set(x, 0.5, 0);
    scene.add(m);
    bars.push({ mesh: m, mat, u });
  }

  const tSecondShot = config.secondShotStart ?? 21.0;
  const tCalm = config.calmStart ?? 34.0;

  return function render3D(t) {
    const p1 = smoothstep(0, tSecondShot, t);
    const p2 = smoothstep(tSecondShot, tCalm, t);

    const angle = lerp(-0.22, 0.26, p1) + lerp(0, -0.32, p2);
    const camR = lerp(8.4, 7.2, p1) + lerp(0, 0.6, p2);
    const camY = lerp(2.85, 2.45, p1) + lerp(0, 0.4, p2);
    camera.position.set(Math.sin(angle) * camR, camY, Math.cos(angle) * camR);
    camera.lookAt(0, 1.55, 0);

    // Detector orb floats & scans
    detectorGroup.position.y = 3.35 + Math.sin(t * 1.8) * 0.08;
    orbRing1.rotation.z = t * 0.9;
    orbRing2.rotation.y = -t * 1.4;

    const rumination = smoothstep(tSecondShot - 1.0, tSecondShot + 2.0, t) * (1 - smoothstep(tCalm, tCalm + 4.0, t) * 0.72);
    const calmFactor = smoothstep(tCalm, tCalm + 3.5, t);

    // Update 44 wave bars: natural 90s bell curve vs repeated crimson rumination spikes
    const revealU = smoothstep(0.0, 6.0, t);
    for (const b of bars) {
      const u = b.u;
      // Natural 90s wave peaks at u=0.28 and decays smoothly to 0.12
      const natWave = Math.exp(-Math.pow((u - 0.26) / 0.15, 2)) * 2.15 + 0.14;
      // Rumination spikes ignite after u=0.35
      const spikeEnv = smoothstep(0.32, 0.45, u);
      const spikes = spikeEnv * (1.25 + 0.95 * Math.abs(Math.sin((u * 14.0) - t * 2.4)));

      const h = (natWave + spikes * rumination) * smoothstep(u - 0.15, u + 0.05, revealU + 0.2);
      const clampedH = Math.max(0.08, h);
      b.mesh.scale.set(1, clampedH, 1);
      b.mesh.position.y = clampedH * 0.5;

      // Color blend: gold/emerald for natural decay, crimson for rumination spikes
      const isSpike = spikeEnv * rumination;
      if (calmFactor > 0.2 && u > 0.4) {
        b.mat.color.set("#6ee7b7");
        b.mat.emissive.set("#34d399");
        b.mat.emissiveIntensity = 0.65;
      } else if (isSpike > 0.35) {
        b.mat.color.set("#f87171");
        b.mat.emissive.set("#ef4444");
        b.mat.emissiveIntensity = 0.95;
      } else {
        b.mat.color.set("#d4a359");
        b.mat.emissive.set("#d4a359");
        b.mat.emissiveIntensity = 0.55;
      }
    }

    const pulse = 0.5 + 0.5 * Math.sin(t * (rumination > 0.3 ? 8.0 : 3.2));
    lensMat.emissiveIntensity = 1.6 + pulse * 1.4 + rumination * 1.2;
    coneMat.opacity = 0.08 + pulse * 0.08 + rumination * 0.14;
    orbLight.intensity = 18 + pulse * 12 + rumination * 16;

    renderer.render(scene, camera);
  };
}
