/* A small dependency-free 3D scene on a 2D canvas: perspective projection, depth-sorted faces,
 * cotton-card objects with hairline edges, soft contact shadows on a paper floor, a slate case path
 * and a packet that travels it. Colours are read from the CSS tokens at :root, so the page's palette
 * stays the single source. Nothing loads from a network, so the scene works on offline expo wifi. */
(function () {
  "use strict";

  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- geometry --------------------------------------------------------------------------- */
  function box(w, h, d) {
    const x = w / 2, y = h / 2, z = d / 2;
    const v = [[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]];
    const f = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]];
    return { v, f };
  }
  function octahedron(r) {
    const v = [[r, 0, 0], [-r, 0, 0], [0, r, 0], [0, -r, 0], [0, 0, r], [0, 0, -r]];
    const f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [0, 2, 5], [2, 1, 5], [1, 3, 5], [3, 0, 5]];
    return { v, f };
  }
  function merge(parts) {
    const v = [], f = [];
    for (const p of parts) {
      const base = v.length;
      const [ox, oy, oz] = p.at || [0, 0, 0];
      for (const q of p.mesh.v) v.push([q[0] + ox, q[1] + oy, q[2] + oz]);
      for (const face of p.mesh.f) f.push(face.map((i) => i + base));
    }
    return { v, f };
  }
  const MESH = {
    slab: () => box(0.9, 1.2, 0.1),
    agent: () => box(0.78, 0.78, 0.78),
    code: () => octahedron(0.55),
    gate: () => merge([
      { mesh: box(0.22, 1.25, 0.22), at: [-0.5, 0, 0] },
      { mesh: box(0.22, 1.25, 0.22), at: [0.5, 0, 0] },
      { mesh: box(1.22, 0.2, 0.22), at: [0, 0.72, 0] },
    ]),
  };

  /* The seven steps of one case. Position runs along a gentle arc so depth reads from any angle. */
  const STEPS = [
    { id: "complaint", label: "complaint", kind: "slab" },
    { id: "intake", label: "intake", kind: "agent" },
    { id: "evidence", label: "evidence", kind: "agent" },
    { id: "rules", label: "rule check", kind: "code" },
    { id: "decision", label: "decision", kind: "agent" },
    { id: "reply", label: "reply draft", kind: "agent" },
    { id: "officer", label: "officer", kind: "gate" },
  ];
  STEPS.forEach((s, i) => {
    const t = i / (STEPS.length - 1);
    s.pos = [(t - 0.5) * 8.2, Math.sin(t * Math.PI * 1.6) * 0.7 - 0.25, Math.cos(t * Math.PI * 1.15) * 2.1];
    s.mesh = MESH[s.kind]();
  });
  const FLOOR = 1.55; // the paper floor sits under every object (y grows downward)

  /* ---- maths ------------------------------------------------------------------------------ */
  function rotate(p, yaw, pitch) {
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const x1 = p[0] * cy + p[2] * sy, z1 = -p[0] * sy + p[2] * cy;
    return [x1, p[1] * cp - z1 * sp, p[1] * sp + z1 * cp];
  }

  /* ---- the scene -------------------------------------------------------------------------- */
  function createScene(canvas, options) {
    const opt = Object.assign({ labels: true, interactive: true, onSelect: null, zoom: 1, autoSway: true, anchor: 0.47 }, options);
    const ctx = canvas.getContext("2d");
    const state = { yaw: -0.3, pitch: 0.36, tx: 0, ty: 0, active: -1, hover: -1, drag: null, w: 0, h: 0, dpr: 1, spread: 1, t0: performance.now(), visible: true, raf: 0 };
    let palette = readPalette();
    let hits = [];

    function readPalette() {
      const pick = (a, b) => css(a) || css(b);
      return {
        paper: css("--color-paper"), card: pick("--color-card", "--color-paper-2"), cardLit: pick("--card-lit", "--color-paper-3"),
        edge: pick("--color-card-edge", "--color-rule"), ink: css("--color-ink"), ink2: css("--color-ink-2"), muted: css("--color-muted"),
        rule: pick("--color-rule-2", "--color-rule"), accent: css("--color-accent"), body: css("--font-body"),
      };
    }

    function resize() {
      const r = canvas.getBoundingClientRect();
      state.dpr = Math.min(window.devicePixelRatio || 1, 2);
      state.w = Math.max(1, Math.round(r.width));
      state.h = Math.max(1, Math.round(r.height));
      state.spread = Math.max(1, Math.min(1.7, state.w / state.h / 1.45)); // a wide canvas spreads the path out, not the objects
      canvas.width = Math.round(state.w * state.dpr);
      canvas.height = Math.round(state.h * state.dpr);
      draw(performance.now());
    }

    const place = (p) => [p[0] * state.spread, p[1], p[2]];

    function camera(now) {
      const sway = opt.autoSway && !reduceMotion() ? Math.sin((now - state.t0) / 5200) * 0.14 : 0;
      return { yaw: state.yaw + state.tx * 0.3 + sway, pitch: state.pitch + state.ty * 0.14 };
    }

    function project(p, cam) {
      const r = rotate(p, cam.yaw, cam.pitch);
      const dist = 11;
      const k = dist / (dist + r[2]);
      const half = 4.3 * state.spread + 1.2;
      const fit = Math.min(state.w / (2 * half * 1.08), state.h / 6.1) * opt.zoom;
      return { x: state.w * 0.5 + r[0] * k * fit, y: state.h * opt.anchor + r[1] * k * fit, z: r[2], k, fit };
    }

    function line(a, b, color, width, alpha) {
      ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width;
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }
    const depthAlpha = (z) => Math.max(0.2, Math.min(1, 1 - (z + 4) / 12));

    function drawFloor(cam) {
      const n = 9, step = 1.25 * Math.max(1, state.spread * 0.9);
      for (let i = -n; i <= n; i++) {
        const edge = Math.pow(1 - Math.abs(i) / (n + 1), 1.4);
        const a = project([i * step, FLOOR, -n * 1.25], cam), b = project([i * step, FLOOR, n * 1.25], cam);
        line(a, b, palette.rule, 1, 0.55 * edge * depthAlpha((a.z + b.z) / 2));
        const c = project([-n * step, FLOOR, i * 1.25], cam), d = project([n * step, FLOOR, i * 1.25], cam);
        line(c, d, palette.rule, 1, 0.55 * (1 - Math.abs(i) / (n + 1)) * depthAlpha((c.z + d.z) / 2));
      }
    }

    function drawShadow(st, cam) {
      const o = place(st.pos);
      const c = project([o[0], FLOOR, o[2]], cam);
      const rx = (st.kind === "gate" ? 0.95 : 0.7) * c.fit * c.k;
      ctx.save();
      ctx.translate(c.x, c.y); ctx.scale(1, 0.3);
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, rx);
      g.addColorStop(0, palette.ink); g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.globalAlpha = 0.2 * depthAlpha(c.z); ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(0, 0, rx, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    function packetPosition(progress) {
      const pts = STEPS.map((s) => place(s.pos));
      const total = pts.length - 1;
      const f = Math.min(total - 1e-6, Math.max(0, progress) * total);
      const i = Math.floor(f), t = f - i;
      const e = t * t * (3 - 2 * t);
      return [0, 1, 2].map((k) => pts[i][k] + (pts[i + 1][k] - pts[i][k]) * e);
    }

    function draw(now) {
      const cam = camera(now);
      ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
      ctx.clearRect(0, 0, state.w, state.h);
      ctx.lineJoin = "round";
      drawFloor(cam);
      STEPS.forEach((s) => drawShadow(s, cam));

      /* the case path: pencil-grey before the active step, slate up to it */
      const pts = STEPS.map((s) => project(place(s.pos), cam));
      for (let i = 0; i < pts.length - 1; i++) {
        const lit = state.active >= 0 && i < state.active;
        line(pts[i], pts[i + 1], lit ? palette.accent : palette.muted, lit ? 2 : 1, lit ? 0.95 : 0.7);
      }

      /* faces from every step, nearest drawn last */
      const faces = [];
      STEPS.forEach((s, si) => {
        const origin = place(s.pos);
        const world = s.mesh.v.map((q) => [q[0] + origin[0], q[1] + origin[1], q[2] + origin[2]]);
        const proj = world.map((q) => project(q, cam));
        const rot = world.map((q) => rotate(q, cam.yaw, cam.pitch));
        s.mesh.f.forEach((face) => {
          const z = face.reduce((acc, i) => acc + proj[i].z, 0) / face.length;
          const [a, b, c] = [rot[face[0]], rot[face[1]], rot[face[2]]];
          const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], w = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
          let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
          const len = Math.hypot(n[0], n[1], n[2]) || 1;
          n = n.map((x) => x / len);
          const light = Math.abs(n[0] * 0.45 + n[1] * -0.75 + n[2] * -0.5); // one light from the top left, in front
          faces.push({ si, z, light, pts: face.map((i) => proj[i]) });
        });
      });
      faces.sort((a, b) => b.z - a.z);
      for (const f of faces) {
        const on = f.si === state.active || f.si === state.hover;
        const gate = STEPS[f.si].kind === "gate";
        ctx.globalAlpha = 1;
        ctx.fillStyle = on ? palette.cardLit : palette.card;
        ctx.beginPath();
        f.pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
        ctx.closePath(); ctx.fill();
        ctx.globalAlpha = (0.02 + 0.2 * (1 - f.light)) * (1 - 0.35 * (1 - depthAlpha(f.z))); // faces turned from the light fall into shade
        ctx.fillStyle = palette.ink; ctx.fill();
        ctx.globalAlpha = (on || gate ? 1 : 0.75) * (0.55 + 0.45 * depthAlpha(f.z));
        ctx.strokeStyle = on || gate ? palette.accent : palette.ink2;
        ctx.lineWidth = on ? 1.7 : 1;
        ctx.stroke();
      }

      /* the case packet travelling the path */
      const progress = reduceMotion() ? (state.active >= 0 ? state.active / (STEPS.length - 1) : 0) : (Math.max(0, now - state.t0) / 9000) % 1;
      const pk = project(packetPosition(progress), cam);
      const s = Math.max(3, 5.5 * pk.k);
      ctx.globalAlpha = 1; ctx.fillStyle = palette.accent;
      ctx.fillRect(pk.x - s, pk.y - s, s * 2, s * 2);
      ctx.lineWidth = 1; ctx.strokeStyle = palette.paper; ctx.strokeRect(pk.x - s, pk.y - s, s * 2, s * 2);

      /* wall labels and hit areas */
      hits = [];
      STEPS.forEach((st, i) => {
        const o = place(st.pos);
        const c = project(o, cam);
        hits.push({ i, x: c.x, y: c.y, r: 0.9 * c.fit * c.k });
        if (!opt.labels) return;
        const on = i === state.active || i === state.hover;
        const off = st.kind === "gate" ? 1.05 : st.kind === "slab" ? 0.95 : 0.85;
        const at = project([o[0], o[1] + (i % 2 === 0 || st.kind === "gate" ? off : -off - 0.1), o[2]], cam); // alternate sides so labels never collide
        ctx.globalAlpha = on ? 1 : 0.6 + 0.4 * depthAlpha(c.z);
        ctx.fillStyle = on ? palette.accent : palette.ink2;
        ctx.font = `400 ${Math.round(13 * Math.min(1.15, 0.85 + c.k * 0.25))}px ${palette.body}`;
        ctx.textAlign = "center";
        ctx.fillText(state.w < 520 ? String(i + 1) : `${i + 1}  ${st.label}`, at.x, at.y); // numbers only on a phone: the list beside it names each step
      });
      ctx.globalAlpha = 1;
    }

    function loop() {
      if (state.visible && !document.hidden && !reduceMotion()) draw(performance.now());
      state.raf = requestAnimationFrame(loop);
    }

    /* pointer: the camera follows the cursor a little; dragging turns the scene */
    function local(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, r }; }
    function pick(x, y) {
      let best = -1, bd = 1e9;
      for (const h of hits) { const d = Math.hypot(h.x - x, h.y - y); if (d < Math.max(h.r, 22) && d < bd) { bd = d; best = h.i; } }
      return best;
    }
    if (opt.interactive) {
      canvas.style.touchAction = "pan-y";
      canvas.addEventListener("pointermove", (e) => {
        const p = local(e);
        if (state.drag) {
          state.yaw += (e.clientX - state.drag.x) * 0.008; state.pitch = Math.max(0.05, Math.min(0.9, state.pitch + (e.clientY - state.drag.y) * 0.005));
          state.drag = { x: e.clientX, y: e.clientY };
        } else {
          state.tx = (p.x / p.r.width - 0.5) * 2; state.ty = (p.y / p.r.height - 0.5) * 2;
          state.hover = pick(p.x, p.y);
          canvas.style.cursor = state.hover >= 0 ? "pointer" : "grab";
        }
        if (reduceMotion()) draw(performance.now());
      });
      canvas.addEventListener("pointerdown", (e) => { state.drag = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = "grabbing"; });
      canvas.addEventListener("pointerup", (e) => {
        const p = local(e);
        const moved = state.drag ? Math.hypot(e.clientX - state.drag.x, e.clientY - state.drag.y) : 0;
        state.drag = null;
        if (moved < 4) { const i = pick(p.x, p.y); if (i >= 0) api.select(i); }
        canvas.style.cursor = "grab";
      });
      canvas.addEventListener("pointerleave", () => { state.hover = -1; state.tx = 0; state.ty = 0; if (reduceMotion()) draw(performance.now()); });
    }

    const api = {
      steps: STEPS,
      select(i) { state.active = i; if (opt.onSelect) opt.onSelect(i, STEPS[i]); draw(performance.now()); },
      setActive(i) { state.active = i; draw(performance.now()); },
      refresh() { palette = readPalette(); resize(); },
      destroy() { cancelAnimationFrame(state.raf); },
    };

    new ResizeObserver(resize).observe(canvas);
    new IntersectionObserver((entries) => { state.visible = entries[0].isIntersecting; }, { threshold: 0 }).observe(canvas);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { palette = readPalette(); draw(performance.now()); });
    resize();
    state.raf = requestAnimationFrame(loop);
    return api;
  }

  window.ResolveScene = { create: createScene, steps: STEPS };
})();
