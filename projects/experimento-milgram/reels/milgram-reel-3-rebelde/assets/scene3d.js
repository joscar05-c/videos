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
    new THREE.PlaneGeometry(12, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.1, 1.45), side: THREE.DoubleSide }),
  );
  warmStrip.position.set(-5.5, 7, 5.5);
  warmStrip.lookAt(0, 0, 0);
  envScene.add(warmStrip);

  const coolStrip = new THREE.Mesh(
    new THREE.PlaneGeometry(11, 4),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.85, 1.7, 2.4), side: THREE.DoubleSide }),
  );
  coolStrip.position.set(5.5, 5.5, -5.5);
  coolStrip.lookAt(0, 0, 0);
  envScene.add(coolStrip);

  const overhead = new THREE.Mesh(
    new THREE.PlaneGeometry(12, 12),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(1.1, 1.16, 1.25), side: THREE.DoubleSide }),
  );
  overhead.position.set(0, 9.5, 0);
  overhead.rotation.x = Math.PI / 2;
  envScene.add(overhead);

  const rt = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return rt.texture;
}

function createSculptedFigure(sharedGeo, bodyMat, ringMat) {
  const group = new THREE.Group();

  const pedestal = new THREE.Mesh(sharedGeo.pedestal, sharedGeo.pedestalMat);
  pedestal.position.y = 0.035;
  pedestal.receiveShadow = true;
  pedestal.castShadow = true;
  group.add(pedestal);

  const halo = new THREE.Mesh(sharedGeo.halo, ringMat);
  halo.rotation.x = -Math.PI / 2;
  halo.position.y = 0.072;
  group.add(halo);

  const figurePivot = new THREE.Group();
  group.add(figurePivot);

  const legs = new THREE.Mesh(sharedGeo.legs, bodyMat);
  legs.position.y = 0.28;
  legs.castShadow = true;
  legs.receiveShadow = true;
  figurePivot.add(legs);

  const torso = new THREE.Mesh(sharedGeo.torso, bodyMat);
  torso.position.y = 0.62;
  torso.castShadow = true;
  torso.receiveShadow = true;
  figurePivot.add(torso);

  const shoulders = new THREE.Mesh(sharedGeo.shoulders, bodyMat);
  shoulders.position.y = 0.8;
  shoulders.castShadow = true;
  figurePivot.add(shoulders);

  const head = new THREE.Mesh(sharedGeo.head, bodyMat);
  head.position.y = 1.03;
  head.castShadow = true;
  head.receiveShadow = true;
  figurePivot.add(head);

  return { group, figurePivot, halo };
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
  scene.fog = new THREE.FogExp2("#0a0c10", 0.036);
  scene.environment = buildStudioEnvironment(renderer);
  scene.environmentIntensity = 0.72;

  const camera = new THREE.PerspectiveCamera(35, W / H, 0.1, 120);
  camera.setViewOffset(W, H, 0, 185, W, H);

  scene.add(new THREE.HemisphereLight("#dbe7f6", "#121620", 0.68));

  const keyLight = new THREE.DirectionalLight("#fff1d8", 2.35);
  keyLight.position.set(-5.5, 8.8, 6.2);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.near = 1;
  keyLight.shadow.camera.far = 26;
  keyLight.shadow.camera.left = -6.5;
  keyLight.shadow.camera.right = 6.5;
  keyLight.shadow.camera.top = 6.5;
  keyLight.shadow.camera.bottom = -6.5;
  keyLight.shadow.bias = -0.0004;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight("#60a5fa", 1.35);
  rimLight.position.set(6.0, 5.5, -6.5);
  scene.add(rimLight);

  const rebelPointLight = new THREE.PointLight("#10b981", 0, 11, 1.6);
  rebelPointLight.position.set(0, 2.2, -1.6);
  scene.add(rebelPointLight);

  const authorityPointLight = new THREE.PointLight("#ef4444", 1.8, 9, 1.7);
  authorityPointLight.position.set(0, 2.1, -3.5);
  scene.add(authorityPointLight);

  // Architectural plinth & grid
  const world = new THREE.Group();
  scene.add(world);

  const plinthMat = new THREE.MeshStandardMaterial({
    color: "#151922",
    roughness: 0.52,
    metalness: 0.28,
  });
  const plinth = new THREE.Mesh(new THREE.BoxGeometry(7.6, 0.44, 7.6), plinthMat);
  plinth.position.set(0, -0.22, -0.2);
  plinth.receiveShadow = true;
  world.add(plinth);

  const brassTrimMat = new THREE.MeshStandardMaterial({
    color: "#b08948",
    roughness: 0.32,
    metalness: 0.84,
  });
  const plinthTrim = new THREE.Mesh(new THREE.BoxGeometry(7.72, 0.06, 7.72), brassTrimMat);
  plinthTrim.position.set(0, -0.02, -0.2);
  world.add(plinthTrim);

  const gridHelper = new THREE.GridHelper(7.2, 16, "#2c3547", "#1e2533");
  gridHelper.position.set(0, 0.005, -0.2);
  world.add(gridHelper);

  // Authority podium at front (z = -3.25)
  const podiumGroup = new THREE.Group();
  podiumGroup.position.set(0, 0, -3.25);
  world.add(podiumGroup);

  const podiumBase = new THREE.Mesh(
    new THREE.BoxGeometry(3.4, 0.55, 0.9),
    new THREE.MeshStandardMaterial({ color: "#1d2330", roughness: 0.4, metalness: 0.45 }),
  );
  podiumBase.position.y = 0.275;
  podiumBase.castShadow = true;
  podiumBase.receiveShadow = true;
  podiumGroup.add(podiumBase);

  const glassWall = new THREE.Mesh(
    new THREE.BoxGeometry(3.1, 1.35, 0.08),
    new THREE.MeshPhysicalMaterial({
      color: "#93c5fd",
      roughness: 0.14,
      metalness: 0.05,
      transmission: 0.55,
      transparent: true,
      opacity: 0.52,
    }),
  );
  glassWall.position.set(0, 1.22, 0.32);
  podiumGroup.add(glassWall);

  const authorityBarMat = new THREE.MeshStandardMaterial({
    color: "#ef4444",
    emissive: "#dc2626",
    emissiveIntensity: 1.8,
    roughness: 0.25,
  });
  const authorityBar = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.09, 0.12), authorityBarMat);
  authorityBar.position.set(0, 0.6, 0.42);
  podiumGroup.add(authorityBar);

  // Shared figure geometry for crisp 3D silhouettes
  const sharedGeo = {
    pedestal: new THREE.CylinderGeometry(0.24, 0.27, 0.07, 24),
    pedestalMat: new THREE.MeshStandardMaterial({ color: "#222938", roughness: 0.45, metalness: 0.55 }),
    halo: new THREE.RingGeometry(0.24, 0.31, 28),
    legs: new THREE.CylinderGeometry(0.095, 0.115, 0.44, 18),
    torso: new THREE.CylinderGeometry(0.165, 0.11, 0.46, 20),
    shoulders: new THREE.CapsuleGeometry(0.155, 0.12, 8, 16),
    head: new THREE.SphereGeometry(0.135, 22, 18),
  };
  sharedGeo.shoulders.rotateZ(Math.PI / 2);

  // 2 Rebel Confederate Peers standing between authority podium and the 40-pawn grid
  const peers = [];
  const peerX = [-0.72, 0.72];
  const peerBaseZ = -2.05;
  for (let i = 0; i < 2; i++) {
    const mat = new THREE.MeshStandardMaterial({
      color: "#cbd5e1",
      emissive: "#000000",
      emissiveIntensity: 0,
      roughness: 0.34,
      metalness: 0.18,
    });
    const ringMat = new THREE.MeshBasicMaterial({
      color: "#38bdf8",
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.35,
    });
    const fig = createSculptedFigure(sharedGeo, mat, ringMat);
    fig.group.position.set(peerX[i], 0, peerBaseZ);
    fig.group.scale.setScalar(1.08);
    world.add(fig.group);
    peers.push({ ...fig, mat, ringMat, baseX: peerX[i], baseZ: peerBaseZ });
  }

  // Authority figure behind glass
  const authMat = new THREE.MeshStandardMaterial({
    color: "#e2e8f0",
    roughness: 0.38,
    metalness: 0.12,
  });
  const authRingMat = new THREE.MeshBasicMaterial({
    color: "#ef4444",
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.55,
  });
  const authFig = createSculptedFigure(sharedGeo, authMat, authRingMat);
  authFig.group.position.set(0, 0.55, -3.32);
  authFig.group.scale.setScalar(1.12);
  world.add(authFig.group);

  // 40 Subject Pawns in 8 columns x 5 rows
  // 26 obey when alone (indices in complianceSet), 36 rebel with peers (all except 4 stubborn red indices)
  const stubbornRedSet = new Set([3, 12, 23, 34]); // 4 out of 40 remain red (10%), 36 turn emerald (90%)
  const pawns = [];
  const cols = 8;
  const rows = 5;
  const spacingX = 0.78;
  const spacingZ = 0.82;
  const startX = -((cols - 1) * spacingX) / 2;
  const startZ = -1.05;

  // Pick 26 indices across front & middle rows for the 65% solitary obedience wave
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const idx = r * cols + c;
      const x = startX + c * spacingX;
      const z = startZ + r * spacingZ;
      const mat = new THREE.MeshStandardMaterial({
        color: "#94a3b8",
        emissive: "#000000",
        emissiveIntensity: 0,
        roughness: 0.38,
        metalness: 0.22,
      });
      const ringMat = new THREE.MeshBasicMaterial({
        color: "#475569",
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.25,
      });
      const fig = createSculptedFigure(sharedGeo, mat, ringMat);
      fig.group.position.set(x, 0, z);
      world.add(fig.group);

      const distFromPeers = Math.hypot(x, z - (peerBaseZ + 0.45));
      const obeysAlone = idx < 26;
      const rebelsWithPeers = !stubbornRedSet.has(idx);

      pawns.push({
        ...fig,
        idx,
        row: r,
        col: c,
        baseX: x,
        baseZ: z,
        distFromPeers,
        obeysAlone,
        rebelsWithPeers,
        mat,
        ringMat,
      });
    }
  }

  // Expanding emerald shockwave ring on the plinth floor
  const waveRingGeo = new THREE.RingGeometry(0.32, 0.48, 64);
  const waveRingMat = new THREE.MeshBasicMaterial({
    color: "#34d399",
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0,
  });
  const waveRing = new THREE.Mesh(waveRingGeo, waveRingMat);
  waveRing.rotation.x = -Math.PI / 2;
  waveRing.position.set(0, 0.08, peerBaseZ + 0.45);
  world.add(waveRing);

  const colorSlate = new THREE.Color("#8b9bb0");
  const colorAmber = new THREE.Color("#f59e0b");
  const colorCrimson = new THREE.Color("#ef4444");
  const colorEmerald = new THREE.Color("#10b981");
  const colorCyan = new THREE.Color("#e0f2fe");

  const emBlack = new THREE.Color("#000000");
  const emAmber = new THREE.Color("#d97706");
  const emCrimson = new THREE.Color("#dc2626");
  const emEmerald = new THREE.Color("#059669");
  const emCyan = new THREE.Color("#0284c7");

  const tmpColor = new THREE.Color();
  const tmpEmissive = new THREE.Color();

  function renderAt(t) {
    const {
      shockStart = 7.6,
      setupStart = 16.1,
      pairStepStart = 19.3,
      rebelWaveStart = 23.2,
      ctaStart = 27.7,
      duration = 34.6,
    } = beats;

    // Camera choreography across 4 clear beats
    const pShock = easeInOutCubic(smoothstep(shockStart - 0.3, shockStart + 3.2, t));
    const pSetup = easeInOutCubic(smoothstep(setupStart, pairStepStart + 1.0, t));
    const pWave = easeInOutCubic(smoothstep(rebelWaveStart - 0.3, rebelWaveStart + 3.2, t));
    const pCta = easeInOutCubic(smoothstep(ctaStart, duration, t));

    // Beat 1: Low-medium front-left sweep focusing on pawn #0 (<1% prediction)
    let camX = lerp(-2.7, -1.6, smoothstep(0, shockStart, t));
    let camY = lerp(2.55, 2.85, smoothstep(0, shockStart, t));
    let camZ = lerp(4.6, 5.2, smoothstep(0, shockStart, t));
    let lookX = lerp(-1.8, -0.5, smoothstep(0, shockStart, t));
    let lookY = 0.65;
    let lookZ = -0.6;

    // Beat 2: Rise to oblique overview revealing 26/40 crimson pawns (65%)
    camX = lerp(camX, 2.85, pShock);
    camY = lerp(camY, 4.85, pShock);
    camZ = lerp(camZ, 6.45, pShock);
    lookX = lerp(lookX, 0.0, pShock);
    lookY = lerp(lookY, 0.55, pShock);
    lookZ = lerp(lookZ, -0.45, pShock);

    // Beat 3: Push in toward the 2 front confederate peers defying the podium
    camX = lerp(camX, -1.95, pSetup);
    camY = lerp(camY, 2.95, pSetup);
    camZ = lerp(camZ, 4.15, pSetup);
    lookX = lerp(lookX, 0.0, pSetup);
    lookY = lerp(lookY, 0.72, pSetup);
    lookZ = lerp(lookZ, -1.65, pSetup);

    // Beat 4: Pull back & rise as the emerald domino wave flips 36/40 pawns (90%)
    camX = lerp(camX, 0.0, pWave);
    camY = lerp(camY, 5.55, pWave);
    camZ = lerp(camZ, 6.95, pWave);
    lookX = lerp(lookX, 0.0, pWave);
    lookY = lerp(lookY, 0.5, pWave);
    lookZ = lerp(lookZ, -0.35, pWave);

    // Beat 5: Final subtle crane rise for CTA
    camX = lerp(camX, 0.85, pCta);
    camY = lerp(camY, 6.15, pCta);
    camZ = lerp(camZ, 7.35, pCta);

    camera.position.set(camX, camY, camZ);
    camera.lookAt(lookX, lookY, lookZ);

    // Animate 2 front confederate peers
    const peerAppear = smoothstep(setupStart - 0.3, setupStart + 1.2, t);
    const peerDefy = easeInOutCubic(smoothstep(pairStepStart, pairStepStart + 1.6, t));

    for (let i = 0; i < peers.length; i++) {
      const peer = peers[i];
      // Before setupStart, keep peers tucked unobtrusively dark; at setupStart highlight them, at pairStepStart they step back & turn emerald
      const stepBackZ = lerp(peer.baseZ, peer.baseZ + 0.52, peerDefy);
      peer.group.position.set(peer.baseX, 0, stepBackZ);
      peer.figurePivot.rotation.y = lerp(0, Math.PI, peerDefy);
      peer.figurePivot.position.y = Math.sin(peerDefy * Math.PI) * 0.08;

      tmpColor.copy(colorSlate).lerp(colorCyan, peerAppear).lerp(colorEmerald, peerDefy);
      tmpEmissive.copy(emBlack).lerp(emCyan, peerAppear * 0.55).lerp(emEmerald, peerDefy);
      peer.mat.color.copy(tmpColor);
      peer.mat.emissive.copy(tmpEmissive);
      peer.mat.emissiveIntensity = lerp(0.05, 1.35, Math.max(peerAppear * 0.45, peerDefy));

      peer.ringMat.color.copy(peerDefy > 0.2 ? colorEmerald : colorCyan);
      peer.ringMat.opacity = lerp(0.12, 0.92, Math.max(peerAppear * 0.5, peerDefy));
    }

    // Shockwave ring expansion at rebelWaveStart
    const waveProgress = clamp01((t - rebelWaveStart) / 2.6);
    const waveRadius = lerp(0.35, 6.4, easeInOutCubic(waveProgress));
    waveRing.scale.setScalar(waveRadius / 0.4);
    waveRingMat.opacity =
      t >= rebelWaveStart ? Math.sin(clamp01(waveProgress) * Math.PI) * 0.85 : 0;

    rebelPointLight.intensity = lerp(0, 3.2, smoothstep(pairStepStart, rebelWaveStart + 1.5, t));
    authorityPointLight.intensity = lerp(2.2, 0.75, smoothstep(rebelWaveStart, rebelWaveStart + 2.2, t));
    authorityBarMat.emissiveIntensity = lerp(2.0, 0.65, smoothstep(rebelWaveStart, rebelWaveStart + 2.2, t));

    // Animate 40 pawns
    for (let i = 0; i < pawns.length; i++) {
      const p = pawns[i];

      // Phase 1: Psychiatrists' <1% prediction — pawn #0 glows warm amber
      const amberAmt = p.idx === 0 ? 1 - smoothstep(shockStart, shockStart + 0.9, t) : 0;

      // Phase 2: 65% solitary obedience — first 26 pawns ignite crimson in staggered wave
      const redDelay = shockStart + 0.35 + (p.idx / 26) * 3.1;
      const redAmt = p.obeysAlone ? smoothstep(redDelay, redDelay + 0.65, t) : 0;

      // Phase 3: 90% domino rebellion — radial wave from front peers flips 36 pawns to emerald
      const dominoDelay = rebelWaveStart + (p.distFromPeers / 5.4) * 2.15;
      const greenAmt = p.rebelsWithPeers ? smoothstep(dominoDelay, dominoDelay + 0.5, t) : 0;

      tmpColor.copy(colorSlate);
      tmpEmissive.copy(emBlack);
      let emIntensity = 0.04;
      let leanX = 0;
      let zOffset = 0;
      let hopY = 0;

      if (amberAmt > 0.001) {
        tmpColor.lerp(colorAmber, amberAmt);
        tmpEmissive.lerp(emAmber, amberAmt);
        emIntensity = lerp(emIntensity, 1.15, amberAmt);
      }

      if (redAmt > 0.001) {
        tmpColor.lerp(colorCrimson, redAmt);
        tmpEmissive.lerp(emCrimson, redAmt);
        emIntensity = lerp(emIntensity, 1.05, redAmt);
        leanX = lerp(0, -0.11, redAmt); // Slight submissive lean toward authority podium
      }

      if (greenAmt > 0.001) {
        tmpColor.lerp(colorEmerald, greenAmt);
        tmpEmissive.lerp(emEmerald, greenAmt);
        emIntensity = lerp(emIntensity, 1.18, greenAmt);
        leanX = lerp(leanX, 0.04, greenAmt); // Snap upright
        zOffset = lerp(0, 0.22, easeInOutCubic(greenAmt)); // Firm step back in solidarity
        hopY = Math.sin(greenAmt * Math.PI) * 0.09;
      }

      p.mat.color.copy(tmpColor);
      p.mat.emissive.copy(tmpEmissive);
      p.mat.emissiveIntensity = emIntensity;

      p.figurePivot.rotation.x = leanX;
      p.figurePivot.position.y = hopY;
      p.group.position.set(p.baseX, 0, p.baseZ + zOffset);

      if (greenAmt > 0.05) {
        p.ringMat.color.copy(colorEmerald);
        p.ringMat.opacity = lerp(0.25, 0.85, greenAmt);
      } else if (redAmt > 0.05) {
        p.ringMat.color.copy(colorCrimson);
        p.ringMat.opacity = lerp(0.25, 0.78, redAmt);
      } else if (amberAmt > 0.05) {
        p.ringMat.color.copy(colorAmber);
        p.ringMat.opacity = lerp(0.25, 0.82, amberAmt);
      } else {
        p.ringMat.color.copy(colorSlate);
        p.ringMat.opacity = 0.2;
      }
    }

    renderer.render(scene, camera);
  }

  return renderAt;
}
