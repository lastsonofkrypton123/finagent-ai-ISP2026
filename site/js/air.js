/* The air: a slow, domain-warped noise field behind the hero, in the paper's own tones.
 * One WebGL pass at half resolution. The pointer parts it a little. Paused off screen and when the tab is hidden.
 * Reduced motion draws one still frame. With no WebGL the canvas is removed and the paper stays flat. */
(function () {
  "use strict";
  const canvas = document.getElementById("air");
  if (!canvas) return;
  const gl = canvas.getContext("webgl", { antialias: false, alpha: false, powerPreference: "low-power" });
  if (!gl) { canvas.remove(); return; }

  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const probe = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  probe.canvas.width = probe.canvas.height = 1;
  function rgb(token) { probe.clearRect(0, 0, 1, 1); probe.fillStyle = "#000"; probe.fillStyle = css(token); probe.fillRect(0, 0, 1, 1); const d = probe.getImageData(0, 0, 1, 1).data; return [d[0] / 255, d[1] / 255, d[2] / 255]; }
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

  const vs = "attribute vec2 p; void main(){ gl_Position = vec4(p, 0., 1.); }";
  const fs = `precision mediump float;
uniform vec2 r; uniform float t; uniform vec2 m; uniform vec3 c0, c1, c2;
float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
float fbm(vec2 p){ float v = 0., a = .5; for (int i = 0; i < 4; i++){ v += a*n(p); p = p*2.02 + vec2(1.7, 9.2); a *= .5; } return v; }
void main(){
  vec2 uv = gl_FragCoord.xy / r; vec2 p = uv * vec2(r.x / r.y, 1.) * 1.5; p.y -= t * .03;
  vec2 q = vec2(fbm(p + t*.02), fbm(p + vec2(5.2, 1.3) - t*.015));
  float f = fbm(p + 2.2*q + (m - .5) * .5);
  vec3 col = mix(c0, c1, smoothstep(.28, .78, f));
  col = mix(col, c2, smoothstep(.5, .95, fbm(p*.7 + q)) * .6);
  gl_FragColor = vec4(col, 1.);
}`;
  function compile(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vs)); gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { canvas.remove(); return; }
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const loc = gl.getAttribLocation(prog, "p");
  gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const U = (n) => gl.getUniformLocation(prog, n);
  const u = { r: U("r"), t: U("t"), m: U("m"), c0: U("c0"), c1: U("c1"), c2: U("c2") };

  function tint() {
    const paper = rgb("--color-paper"), amber = rgb("--stain-3"), rose = rgb("--stain-1"), lit = rgb("--card-lit");
    gl.uniform3fv(u.c0, paper); gl.uniform3fv(u.c1, mix(paper, mix(amber, rose, 0.35), 0.17)); gl.uniform3fv(u.c2, mix(paper, lit, 0.9));
  }
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { w: 0, h: 0, mx: 0.5, my: 0.5, sx: 0.5, sy: 0.5, visible: true, t0: performance.now() };

  function size() {
    const r = canvas.getBoundingClientRect();
    state.w = Math.max(2, Math.round(r.width / 2)); state.h = Math.max(2, Math.round(r.height / 2)); // half size: it is a haze
    canvas.width = state.w; canvas.height = state.h; gl.viewport(0, 0, state.w, state.h);
    gl.uniform2f(u.r, state.w, state.h);
  }
  function frame(now) {
    state.sx += (state.mx - state.sx) * 0.04; state.sy += (state.my - state.sy) * 0.04;
    gl.uniform1f(u.t, reduced() ? 4 : (now - state.t0) / 1000 + 4);
    gl.uniform2f(u.m, state.sx, state.sy);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function loop(now) { if (state.visible && !document.hidden) frame(now); requestAnimationFrame(loop); }

  tint(); size(); frame(performance.now());
  new ResizeObserver(() => { size(); frame(performance.now()); }).observe(canvas);
  new IntersectionObserver((e) => { state.visible = e[0].isIntersecting; }).observe(canvas);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { tint(); frame(performance.now()); });
  if (!reduced()) {
    window.addEventListener("pointermove", (e) => { const r = canvas.getBoundingClientRect(); state.mx = (e.clientX - r.left) / r.width; state.my = 1 - (e.clientY - r.top) / r.height; }, { passive: true });
    requestAnimationFrame(loop);
  }
})();
