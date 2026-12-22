// The 3D scene: three glass record systems feeding one gold case file, joined by moving transaction light.
// Three.js is vendored in ../vendor so the site works without internet at the expo.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/RoomEnvironment.js';

const GOLD = 0xd8b26a;
const GOLD_BRIGHT = 0xf2d49b;
const JADE = 0x62d2a2;

function glowTexture(inner, outer) {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grad.addColorStop(0, inner);
  grad.addColorStop(0.35, outer);
  grad.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// Where the rig sits. The scene lives only inside the homepage hero (the canvas is a child of the hero, not the viewport),
// so there is one pose; it is hidden and stopped on every other page and when the hero has scrolled out of view.
const POSES = {
  home:  { x: 3.1,  y: 0.0,  z: 0,    s: 0.7,  spin: 1.0 },
};

export function createScene(canvas, labelRoot, { reducedMotion = false } = {}) {
  const host = canvas.parentElement;   // the hero stage: the scene is sized to it and scrolls with it
  let W = 1;
  let H = 1;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  } catch (err) {
    return null;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setClearColor(0x05070b, 1);

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;
  scene.background = new THREE.Color(0x05070b);

  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
  camera.position.set(0, 0.2, 11.5);

  const key = new THREE.DirectionalLight(0xffe2b0, 2.4);
  key.position.set(4, 5, 6);
  const rim = new THREE.PointLight(JADE, 28, 18, 2);
  rim.position.set(-5, -2, 2);
  const warm = new THREE.PointLight(GOLD, 34, 16, 2);
  warm.position.set(2, 3, 3);
  scene.add(key, rim, warm);

  const rig = new THREE.Group();
  scene.add(rig);

  // Glass material shared by the three record systems
  const glass = new THREE.MeshPhysicalMaterial({
    color: 0xb8d8f0, metalness: 0, roughness: 0.04, transmission: 1, thickness: 1.2, ior: 1.45,
    clearcoat: 1, clearcoatRoughness: 0.05, attenuationColor: new THREE.Color(0x7fb6d8), attenuationDistance: 3.2,
    envMapIntensity: 2.6,
  });
  const goldMetal = new THREE.MeshPhysicalMaterial({ color: GOLD, metalness: 1, roughness: 0.22, clearcoat: 0.6, envMapIntensity: 1.6 });
  const coreGlow = new THREE.MeshBasicMaterial({ color: GOLD_BRIGHT });

  const nodes = [];
  const defs = [
    { name: 'Core banking', geo: new THREE.BoxGeometry(1.25, 1.25, 1.25), angle: Math.PI / 2 },
    { name: 'UPI switch', geo: new THREE.IcosahedronGeometry(0.85, 0), angle: Math.PI / 2 + (Math.PI * 2) / 3 },
    { name: 'NPCI status', geo: new THREE.OctahedronGeometry(0.98, 0), angle: Math.PI / 2 + (Math.PI * 4) / 3 },
  ];
  const radius = 2.55;
  for (const d of defs) {
    const g = new THREE.Group();
    g.position.set(Math.cos(d.angle) * radius, Math.sin(d.angle) * radius * 0.92, 0);
    const shell = new THREE.Mesh(d.geo, glass);
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(d.geo),
      new THREE.LineBasicMaterial({ color: GOLD, transparent: true, opacity: 0.55 }));
    const core = new THREE.Mesh(new THREE.OctahedronGeometry(0.17, 0), coreGlow);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({
      map: glowTexture('rgba(242,212,155,0.9)', 'rgba(216,178,106,0.25)'), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    halo.scale.setScalar(2.6);
    g.add(shell, edges, core, halo);
    rig.add(g);
    nodes.push({ group: g, name: d.name, shell, edges, core, phase: Math.random() * 6.28 });
  }

  // The case file at the centre: a gold slab inside a slow ring
  const centre = new THREE.Group();
  const slab = new THREE.Mesh(new THREE.BoxGeometry(1.0, 1.4, 0.07), goldMetal);
  const ringA = new THREE.Mesh(new THREE.TorusGeometry(1.15, 0.018, 16, 160), goldMetal);
  const ringB = new THREE.Mesh(new THREE.TorusGeometry(1.45, 0.012, 16, 160), new THREE.MeshBasicMaterial({ color: JADE, transparent: true, opacity: 0.7 }));
  ringB.rotation.x = Math.PI / 2.4;
  const bigHalo = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTexture('rgba(216,178,106,0.75)', 'rgba(216,178,106,0.18)'), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  bigHalo.scale.setScalar(5.2);
  // Three "text lines" on the slab so it reads as a document
  const lineMat = new THREE.MeshBasicMaterial({ color: 0x1a1407 });
  for (let i = 0; i < 4; i++) {
    const l = new THREE.Mesh(new THREE.PlaneGeometry(i === 0 ? 0.5 : 0.7, 0.05), lineMat);
    l.position.set(i === 0 ? -0.12 : 0, 0.42 - i * 0.17, 0.04);
    centre.add(l);
  }
  const tick = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.025, 12, 40, Math.PI * 1.6), new THREE.MeshBasicMaterial({ color: 0x1a1407 }));
  tick.position.set(0, -0.35, 0.045);
  centre.add(slab, ringA, ringB, bigHalo, tick);
  rig.add(centre);
  const nodeLabels = [{ name: 'Case file', group: centre, dy: 1.15 }, ...nodes.map((n) => ({ name: n.name, group: n.group, dy: n === nodes[0] ? 1.0 : -1.05 }))];

  // Links with light travelling along them
  const links = [];
  const particleGeo = new THREE.BufferGeometry();
  const perLink = 9;
  const total = nodes.length * perLink;
  particleGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(total * 3), 3));
  const spark = new THREE.Points(particleGeo, new THREE.PointsMaterial({
    map: glowTexture('rgba(255,255,255,1)', 'rgba(242,212,155,0.5)'), size: 0.34, sizeAttenuation: true,
    blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: GOLD_BRIGHT }));
  nodes.forEach((n, i) => {
    const mid = new THREE.Vector3().lerpVectors(n.group.position, new THREE.Vector3(), 0.5).add(new THREE.Vector3(0, 0, 0.9 + i * 0.15));
    const curve = new THREE.QuadraticBezierCurve3(n.group.position.clone(), mid, new THREE.Vector3(0, 0, 0));
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 48, 0.012, 6, false),
      new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: 0.5 }));
    rig.add(tube);
    links.push({ curve, offset: i * 0.31 });
  });
  rig.add(spark);

  // Drifting dust, fixed in the world rather than the rig
  const dustCount = 380;
  const dustGeo = new THREE.BufferGeometry();
  const dp = new Float32Array(dustCount * 3);
  for (let i = 0; i < dustCount; i++) {
    dp[i * 3] = (Math.random() - 0.5) * 26;
    dp[i * 3 + 1] = (Math.random() - 0.5) * 16;
    dp[i * 3 + 2] = -Math.random() * 16 + 3;
  }
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dp, 3));
  const dust = new THREE.Points(dustGeo, new THREE.PointsMaterial({ color: 0xe8e2d4, size: 0.035, transparent: true, opacity: 0.55, sizeAttenuation: true, depthWrite: false }));
  scene.add(dust);

  // Labels (HTML pills tracked over the 3D objects)
  const labelEls = nodeLabels.map((l) => {
    const el = document.createElement('div');
    el.className = 'node-label';
    el.textContent = l.name;
    labelRoot.appendChild(el);
    return el;
  });

  // State
  let pose = POSES.home;
  let current = { x: pose.x, y: pose.y, z: pose.z, s: pose.s };
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  let showLabels = true;
  let running = false;
  let active = true;    // is the home page showing
  let visible = true;   // is the hero in the viewport
  let raf = 0;
  const clock = new THREE.Clock();
  const tmp = new THREE.Vector3();

  function narrow() { return W < 900; }

  function resize() {
    W = host.clientWidth;
    H = host.clientHeight;
    if (W < 2 || H < 2) { stop(); return; }      // the hero is not on screen (another page): nothing to draw
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    camera.updateProjectionMatrix();
    renderOnce();
    sync();
  }

  function target() {
    if (narrow()) {
      return { x: 0, y: 3.4, z: pose.z - 4, s: pose.s * 0.75 };
    }
    // Keep the rig on-screen on very wide or narrow-aspect windows
    const aspect = camera.aspect;
    const k = Math.min(1, aspect / 1.6);
    return { x: pose.x * (0.55 + 0.45 * k), y: pose.y, z: pose.z, s: pose.s };
  }

  function frame(dt, t) {
    const goal = target();
    const ease = reducedMotion ? 1 : 1 - Math.pow(0.0015, dt);
    current.x += (goal.x - current.x) * ease;
    current.y += (goal.y - current.y) * ease;
    current.z += (goal.z - current.z) * ease;
    current.s += (goal.s - current.s) * ease;
    // The slow bob moves the whole rig (objects, paths and labels together), never one object alone, so they stay in sync.
    rig.position.set(current.x, current.y + (reducedMotion ? 0 : Math.sin(t * 0.6) * 0.06), current.z);
    rig.scale.setScalar(current.s);

    if (!reducedMotion) {
      pointer.x += (pointer.tx - pointer.x) * Math.min(1, dt * 3);
      pointer.y += (pointer.ty - pointer.y) * Math.min(1, dt * 3);
      rig.rotation.y = Math.sin(t * 0.25) * 0.35 * pose.spin + pointer.x * 0.4;
      rig.rotation.x = pointer.y * 0.22 + Math.sin(t * 0.2) * 0.05;
      centre.rotation.y = t * 0.45;
      ringA.rotation.x = t * 0.35;
      ringA.rotation.z = t * 0.2;
      ringB.rotation.z = -t * 0.3;
      nodes.forEach((n, i) => {
        n.group.rotation.y = t * (0.25 + i * 0.07) + n.phase;
        n.group.rotation.x = t * 0.15;
        n.core.scale.setScalar(1 + Math.sin(t * 2.2 + n.phase) * 0.18);
      });
      const arr = spark.geometry.attributes.position.array;
      links.forEach((l, li) => {
        for (let k = 0; k < perLink; k++) {
          const u = (t * 0.16 + k / perLink + l.offset) % 1;
          l.curve.getPoint(1 - u, tmp);
          arr.set([tmp.x, tmp.y, tmp.z], (li * perLink + k) * 3);
        }
      });
      spark.geometry.attributes.position.needsUpdate = true;
      dust.rotation.y = t * 0.012;
      dust.position.y = Math.sin(t * 0.1) * 0.25;
    }
    updateLabels();
  }

  function updateLabels() {
    const w = W;
    const h = H;
    nodeLabels.forEach((l, i) => {
      const el = labelEls[i];
      if (!showLabels || narrow()) { el.classList.remove('on'); return; }
      l.group.getWorldPosition(tmp);
      tmp.y += l.dy * current.s;
      tmp.project(camera);
      const x = (tmp.x * 0.5 + 0.5) * w;
      const y = (-tmp.y * 0.5 + 0.5) * h;
      el.style.transform = `translate3d(${x}px, ${y}px, 0) translate(-50%, -50%)`;
      el.classList.add('on');
    });
  }

  function renderOnce() {
    frame(1, clock.elapsedTime);
    renderer.render(scene, camera);
  }

  function loop() {
    if (!running) return;
    const dt = Math.min(clock.getDelta(), 0.05);
    frame(dt, clock.elapsedTime);
    renderer.render(scene, camera);
    raf = requestAnimationFrame(loop);
  }

  function start() {
    if (reducedMotion || running || !active || !visible || W < 2) return;
    running = true;
    clock.start();
    raf = requestAnimationFrame(loop);
  }
  function stop() { running = false; cancelAnimationFrame(raf); }
  // Run only while this is the home page and the hero is actually visible.
  function sync() { if (active && visible && W >= 2) start(); else stop(); }

  new ResizeObserver(resize).observe(host);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((entries) => { visible = entries[entries.length - 1].isIntersecting; sync(); }, { threshold: 0 }).observe(host);
  }
  window.addEventListener('pointermove', (e) => {
    pointer.tx = (e.clientX / window.innerWidth - 0.5) * 2;
    pointer.ty = (e.clientY / window.innerHeight - 0.5) * 2;
  }, { passive: true });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); else sync(); });

  resize();
  sync();
  if (reducedMotion) renderOnce();

  return {
    setPose(name) {
      active = name === 'home';
      showLabels = active;
      if (!active) { labelEls.forEach((el) => el.classList.remove('on')); }
      resize();      // the hero becomes visible (or hidden) with the page change: measure again
      sync();
      if (active && reducedMotion) { current = { ...target() }; renderOnce(); }
    },
    dispose() { stop(); renderer.dispose(); },
  };
}
