/* Minimal QR code generator: byte mode, error-correction level M, versions 1 to 6 (up to 106 bytes).
 * No dependencies, so the code still draws without a network. The algorithm follows ISO/IEC 18004.
 * Exposes QR.matrix(text) -> boolean[][] and QR.svg(text) -> string. */
(function (root) {
  "use strict";

  const ECC_PER_BLOCK = [0, 10, 16, 26, 18, 24, 16]; // level M, index = version
  const NUM_BLOCKS = [0, 1, 1, 1, 2, 2, 4];
  const FORMAT_M = 0; // level M format bits
  const MAX_VERSION = 6;

  /* ---- Reed-Solomon over GF(256), polynomial 0x11D -------------------------------------- */
  function gfMul(x, y) {
    let z = 0;
    for (let i = 7; i >= 0; i--) {
      z = (z << 1) ^ ((z >>> 7) * 0x11d);
      z ^= ((y >>> i) & 1) * x;
    }
    return z & 0xff;
  }
  function rsDivisor(degree) {
    const r = new Array(degree).fill(0);
    r[degree - 1] = 1;
    let rootPow = 1;
    for (let i = 0; i < degree; i++) {
      for (let j = 0; j < degree; j++) {
        r[j] = gfMul(r[j], rootPow);
        if (j + 1 < degree) r[j] ^= r[j + 1];
      }
      rootPow = gfMul(rootPow, 2);
    }
    return r;
  }
  function rsRemainder(data, divisor) {
    const r = new Array(divisor.length).fill(0);
    for (const b of data) {
      const factor = b ^ r.shift();
      r.push(0);
      divisor.forEach((c, i) => { r[i] ^= gfMul(c, factor); });
    }
    return r;
  }

  /* ---- sizes ------------------------------------------------------------------------------ */
  function rawModules(v) {
    let r = (16 * v + 128) * v + 64;
    if (v >= 2) { const n = Math.floor(v / 7) + 2; r -= (25 * n - 10) * n - 55; }
    return r;
  }
  const rawCodewords = (v) => Math.floor(rawModules(v) / 8);
  const dataCodewords = (v) => rawCodewords(v) - ECC_PER_BLOCK[v] * NUM_BLOCKS[v];

  function utf8(text) { return Array.from(new TextEncoder().encode(text)); }

  /* ---- build the codeword stream ---------------------------------------------------------- */
  function makeCodewords(bytes, version) {
    const bits = [];
    const push = (val, len) => { for (let i = len - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
    push(0x4, 4); push(bytes.length, 8);
    bytes.forEach((b) => push(b, 8));
    const cap = dataCodewords(version) * 8;
    push(0, Math.min(4, cap - bits.length));
    while (bits.length % 8) bits.push(0);
    for (let pad = 0xec; bits.length < cap; pad ^= 0xec ^ 0x11) push(pad, 8);
    const data = [];
    for (let i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(""), 2));

    const nb = NUM_BLOCKS[version], ecLen = ECC_PER_BLOCK[version], rawCw = rawCodewords(version);
    const numShort = nb - (rawCw % nb), shortLen = Math.floor(rawCw / nb);
    const divisor = rsDivisor(ecLen);
    const blocks = [];
    for (let i = 0, k = 0; i < nb; i++) {
      const len = shortLen - ecLen + (i < numShort ? 0 : 1);
      const dat = data.slice(k, k + len); k += len;
      const ecc = rsRemainder(dat, divisor);
      if (i < numShort) dat.push(0); // placeholder so every block has equal length when interleaving
      blocks.push({ dat, ecc, real: len });
    }
    const out = [];
    for (let i = 0; i < blocks[0].dat.length; i++) {
      blocks.forEach((b, j) => { if (i !== shortLen - ecLen || j >= numShort) out.push(b.dat[i]); });
    }
    for (let i = 0; i < ecLen; i++) blocks.forEach((b) => out.push(b.ecc[i]));
    return out;
  }

  /* ---- the symbol -------------------------------------------------------------------------- */
  function build(codewords, version) {
    const size = version * 4 + 17;
    const mod = Array.from({ length: size }, () => new Array(size).fill(false));
    const fn = Array.from({ length: size }, () => new Array(size).fill(false));
    const set = (x, y, dark) => { mod[y][x] = dark; fn[y][x] = true; };

    for (let i = 0; i < size; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
    const finder = (cx, cy) => {
      for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
        const d = Math.max(Math.abs(dx), Math.abs(dy)), x = cx + dx, y = cy + dy;
        if (x >= 0 && x < size && y >= 0 && y < size) set(x, y, d !== 2 && d !== 4);
      }
    };
    finder(3, 3); finder(size - 4, 3); finder(3, size - 4);
    if (version >= 2) {
      const pos = [6, size - 7];
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(pos[1] + dx, pos[1] + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }
    const formatBits = (mask) => {
      const data = (FORMAT_M << 3) | mask;
      let rem = data;
      for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
      return ((data << 10) | rem) ^ 0x5412;
    };
    const drawFormat = (mask) => {
      const bits = formatBits(mask), bit = (i) => ((bits >>> i) & 1) !== 0;
      for (let i = 0; i <= 5; i++) set(8, i, bit(i));
      set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
      for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
      for (let i = 0; i < 8; i++) set(size - 1 - i, 8, bit(i));
      for (let i = 8; i < 15; i++) set(8, size - 15 + i, bit(i));
      set(8, size - 8, true);
    };
    drawFormat(0);

    /* zigzag placement of the data bits */
    let i = 0;
    for (let right = size - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (let vert = 0; vert < size; vert++) for (let j = 0; j < 2; j++) {
        const x = right - j, upward = ((right + 1) & 2) === 0, y = upward ? size - 1 - vert : vert;
        if (!fn[y][x] && i < codewords.length * 8) { mod[y][x] = ((codewords[i >>> 3] >>> (7 - (i & 7))) & 1) !== 0; i++; }
      }
    }

    const maskFn = [
      (x, y) => (x + y) % 2 === 0, (x, y) => y % 2 === 0, (x) => x % 3 === 0, (x, y) => (x + y) % 3 === 0,
      (x, y) => (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0, (x, y) => ((x * y) % 2) + ((x * y) % 3) === 0,
      (x, y) => (((x * y) % 2) + ((x * y) % 3)) % 2 === 0, (x, y) => (((x + y) % 2) + ((x * y) % 3)) % 2 === 0,
    ];
    const applyMask = (m) => { for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) if (!fn[y][x] && maskFn[m](x, y)) mod[y][x] = !mod[y][x]; };

    let best = 0, bestScore = Infinity;
    for (let m = 0; m < 8; m++) {
      applyMask(m); drawFormat(m);
      const s = penalty(mod, size);
      if (s < bestScore) { bestScore = s; best = m; }
      applyMask(m); // undo
    }
    applyMask(best); drawFormat(best);
    return mod;
  }

  function penalty(mod, size) {
    let score = 0;
    const lineScore = (get) => {
      for (let a = 0; a < size; a++) {
        let run = 1;
        for (let b = 1; b < size; b++) {
          if (get(a, b) === get(a, b - 1)) { run++; if (run === 5) score += 3; else if (run > 5) score++; } else run = 1;
        }
        const pat1 = [1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 0], pat2 = pat1.slice().reverse();
        for (let b = 0; b + 11 <= size; b++) {
          let m1 = true, m2 = true;
          for (let k = 0; k < 11; k++) { const v = get(a, b + k) ? 1 : 0; if (v !== pat1[k]) m1 = false; if (v !== pat2[k]) m2 = false; }
          if (m1) score += 40; if (m2) score += 40;
        }
      }
    };
    lineScore((r, c) => mod[r][c]);
    lineScore((c, r) => mod[r][c]);
    let dark = 0;
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      if (mod[y][x]) dark++;
      if (x + 1 < size && y + 1 < size && mod[y][x] === mod[y][x + 1] && mod[y][x] === mod[y + 1][x] && mod[y][x] === mod[y + 1][x + 1]) score += 3;
    }
    const total = size * size;
    score += (Math.ceil(Math.abs(dark * 20 - total * 10) / total) - 1) * 10;
    return score;
  }

  function matrix(text) {
    const bytes = utf8(String(text));
    for (let v = 1; v <= MAX_VERSION; v++) {
      if (4 + 8 + bytes.length * 8 <= dataCodewords(v) * 8) return build(makeCodewords(bytes, v), v);
    }
    throw new Error("QR text too long for this encoder (limit 106 bytes)");
  }

  function svg(text, quiet) {
    const q = quiet == null ? 4 : quiet, m = matrix(text), n = m.length, dim = n + q * 2;
    let d = "";
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (m[y][x]) d += `M${x + q},${y + q}h1v1h-1z`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${dim} ${dim}" shape-rendering="crispEdges" role="img" aria-label="QR code for ${String(text).replace(/[&<>"']/g, "")}">` +
      `<rect width="${dim}" height="${dim}" class="qr-bg"/><path d="${d}" class="qr-fg"/></svg>`;
  }

  root.QR = { matrix, svg, _rsDivisor: rsDivisor };
})(typeof window !== "undefined" ? window : globalThis);
