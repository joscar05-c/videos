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
  envScene.background = new THREE.Color("#090b0f");

  const strip1 = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.9, 1.2), side: THREE.DoubleSide }),
  );
  strip1.position.set(-6, 7, 5);
  strip1.lookAt(0, 0, 0);
  envScene.add(strip1);

  const strip2 = new THREE.Mesh(
    new THREE.PlaneGeometry(9, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.8, 1.35, 2.1), side: THREE.DoubleSide }),
  );
  strip2.position.set(7, 5, -6);
  strip2.lookAt(0, 0, 0);
  envScene.add(strip2);

  const topFill = new THREE.Mesh(
    new THREE.PlaneGeometry(12, 12),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.9, 0.95, 1.05), side: THREE.DoubleSide }),
  );
  topFill.position.set(0, 10, 0);
  topFill.rotation.x = Math.PI / 2;
  envScene.add(topFill);

  const rt = pmrem.fromScene(envScene, 0.04);
  pmrem.dispose();
  return rt.texture;
}

function makeHumanPawn(coatColor, headColor = "#d8cfc2", scale = 1.0, seated = false) {
  const g = new THREE.Group();
  const bodyMat = new THREE.MeshStandardMaterial({ color: coatColor, roughness: 0.65, metalness: 0.08 });
  const skinMat = new THREE.MeshStandardMaterial({ color: headColor, roughness: 0.72, metalness: 0.04 });

  if (seated) {
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.21, 0.42, 8, 16), bodyMat);
    torso.position.set(0, 0.78, 0);
    torso.rotation.x = 0.16;
    torso.castShadow = true;
    g.add(torso);

    const thighs = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.16, 0.44), bodyMat);
    thighs.position.set(0, 0.48, 0.14);
    thighs.castShadow = true;
    g.add(thighs);

    const calves = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.44, 0.16), bodyMat);
    calves.position.set(0, 0.24, 0.32);
    calves.castShadow = true;
    g.add(calves);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.165, 24, 24), skinMat);
    head.position.set(0, 1.2, 0.08);
    head.castShadow = true;
    g.add(head);
  } else {
    const legs = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.12, 0.75, 20), bodyMat);
    legs.position.set(0, 0.38, 0);
    legs.castShadow = true;
    g.add(legs);

    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.17, 0.72, 24), bodyMat);
    torso.position.set(0, 1.05, 0);
    torso.castShadow = true;
    g.add(torso);

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.17, 24, 24), skinMat);
    head.position.set(0, 1.58, 0);
    head.castShadow = true;
    g.add(head);
  }

  g.scale.setScalar(scale);
  return g;
}

export function createScene3D(stageEl, beats) {
  const W = 1080;
  const H = 1920;

  const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: false,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H);
  renderer.setClearColor("#090b0f");
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stageEl.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#090b0f");
  scene.fog = new THREE.FogExp2("#090b0f", 0.042);
  scene.environment = buildStudioEnvironment(renderer);
  scene.environmentIntensity = 0.55;

  const camera = new THREE.PerspectiveCamera(36, W / H, 0.1, 100);
  // Shift optical center upward so 3D maquette sits cleanly above lower captions (y ~ 680px)
  camera.setViewOffset(W, H, 0, 185, W, H);

  // Studio + Room Lighting
  const hemi = new THREE.HemisphereLight("#dbe4f0", "#181c24", 0.55);
  scene.add(hemi);

  const keyLight = new THREE.DirectionalLight("#fff1d6", 1.85);
  keyLight.position.set(-5.5, 9.5, 6.5);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.near = 1;
  keyLight.shadow.camera.far = 26;
  keyLight.shadow.camera.left = -7;
  keyLight.shadow.camera.right = 7;
  keyLight.shadow.camera.top = 7;
  keyLight.shadow.camera.bottom = -7;
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  // Room A tungsten lamp
  const roomALight = new THREE.PointLight("#e09f3e", 4.2, 9.0, 1.7);
  roomALight.position.set(-2.2, 2.6, 0.2);
  scene.add(roomALight);

  // Room B fake danger red pulse light (active before wall reveal)
  const fakePainLight = new THREE.PointLight("#ef4444", 7.0, 8.5, 1.6);
  fakePainLight.position.set(2.1, 2.2, 0.1);
  scene.add(fakePainLight);

  // Room B forensic cold white reveal spotlight (turns on as camera crosses wall)
  const truthSpot = new THREE.SpotLight("#e0f2fe", 0.0, 12.0, Math.PI / 4.2, 0.45, 1.4);
  truthSpot.position.set(2.1, 4.6, 0.2);
  truthSpot.target.position.set(2.0, 0.4, 0.0);
  truthSpot.castShadow = true;
  scene.add(truthSpot);
  scene.add(truthSpot.target);

  // Back observation booth amber light for Experimenter
  const boothLight = new THREE.PointLight("#f59e0b", 1.5, 7.0, 1.6);
  boothLight.position.set(-1.6, 2.6, -2.5);
  scene.add(boothLight);

  // Architectural Plinth & Cutaway Maquette
  const maquette = new THREE.Group();
  scene.add(maquette);

  const plinthMat = new THREE.MeshStandardMaterial({ color: "#12161e", roughness: 0.5, metalness: 0.25 });
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(9.6, 0.45, 6.8), plinthMat);
  plinth.position.set(0, -0.225, -0.2);
  plinth.receiveShadow = true;
  maquette.add(plinth);

  const floorMatA = new THREE.MeshStandardMaterial({ color: "#1d222b", roughness: 0.82, metalness: 0.08 });
  const floorA = new THREE.Mesh(new THREE.BoxGeometry(4.35, 0.08, 5.8), floorMatA);
  floorA.position.set(-2.22, 0.04, -0.2);
  floorA.receiveShadow = true;
  maquette.add(floorA);

  const floorMatB = new THREE.MeshStandardMaterial({ color: "#222730", roughness: 0.82, metalness: 0.08 });
  const floorB = new THREE.Mesh(new THREE.BoxGeometry(4.35, 0.08, 5.8), floorMatB);
  floorB.position.set(2.22, 0.04, -0.2);
  floorB.receiveShadow = true;
  maquette.add(floorB);

  // Architectural Matte White-Concrete Cutaway Walls
  const wallMat = new THREE.MeshStandardMaterial({ color: "#dfd9c8", roughness: 0.88, metalness: 0.02 });
  const darkTrimMat = new THREE.MeshStandardMaterial({ color: "#2c3340", roughness: 0.6, metalness: 0.2 });

  // Central Dividing Wall ("EL MURO")
  const centerWall = new THREE.Mesh(new THREE.BoxGeometry(0.22, 2.35, 5.8), wallMat);
  centerWall.position.set(0, 1.175, -0.2);
  centerWall.castShadow = true;
  centerWall.receiveShadow = true;
  maquette.add(centerWall);

  const centerCap = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.06, 5.84), darkTrimMat);
  centerCap.position.set(0, 2.36, -0.2);
  maquette.add(centerCap);

  // Back Wall + Observation Window into Researcher Booth
  const backWallLeft = new THREE.Mesh(new THREE.BoxGeometry(4.4, 2.35, 0.18), wallMat);
  backWallLeft.position.set(-2.2, 1.175, -1.75);
  backWallLeft.castShadow = true;
  backWallLeft.receiveShadow = true;
  maquette.add(backWallLeft);

  // Glass window frame in Room A back wall
  const glassPane = new THREE.Mesh(
    new THREE.BoxGeometry(2.4, 1.15, 0.04),
    new THREE.MeshStandardMaterial({
      color: "#93c5fd",
      roughness: 0.15,
      metalness: 0.5,
      transparent: true,
      opacity: 0.28,
    }),
  );
  glassPane.position.set(-1.8, 1.45, -1.64);
  maquette.add(glassPane);

  const backWallRight = new THREE.Mesh(new THREE.BoxGeometry(4.4, 2.35, 0.18), wallMat);
  backWallRight.position.set(2.2, 1.175, -3.0);
  backWallRight.castShadow = true;
  backWallRight.receiveShadow = true;
  maquette.add(backWallRight);

  // Outer low cutaway walls so camera looks cleanly inside
  const leftLowWall = new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.05, 5.8), wallMat);
  leftLowWall.position.set(-4.35, 0.525, -0.2);
  leftLowWall.castShadow = true;
  leftLowWall.receiveShadow = true;
  maquette.add(leftLowWall);

  const rightLowWall = new THREE.Mesh(new THREE.BoxGeometry(0.18, 1.05, 5.8), wallMat);
  rightLowWall.position.set(4.35, 0.525, -0.2);
  rightLowWall.castShadow = true;
  rightLowWall.receiveShadow = true;
  maquette.add(rightLowWall);

  // === ROOM A: Desk + 30-Switch Shock Console + Volunteer + Researcher ===
  const woodMat = new THREE.MeshStandardMaterial({ color: "#523a28", roughness: 0.72, metalness: 0.05 });
  const desk = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.08, 1.05), woodMat);
  desk.position.set(-2.15, 0.78, 0.15);
  desk.castShadow = true;
  desk.receiveShadow = true;
  maquette.add(desk);

  for (const [dx, dz] of [
    [-0.95, -0.42],
    [0.95, -0.42],
    [-0.95, 0.42],
    [0.95, 0.42],
  ]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.74, 0.08), darkTrimMat);
    leg.position.set(-2.15 + dx, 0.39, 0.15 + dz);
    leg.castShadow = true;
    maquette.add(leg);
  }

  // Shock Console on Desk
  const steelMat = new THREE.MeshStandardMaterial({ color: "#8e96a4", roughness: 0.36, metalness: 0.82 });
  const consoleBox = new THREE.Mesh(new THREE.BoxGeometry(1.55, 0.34, 0.52), steelMat);
  consoleBox.position.set(-2.15, 0.98, -0.02);
  consoleBox.rotation.x = 0.22;
  consoleBox.castShadow = true;
  maquette.add(consoleBox);

  // 15 visible LED switch banks representing 15V..450V
  const switchLeds = [];
  for (let i = 0; i < 15; i += 1) {
    const ledMat = new THREE.MeshStandardMaterial({
      color: "#2a303b",
      emissive: "#000000",
      emissiveIntensity: 0,
      roughness: 0.35,
    });
    const led = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.065, 0.065), ledMat);
    led.position.set(-2.82 + i * 0.095, 1.12, 0.12);
    maquette.add(led);
    switchLeds.push(ledMat);
  }

  // Volunteer seated in front of console
  const volunteerChair = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.44, 0.5), woodMat);
  volunteerChair.position.set(-2.15, 0.26, 0.95);
  volunteerChair.castShadow = true;
  maquette.add(volunteerChair);

  const volunteer = makeHumanPawn("#4b5563", "#dfd5c7", 1.0, true);
  volunteer.position.set(-2.15, 0.06, 0.98);
  volunteer.rotation.y = Math.PI;
  maquette.add(volunteer);

  // Experimenter in white coat behind glass in back booth
  const experimenter = makeHumanPawn("#f1f5f9", "#dfd5c7", 1.06, false);
  experimenter.position.set(-1.75, 0.08, -2.35);
  maquette.add(experimenter);

  // === ROOM B: Empty Electric Chair + Unplugged Cable + Spinning Reel-to-Reel Tape Deck ===
  const chairGroup = new THREE.Group();
  chairGroup.position.set(2.15, 0.08, -0.35);
  maquette.add(chairGroup);

  const seat = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.1, 0.72), woodMat);
  seat.position.set(0, 0.46, 0);
  seat.castShadow = true;
  chairGroup.add(seat);

  const backrest = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.98, 0.1), woodMat);
  backrest.position.set(0, 0.96, -0.32);
  backrest.castShadow = true;
  chairGroup.add(backrest);

  for (const sx of [-0.32, 0.32]) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.08, 0.68), woodMat);
    arm.position.set(sx, 0.72, 0.02);
    arm.castShadow = true;
    chairGroup.add(arm);

    // Open leather wrist straps (empty!)
    const strap = new THREE.Mesh(
      new THREE.TorusGeometry(0.085, 0.02, 10, 24),
      new THREE.MeshStandardMaterial({ color: "#b45309", roughness: 0.6 }),
    );
    strap.position.set(sx, 0.79, 0.18);
    strap.rotation.x = Math.PI / 2;
    chairGroup.add(strap);

    for (const sz of [-0.28, 0.28]) {
      const cLeg = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.46, 0.09), woodMat);
      cLeg.position.set(sx, 0.23, sz);
      cLeg.castShadow = true;
      chairGroup.add(cLeg);
    }
  }

  // Unplugged Cable curving on the floor of Room B with disconnected brass prongs!
  const cableCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(1.85, 0.52, -0.35),
    new THREE.Vector3(1.55, 0.11, -0.1),
    new THREE.Vector3(1.25, 0.11, 0.48),
    new THREE.Vector3(1.62, 0.11, 0.92),
    new THREE.Vector3(1.38, 0.12, 1.28),
  ]);
  const cableMesh = new THREE.Mesh(
    new THREE.TubeGeometry(cableCurve, 48, 0.032, 12, false),
    new THREE.MeshStandardMaterial({ color: "#111317", roughness: 0.45 }),
  );
  cableMesh.castShadow = true;
  maquette.add(cableMesh);

  const plugBody = new THREE.Mesh(
    new THREE.BoxGeometry(0.14, 0.09, 0.18),
    new THREE.MeshStandardMaterial({ color: "#ef4444", roughness: 0.4 }),
  );
  plugBody.position.set(1.36, 0.13, 1.35);
  plugBody.rotation.y = -0.5;
  plugBody.castShadow = true;
  maquette.add(plugBody);

  const brassMat = new THREE.MeshStandardMaterial({ color: "#fbbf24", metalness: 0.9, roughness: 0.25 });
  for (const px of [-0.035, 0.035]) {
    const prong = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.018, 0.09), brassMat);
    prong.position.set(1.33 + px, 0.13, 1.45);
    prong.rotation.y = -0.5;
    maquette.add(prong);
  }

  // Reel-to-Reel Tape Recorder on Cart next to Wall Speaker
  const cart = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.72, 0.68), darkTrimMat);
  cart.position.set(0.75, 0.44, -1.35);
  cart.castShadow = true;
  maquette.add(cart);

  const tapeDeck = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.56, 0.42), steelMat);
  tapeDeck.position.set(0.75, 1.08, -1.35);
  tapeDeck.rotation.y = 0.35;
  tapeDeck.castShadow = true;
  maquette.add(tapeDeck);

  function makeTapeReel() {
    const rg = new THREE.Group();
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.03, 32), steelMat);
    disc.rotation.x = Math.PI / 2;
    rg.add(disc);
    const hub = new THREE.Mesh(
      new THREE.CylinderGeometry(0.06, 0.06, 0.042, 20),
      new THREE.MeshStandardMaterial({ color: "#18181b", roughness: 0.5 }),
    );
    hub.rotation.x = Math.PI / 2;
    rg.add(hub);
    for (let k = 0; k < 3; k += 1) {
      const spoke = new THREE.Mesh(
        new THREE.BoxGeometry(0.035, 0.15, 0.044),
        new THREE.MeshStandardMaterial({ color: "#e09f3e", metalness: 0.6, roughness: 0.35 }),
      );
      spoke.rotation.z = (k * Math.PI * 2) / 3;
      spoke.position.set(Math.cos(spoke.rotation.z) * 0.08, Math.sin(spoke.rotation.z) * 0.08, 0);
      rg.add(spoke);
    }
    return rg;
  }

  const reelLeft = makeTapeReel();
  reelLeft.position.set(0.61, 1.2, -1.11);
  reelLeft.rotation.y = 0.35;
  maquette.add(reelLeft);

  const reelRight = makeTapeReel();
  reelRight.position.set(0.97, 1.2, -1.24);
  reelRight.rotation.y = 0.35;
  maquette.add(reelRight);

  // Volumetric Forensic Cone Mesh in Room B (fades in with truthSpot)
  const coneMat = new THREE.MeshBasicMaterial({
    color: "#bae6fd",
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const lightCone = new THREE.Mesh(new THREE.ConeGeometry(1.85, 4.2, 32, 1, true), coneMat);
  lightCone.position.set(2.05, 2.2, -0.2);
  maquette.add(lightCone);

  const eye = new THREE.Vector3();
  const target = new THREE.Vector3();

  function renderAt(t) {
    const tCross0 = beats.wallCrossStart;
    const tCross1 = beats.wallCrossEnd;
    const tOrders = beats.ordersStart;

    // Switch escalation wave across the 15 LED banks during Act 1
    const switchProgress = clamp01((t - 2.2) / Math.max(2.0, tCross0 - 3.2));
    for (let i = 0; i < switchLeds.length; i += 1) {
      const lit = smoothstep(i / 15, (i + 1.2) / 15, switchProgress);
      const isDanger = i >= 10;
      const col = isDanger ? new THREE.Color("#ef4444") : new THREE.Color("#e09f3e");
      switchLeds[i].color.copy(col).multiplyScalar(0.35 + 0.65 * lit);
      switchLeds[i].emissive.copy(col);
      switchLeds[i].emissiveIntensity = lit * (isDanger ? 2.4 : 1.4);
    }

    // Subtle tense lean of volunteer in Room A
    volunteer.rotation.x = -0.06 * Math.sin(t * 2.2) * (1 - smoothstep(tCross0, tCross1, t));

    // Spinning magnetic tape reels in Room B
    reelLeft.rotation.z = -t * 3.4;
    reelRight.rotation.z = -t * 3.4 + 0.8;

    // Lighting transition when crossing the wall!
    const revealMix = smoothstep(tCross0 + 0.4, tCross1 - 0.3, t);
    const pulse = 0.5 + 0.5 * Math.sin(t * 9.5);
    fakePainLight.intensity = (1 - revealMix) * (2.5 + 6.5 * pulse * smoothstep(3.0, 8.0, t));
    truthSpot.intensity = revealMix * 13.5;
    coneMat.opacity = revealMix * 0.085;

    const ordersMix = smoothstep(tOrders - 0.4, tOrders + 1.2, t);
    boothLight.intensity = 1.4 + ordersMix * 6.5;

    // 3-Act Deterministic Camera Path
    if (t < tCross0) {
      const u = smoothstep(0, tCross0, t);
      eye.set(lerp(-5.4, -2.5, u), lerp(5.1, 2.55, u), lerp(6.8, 3.9, u));
      target.set(lerp(-0.9, -1.85, u), lerp(0.85, 0.95, u), lerp(-0.2, -0.05, u));
    } else if (t < tOrders) {
      const w = smoothstep(tCross0, tCross1, t);
      const drift = clamp01((t - tCross1) / Math.max(0.5, tOrders - tCross1));
      eye.set(
        lerp(-2.5, 2.35, w) - drift * 0.35,
        lerp(2.55, 2.35, w) + Math.sin(w * Math.PI) * 0.85 - drift * 0.25,
        lerp(3.9, 3.65, w) - drift * 0.45,
      );
      target.set(
        lerp(-1.85, 1.55, w) - drift * 0.2,
        lerp(0.95, 0.72, w),
        lerp(-0.05, -0.55, w),
      );
    } else {
      const q = smoothstep(tOrders, beats.duration, t);
      eye.set(lerp(2.0, -0.35, q), lerp(2.1, 5.4, q), lerp(3.2, 7.4, q));
      target.set(lerp(1.35, -0.45, q), lerp(0.72, 1.15, q), lerp(-0.55, -1.0, q));
    }

    camera.position.copy(eye);
    camera.lookAt(target);
    renderer.render(scene, camera);
  }

  return renderAt;
}
