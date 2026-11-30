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

  const warmKey = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.85, 1.15), side: THREE.DoubleSide }),
  );
  warmKey.position.set(-6, 7, 5);
  warmKey.lookAt(0, 0, 0);
  envScene.add(warmKey);

  const crimsonRim = new THREE.Mesh(
    new THREE.PlaneGeometry(8, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.45, 0.45), side: THREE.DoubleSide }),
  );
  crimsonRim.position.set(7, 5, -5);
  crimsonRim.lookAt(0, 0, 0);
  envScene.add(crimsonRim);

  const topFill = new THREE.Mesh(
    new THREE.PlaneGeometry(12, 12),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.85, 0.9, 1.0), side: THREE.DoubleSide }),
  );
  topFill.position.set(0, 10, 0);
  topFill.rotation.x = Math.PI / 2;
  envScene.add(topFill);

  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

function makeSculptedBear() {
  const group = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({
    color: "#f2efe9",
    roughness: 0.28,
    metalness: 0.08,
    emissive: new THREE.Color("#f2efe9"),
    emissiveIntensity: 0.14,
  });

  // Torso
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 0.68, 12, 24), mat);
  body.rotation.z = Math.PI / 2;
  body.position.set(0, 0.68, 0);
  body.castShadow = true;
  group.add(body);

  // Shoulders hump
  const hump = new THREE.Mesh(new THREE.SphereGeometry(0.38, 24, 24), mat);
  hump.position.set(0.34, 0.82, 0);
  hump.scale.set(1.0, 0.9, 0.95);
  group.add(hump);

  // Neck + Head
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.28, 24, 24), mat);
  head.position.set(0.76, 0.92, 0);
  head.scale.set(1.18, 0.92, 0.92);
  group.add(head);

  const snout = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.16, 0.28, 18), mat);
  snout.rotation.z = -Math.PI / 2;
  snout.position.set(1.05, 0.86, 0);
  group.add(snout);

  // Ears
  const earGeo = new THREE.SphereGeometry(0.085, 16, 16);
  const earL = new THREE.Mesh(earGeo, mat);
  earL.position.set(0.68, 1.15, 0.16);
  const earR = new THREE.Mesh(earGeo, mat);
  earR.position.set(0.68, 1.15, -0.16);
  group.add(earL, earR);

  // 4 sturdy legs
  const legGeo = new THREE.CylinderGeometry(0.14, 0.12, 0.56, 18);
  const legPositions = [
    [0.36, 0.28, 0.2],
    [0.36, 0.28, -0.2],
    [-0.36, 0.28, 0.2],
    [-0.36, 0.28, -0.2],
  ];
  for (const [x, y, z] of legPositions) {
    const leg = new THREE.Mesh(legGeo, mat);
    leg.position.set(x, y, z);
    leg.castShadow = true;
    group.add(leg);
  }

  // Tail
  const tail = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), mat);
  tail.position.set(-0.68, 0.72, 0);
  group.add(tail);

  group.userData.mat = mat;
  return group;
}

function makeBrassBell() {
  const g = new THREE.Group();
  const brass = new THREE.MeshStandardMaterial({
    color: "#d4a359",
    roughness: 0.25,
    metalness: 0.88,
  });
  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 0.08, 32), new THREE.MeshStandardMaterial({ color: "#151821", roughness: 0.5, metalness: 0.4 }));
  base.position.y = 0.04;
  g.add(base);

  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.28, 32, 20, 0, Math.PI * 2, 0, Math.PI * 0.52), brass);
  dome.position.y = 0.08;
  g.add(dome);

  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.14, 16), brass);
  stem.position.y = 0.36;
  g.add(stem);

  const btn = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.04, 24), brass);
  btn.position.y = 0.43;
  g.add(btn);
  g.userData.btn = btn;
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
  scene.fog = new THREE.FogExp2("#0a0b0e", 0.055);
  scene.environment = buildStudioEnvironment(renderer);

  const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 60);
  camera.position.set(0, 2.6, 7.2);

  // Lights
  const hemi = new THREE.HemisphereLight("#d4a359", "#0a0b0e", 0.55);
  scene.add(hemi);

  const keyLight = new THREE.SpotLight("#fff3dc", 46, 22, Math.PI / 4, 0.45, 1.4);
  keyLight.position.set(-3.5, 6.8, 4.5);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const crimsonLight = new THREE.PointLight("#ef4444", 18, 12, 1.6);
  crimsonLight.position.set(2.4, 2.2, -1.8);
  scene.add(crimsonLight);

  // Floor + subtle obsidian grid
  const floor = new THREE.Mesh(
    new THREE.CircleGeometry(14, 64),
    new THREE.MeshStandardMaterial({ color: "#0e1017", roughness: 0.72, metalness: 0.25 }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  const grid = new THREE.GridHelper(16, 24, "#d4a359", "#1d2130");
  grid.position.y = 0.005;
  grid.material.transparent = true;
  grid.material.opacity = 0.28;
  scene.add(grid);

  // Center Obsidian Pedestal
  const pedestal = new THREE.Mesh(
    new THREE.CylinderGeometry(1.55, 1.72, 0.34, 48),
    new THREE.MeshStandardMaterial({ color: "#141722", roughness: 0.35, metalness: 0.55 }),
  );
  pedestal.position.y = 0.17;
  pedestal.receiveShadow = true;
  scene.add(pedestal);

  const brassTrim = new THREE.Mesh(
    new THREE.TorusGeometry(1.56, 0.025, 16, 64),
    new THREE.MeshStandardMaterial({ color: "#d4a359", roughness: 0.25, metalness: 0.9 }),
  );
  brassTrim.rotation.x = Math.PI / 2;
  brassTrim.position.y = 0.34;
  scene.add(brassTrim);

  // Sculpted White Bear
  const bear = makeSculptedBear();
  bear.position.set(-0.1, 0.34, 0);
  bear.rotation.y = -0.35;
  scene.add(bear);

  // Glass Vitrine
  const glass = new THREE.Mesh(
    new THREE.CylinderGeometry(1.48, 1.48, 2.2, 48, 1, true),
    new THREE.MeshPhysicalMaterial({
      color: "#cbd5e1",
      roughness: 0.08,
      metalness: 0.05,
      transmission: 0.75,
      transparent: true,
      opacity: 0.24,
      side: THREE.DoubleSide,
    }),
  );
  glass.position.y = 1.44;
  scene.add(glass);

  // Prohibition Ring + Slash
  const prohibGroup = new THREE.Group();
  prohibGroup.position.set(0, 1.25, 0);
  const redMat = new THREE.MeshStandardMaterial({
    color: "#ef4444",
    emissive: new THREE.Color("#c93b3b"),
    emissiveIntensity: 1.8,
    roughness: 0.25,
    metalness: 0.4,
  });
  const prohibRing = new THREE.Mesh(new THREE.TorusGeometry(1.75, 0.055, 18, 64), redMat);
  const prohibSlash = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.09, 0.09), redMat);
  prohibSlash.rotation.z = Math.PI / 4;
  prohibGroup.add(prohibRing, prohibSlash);
  scene.add(prohibGroup);

  // Dual Process Orbital Rings (Gold Distractor vs Crimson Monitor)
  const goldOrbit = new THREE.Mesh(
    new THREE.TorusGeometry(2.2, 0.028, 14, 72),
    new THREE.MeshStandardMaterial({
      color: "#d4a359",
      emissive: new THREE.Color("#d4a359"),
      emissiveIntensity: 0.9,
      roughness: 0.25,
      metalness: 0.85,
    }),
  );
  goldOrbit.position.y = 1.25;
  goldOrbit.rotation.x = Math.PI / 2.3;
  scene.add(goldOrbit);

  const monitorOrbit = new THREE.Mesh(
    new THREE.TorusGeometry(2.45, 0.032, 14, 72),
    new THREE.MeshStandardMaterial({
      color: "#f87171",
      emissive: new THREE.Color("#ef4444"),
      emissiveIntensity: 1.4,
      roughness: 0.25,
      metalness: 0.5,
    }),
  );
  monitorOrbit.position.y = 1.25;
  monitorOrbit.rotation.x = -Math.PI / 2.6;
  scene.add(monitorOrbit);

  // Brass Bell (Wegner 1987)
  const bell = makeBrassBell();
  bell.position.set(1.55, 0.0, 1.35);
  scene.add(bell);

  // Bell shockwave ring
  const shockMat = new THREE.MeshBasicMaterial({ color: "#ef4444", transparent: true, opacity: 0.0, side: THREE.DoubleSide });
  const shockRing = new THREE.Mesh(new THREE.RingGeometry(0.35, 0.44, 48), shockMat);
  shockRing.rotation.x = -Math.PI / 2;
  shockRing.position.set(1.55, 0.05, 1.35);
  scene.add(shockRing);

  const tWegner = config.wegnerStart ?? 10.0;
  const tDual = config.dualStart ?? 19.0;
  const tCta = config.ctaStart ?? 30.0;

  return function render3D(t) {
    // Camera choreography
    const p1 = smoothstep(0, tWegner, t);
    const p2 = smoothstep(tWegner, tDual, t);
    const p3 = smoothstep(tDual, tCta, t);

    const angle = lerp(-0.28, 0.42, p1) + lerp(0, 0.65, p2) + lerp(0, -0.45, p3);
    const radius = lerp(6.8, 5.4, p1) + lerp(0, 0.9, p2) + lerp(0, 0.5, p3);
    const camY = lerp(2.35, 2.05, p1) + lerp(0, 0.85, p2) - lerp(0, 0.25, p3);

    camera.position.set(Math.sin(angle) * radius, camY, Math.cos(angle) * radius);
    camera.lookAt(0, 1.25, 0);

    // Bear slowly rotates and grows brighter/larger on rebound
    bear.rotation.y = -0.35 + t * 0.22;
    const rebound = smoothstep(tWegner - 1.5, tDual + 4.0, t);
    const sBear = lerp(0.96, 1.18, rebound) + Math.sin(t * 2.6) * 0.02;
    bear.scale.setScalar(sBear);
    bear.userData.mat.emissiveIntensity = lerp(0.15, 0.55, rebound);

    // Prohibition ring snaps in and pulses
    const slashReveal = smoothstep(1.2, 2.6, t);
    prohibGroup.rotation.y = Math.sin(t * 0.6) * 0.28;
    prohibSlash.scale.set(Math.max(0.01, slashReveal), 1, 1);
    redMat.emissiveIntensity = 1.4 + Math.sin(t * 4.5) * 0.6 + rebound * 0.8;

    // Dual process orbits spin faster during dual phase
    const dualActive = smoothstep(tDual - 1.5, tDual + 1.5, t);
    goldOrbit.rotation.z = t * 0.7;
    goldOrbit.scale.setScalar(lerp(0.65, 1.0, dualActive));
    monitorOrbit.rotation.z = -t * 1.35;
    monitorOrbit.scale.setScalar(lerp(0.65, 1.0, dualActive));

    // Periodic bell rings after tWegner
    const bellCycle = (t - tWegner) % 3.2;
    if (t >= tWegner && bellCycle >= 0 && bellCycle < 1.1) {
      const k = bellCycle / 1.1;
      bell.userData.btn.position.y = 0.43 - Math.sin(k * Math.PI) * 0.04;
      bell.rotation.z = Math.sin(k * Math.PI * 8) * 0.04 * (1 - k);
      shockRing.scale.setScalar(1 + k * 4.2);
      shockMat.opacity = (1 - k) * 0.85;
    } else {
      bell.userData.btn.position.y = 0.43;
      bell.rotation.z = 0;
      shockMat.opacity = 0;
    }

    crimsonLight.intensity = 16 + Math.sin(t * 3.8) * 6 + rebound * 10;
    renderer.render(scene, camera);
  };
}
