import * as THREE from "./three.module.min.js";

function clamp01(v) {
  return Math.max(0, Math.min(1, v));
}

function smoothstep(edge0, edge1, x) {
  const t = clamp01((x - edge0) / Math.max(1e-5, edge1 - edge0));
  return t * t * (3 - 2 * t);
}

function easeInOutCubic(x) {
  const t = clamp01(x);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function buildStudioEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color("#0b0d12");

  const warmStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(11, 3.5),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.8, 2.2, 1.4), side: THREE.DoubleSide }),
  );
  warmStrip.position.set(-5, 6.5, 5);
  warmStrip.lookAt(0, 0, 0);
  envScene.add(warmStrip);

  const coolRim = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 3.5),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.9, 1.5, 2.5), side: THREE.DoubleSide }),
  );
  coolRim.position.set(5.5, 4.5, -5.5);
  coolRim.lookAt(0, 0, 0);
  envScene.add(coolRim);

  const overhead = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 10),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(1.1, 1.15, 1.22), side: THREE.DoubleSide }),
  );
  overhead.position.set(0, 9, 0);
  overhead.rotation.x = Math.PI / 2;
  envScene.add(overhead);

  const rt = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return rt.texture;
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
  renderer.setClearColor("#0a0c10");
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stageEl.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0a0c10");
  scene.fog = new THREE.FogExp2("#0a0c10", 0.048);
  scene.environment = buildStudioEnvironment(renderer);
  scene.environmentIntensity = 0.72;

  const camera = new THREE.PerspectiveCamera(34, W / H, 0.1, 100);
  camera.setViewOffset(W, H, 0, 185, W, H);

  scene.add(new THREE.HemisphereLight("#dce6f5", "#141821", 0.65));

  const keyLight = new THREE.DirectionalLight("#fff1d6", 2.4);
  keyLight.position.set(-4.5, 7.5, 5.5);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.bias = -0.0004;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight("#7dd3fc", 1.65);
  rimLight.position.set(5.5, 4.0, -5.0);
  scene.add(rimLight);

  const coreGlow = new THREE.PointLight("#e09f3e", 0.0, 6.0, 1.5);
  coreGlow.position.set(0, 0.25, 0);
  scene.add(coreGlow);

  const dangerLampGlow = new THREE.PointLight("#ef4444", 3.5, 4.0, 1.6);
  scene.add(dangerLampGlow);

  // Subtle dark studio shadow floor
  const shadowFloor = new THREE.Mesh(
    new THREE.CylinderGeometry(7, 7, 0.08, 48),
    new THREE.MeshStandardMaterial({ color: "#11151d", roughness: 0.72, metalness: 0.18 }),
  );
  shadowFloor.position.set(0, -1.65, 0);
  shadowFloor.receiveShadow = true;
  scene.add(shadowFloor);

  // Materials (PBR machined steel, chrome, bakelite, brass, red jewel glass)
  const brushedSteel = new THREE.MeshStandardMaterial({ color: "#9ba3b0", metalness: 0.85, roughness: 0.36 });
  const darkChassisMat = new THREE.MeshStandardMaterial({ color: "#1f242d", metalness: 0.55, roughness: 0.48 });
  const chromeMat = new THREE.MeshStandardMaterial({ color: "#e5e7eb", metalness: 0.94, roughness: 0.2 });
  const brassMat = new THREE.MeshStandardMaterial({ color: "#e09f3e", metalness: 0.85, roughness: 0.3 });
  const meterFaceMat = new THREE.MeshStandardMaterial({ color: "#ece6d6", roughness: 0.75, metalness: 0.05 });

  const machineRoot = new THREE.Group();
  scene.add(machineRoot);

  // === LAYER 0 (Bottom): Heavy Base Enclosure & Rubber Feet ===
  const layerBase = new THREE.Group();
  machineRoot.add(layerBase);

  const baseTray = new THREE.Mesh(new THREE.BoxGeometry(4.5, 0.42, 2.55), darkChassisMat);
  baseTray.castShadow = true;
  baseTray.receiveShadow = true;
  layerBase.add(baseTray);

  for (const [fx, fz] of [
    [-2.0, -1.05],
    [2.0, -1.05],
    [-2.0, 1.05],
    [2.0, 1.05],
  ]) {
    const foot = new THREE.Mesh(
      new THREE.CylinderGeometry(0.16, 0.18, 0.14, 20),
      new THREE.MeshStandardMaterial({ color: "#0f1115", roughness: 0.85 }),
    );
    foot.position.set(fx, -0.26, fz);
    layerBase.add(foot);
  }

  // === LAYER 1 (Interior Core): Empty Fake Chassis — ZERO High-Voltage Transformer, only small relay buzzer ===
  const layerCore = new THREE.Group();
  machineRoot.add(layerCore);

  const innerFrame = new THREE.Mesh(new THREE.BoxGeometry(4.26, 0.55, 2.3), darkChassisMat);
  innerFrame.position.set(0, 0.32, 0);
  layerCore.add(innerFrame);

  // Hollow recessed cavity inside innerFrame
  const cavity = new THREE.Mesh(
    new THREE.BoxGeometry(3.95, 0.42, 2.0),
    new THREE.MeshStandardMaterial({ color: "#0d1016", roughness: 0.9 }),
  );
  cavity.position.set(0, 0.42, 0);
  layerCore.add(cavity);

  // Wireframe ghost box showing WHERE a real 450V transformer should be (empty!)
  const ghostGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(1.75, 0.52, 1.25));
  const ghostTransformer = new THREE.LineSegments(
    ghostGeo,
    new THREE.LineBasicMaterial({ color: "#ef4444", transparent: true, opacity: 0.85 }),
  );
  ghostTransformer.position.set(-0.85, 0.55, 0);
  layerCore.add(ghostTransformer);

  // Tiny harmless 12V buzzer/relay PCB on the right side ("circuito falso")
  const pcbBoard = new THREE.Mesh(
    new THREE.BoxGeometry(1.25, 0.06, 1.15),
    new THREE.MeshStandardMaterial({ color: "#14532d", roughness: 0.5, metalness: 0.2 }),
  );
  pcbBoard.position.set(1.15, 0.42, 0);
  layerCore.add(pcbBoard);

  for (let c = 0; c < 3; c += 1) {
    const relay = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.22, 0.28), brassMat);
    relay.position.set(0.85 + c * 0.32, 0.56, -0.18 + (c % 2) * 0.32);
    layerCore.add(relay);
  }

  // === LAYER 2 (Switch Deck): Brushed Steel Faceplate + 30 Articulated 3D Chrome Toggle Switches ===
  const layerDeck = new THREE.Group();
  machineRoot.add(layerDeck);

  const deckPlate = new THREE.Mesh(new THREE.BoxGeometry(4.42, 0.12, 2.46), brushedSteel);
  deckPlate.position.set(0, 0.66, 0);
  deckPlate.castShadow = true;
  deckPlate.receiveShadow = true;
  layerDeck.add(deckPlate);

  // 4 corner machined hex screws
  for (const [sx, sz] of [
    [-2.06, -1.08],
    [2.06, -1.08],
    [-2.06, 1.08],
    [2.06, 1.08],
  ]) {
    const screw = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.05, 6), chromeMat);
    screw.position.set(sx, 0.74, sz);
    layerDeck.add(screw);
  }

  // 30 Toggle Switches in 2 rows of 15 (15V -> 450V)
  const toggles = [];
  for (let row = 0; row < 2; row += 1) {
    for (let col = 0; col < 15; col += 1) {
      const idx = row * 15 + col;
      const x = -1.89 + col * 0.27;
      const z = row === 0 ? 0.25 : 0.82;

      const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.078, 0.06, 12), chromeMat);
      collar.position.set(x, 0.75, z);
      layerDeck.add(collar);

      const ledMat = new THREE.MeshStandardMaterial({
        color: "#27272a",
        emissive: "#000000",
        emissiveIntensity: 0,
        roughness: 0.3,
      });
      const ledDot = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.036, 0.03, 12), ledMat);
      ledDot.position.set(x, 0.735, z - 0.14);
      layerDeck.add(ledDot);

      const pivot = new THREE.Group();
      pivot.position.set(x, 0.77, z);
      const bat = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.018, 0.26, 14), chromeMat);
      bat.position.set(0, 0.12, 0);
      bat.castShadow = true;
      pivot.add(bat);
      const tip = new THREE.Mesh(new THREE.SphereGeometry(0.034, 14, 14), chromeMat);
      tip.position.set(0, 0.25, 0);
      pivot.add(tip);

      pivot.rotation.x = -0.45; // UP position initially
      layerDeck.add(pivot);
      toggles.push({ idx, pivot, ledMat });
    }
  }

  // === LAYER 3 (Top Instrument Hood): Analog Voltmeter + Dial Knob + Glowing Red 450V Jewel Lamp ===
  const layerTop = new THREE.Group();
  machineRoot.add(layerTop);

  const meterHousing = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.56, 0.85), brushedSteel);
  meterHousing.position.set(0, 1.0, -0.68);
  meterHousing.castShadow = true;
  layerTop.add(meterHousing);

  const meterWindow = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.38, 0.05), meterFaceMat);
  meterWindow.position.set(-0.95, 1.02, -0.24);
  layerTop.add(meterWindow);

  // Analog needle inside voltmeter
  const needlePivot = new THREE.Group();
  needlePivot.position.set(-0.95, 0.88, -0.2);
  const needle = new THREE.Mesh(
    new THREE.BoxGeometry(0.022, 0.28, 0.02),
    new THREE.MeshStandardMaterial({ color: "#dc2626", roughness: 0.4 }),
  );
  needle.position.set(0, 0.13, 0);
  needlePivot.add(needle);
  needlePivot.rotation.z = 0.72; // Starts on left (0V/15V)
  layerTop.add(needlePivot);

  // Knurled Aluminum Rotary Dial
  const dialKnob = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.26, 0.2, 32), chromeMat);
  dialKnob.rotation.x = Math.PI / 2;
  dialKnob.position.set(0.45, 1.01, -0.18);
  dialKnob.castShadow = true;
  layerTop.add(dialKnob);

  // Glowing Red 450V Jewel Pilot Lamp
  const jewelMat = new THREE.MeshStandardMaterial({
    color: "#ef4444",
    emissive: "#ef4444",
    emissiveIntensity: 2.2,
    roughness: 0.18,
    metalness: 0.1,
  });
  const jewelLamp = new THREE.Mesh(new THREE.SphereGeometry(0.14, 24, 24), jewelMat);
  jewelLamp.position.set(1.52, 1.02, -0.24);
  layerTop.add(jewelLamp);

  const eye = new THREE.Vector3();
  const target = new THREE.Vector3();

  function renderAt(t) {
    const tSweep = beats.sweepStart;
    const tExplode = beats.explodeStart;
    const tClose = beats.closeStart;

    // 1. Toggle switch +15V wave progression
    const waveProg = clamp01((t - (tSweep - 0.3)) / Math.max(2.0, tExplode - tSweep - 0.6));
    for (const sw of toggles) {
      const flip = easeInOutCubic(clamp01((waveProg * 31 - sw.idx) / 1.6));
      // Snap from -0.45 rad (up) to +0.48 rad (down toward user)
      sw.pivot.rotation.x = lerp(-0.45, 0.48, flip);

      const isHigh = sw.idx >= 20;
      const isMid = sw.idx >= 10 && sw.idx < 20;
      const c = isHigh
        ? new THREE.Color("#ef4444")
        : isMid
          ? new THREE.Color("#f59e0b")
          : new THREE.Color("#eab308");
      sw.ledMat.color.copy(c).multiplyScalar(0.3 + 0.7 * flip);
      sw.ledMat.emissive.copy(c);
      sw.ledMat.emissiveIntensity = flip * (isHigh ? 2.8 : 1.5);
    }

    // Voltmeter needle sweeps from left (+0.72) to extreme danger right (-0.72)
    needlePivot.rotation.z = lerp(0.72, -0.72, waveProg);
    dialKnob.rotation.z = -waveProg * Math.PI * 1.4;

    // 2. Vertical 3D Exploded Teardown Factor (0 -> 1 -> 0)
    const openAmt = easeInOutCubic(smoothstep(tExplode, tExplode + 1.6, t));
    const closeAmt = easeInOutCubic(smoothstep(tClose, tClose + 1.15, t));
    const explode = Math.max(0, openAmt - closeAmt);

    // Subtle millimetric hover while exploded
    const hover = explode * 0.04 * Math.sin(t * 2.6);

    layerBase.position.y = lerp(0, -1.05, explode);
    layerCore.position.y = lerp(0, -0.15, explode) + hover * 0.5;
    layerDeck.position.y = lerp(0, 0.92, explode) + hover;
    layerTop.position.y = lerp(0, 1.88, explode) + hover * 1.3;

    coreGlow.intensity = explode * 6.5;
    const pulse = 0.65 + 0.35 * Math.sin(t * 7.0);
    jewelMat.emissiveIntensity = 1.4 + 2.4 * waveProg * pulse;
    dangerLampGlow.position.set(1.52, 1.02 + layerTop.position.y, -0.05);
    dangerLampGlow.intensity = 2.0 + 4.5 * waveProg * pulse;

    // 3. 4-Stage Deterministic Camera Choreography
    if (t < tSweep) {
      // Macro orbit on right side (jewel lamp + dial + switches)
      const u = smoothstep(0, tSweep, t);
      eye.set(lerp(2.7, -2.5, u), lerp(2.25, 1.85, u), lerp(3.4, 3.3, u));
      target.set(lerp(0.85, -1.35, u), lerp(0.88, 0.78, u), lerp(-0.1, 0.35, u));
    } else if (t < tExplode) {
      // Grazing dolly sweep left -> right following the 30 switches flipping +15V!
      const u = smoothstep(tSweep, tExplode, t);
      eye.set(lerp(-2.5, 2.65, u), lerp(1.85, 2.15, u), lerp(3.3, 3.95, u));
      target.set(lerp(-1.35, 1.15, u), lerp(0.78, 0.82, u), lerp(0.35, 0.25, u));
    } else if (t < tClose) {
      // Pull back & orbit around the 4 floating exploded 3D layers!
      const u = smoothstep(tExplode, tClose, t);
      const ang = lerp(0.52, -0.48, u);
      const dist = 7.35;
      eye.set(Math.sin(ang) * dist, lerp(2.5, 2.05, u), Math.cos(ang) * dist);
      target.set(0.0, 0.48, 0.0);
    } else {
      // Snap shut & hero studio packshot hold
      const u = smoothstep(tClose, beats.duration, t);
      eye.set(lerp(-3.3, 0.0, u), lerp(2.05, 3.05, u), lerp(6.5, 6.2, u));
      target.set(0.0, 0.65, 0.05);
    }

    camera.position.copy(eye);
    camera.lookAt(target);
    renderer.render(scene, camera);
  }

  return renderAt;
}
