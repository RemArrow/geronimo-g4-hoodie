// node tools/rebind.js <blender.glb> <game.glb> <out.glb>
// Blender's glTF importer re-orients bones, so its export has a different bind pose from the game's. The game's
// outfits follow the body bone-for-bone (component space), so the mesh's reference pose must match the game's
// exactly. This copies, per joint name, the game's node TRS and inverse bind matrix over Blender's. Vertex
// positions are untouched: at bind pose jointWorld * IBM = identity either way, so the mesh shape is unchanged.
// It then reports the largest difference between the game's and our joint world matrices (should be ~0).
const fs = require('fs');
const [src, ref, out] = process.argv.slice(2);

function loadGlb(f) {
  const b = fs.readFileSync(f);
  const jlen = b.readUInt32LE(12);
  const json = JSON.parse(b.slice(20, 20 + jlen).toString());
  const blen = b.readUInt32LE(20 + jlen);
  const bin = Buffer.from(b.slice(28 + jlen, 28 + jlen + blen));
  return { json, bin };
}
function saveGlb(f, json, bin) {
  let js = Buffer.from(JSON.stringify(json));
  js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const pad = Buffer.alloc((4 - bin.length % 4) % 4);
  const total = 12 + 8 + js.length + 8 + bin.length + pad.length;
  const h = Buffer.alloc(12); h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(total, 8);
  const jh = Buffer.alloc(8); jh.writeUInt32LE(js.length, 0); jh.writeUInt32LE(0x4E4F534A, 4);
  const bh = Buffer.alloc(8); bh.writeUInt32LE(bin.length + pad.length, 0); bh.writeUInt32LE(0x004E4942, 4);
  fs.writeFileSync(f, Buffer.concat([h, jh, js, bh, bin, pad]));
}

// 4x4 column-major helpers
const mul = (a, b) => { const r = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let rr = 0; rr < 4; rr++) for (let k = 0; k < 4; k++) r[c * 4 + rr] += a[k * 4 + rr] * b[c * 4 + k]; return r; };
function trs(n) {
  if (n.matrix) return n.matrix.slice();
  const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], [tx, ty, tz] = n.translation || [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
          2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
          2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1];
}
function worlds(j) {
  const parent = {}; j.nodes.forEach((n, i) => (n.children || []).forEach(c => parent[c] = i));
  const memo = {};
  const w = i => memo[i] || (memo[i] = parent[i] == null ? trs(j.nodes[i]) : mul(w(parent[i]), trs(j.nodes[i])));
  return w;
}
function ibmView(g, skin) {
  const a = g.json.accessors[skin.inverseBindMatrices], v = g.json.bufferViews[a.bufferView];
  const off = (v.byteOffset || 0) + (a.byteOffset || 0);
  return { get: i => Array.from({ length: 16 }, (_, k) => g.bin.readFloatLE(off + (i * 16 + k) * 4)),
           set: (i, m) => m.forEach((x, k) => g.bin.writeFloatLE(x, off + (i * 16 + k) * 4)) };
}

const s = loadGlb(src), r = loadGlb(ref);
const sSkin = s.json.skins[0], rSkin = r.json.skins[0];
const rByName = {}; rSkin.joints.forEach((ni, k) => rByName[r.json.nodes[ni].name] = { ni, k });
const sIbm = ibmView(s, sSkin), rIbm = ibmView(r, rSkin);
let missing = [];
sSkin.joints.forEach((ni, k) => {
  const n = s.json.nodes[ni], m = rByName[n.name];
  if (!m) { missing.push(n.name); return; }
  const rn = r.json.nodes[m.ni];
  delete n.matrix;
  for (const key of ['translation', 'rotation', 'scale']) { if (rn[key]) n[key] = rn[key].slice(); else delete n[key]; }
  sIbm.set(k, rIbm.get(m.k));
});
// the armature node itself: give it the game's (identity-ish) transform too
const sArm = s.json.scenes[0].nodes.map(i => s.json.nodes[i]).find(n => (n.children || []).some(c => s.json.nodes[c].name === 'root'));
const rArm = r.json.scenes[0].nodes.map(i => r.json.nodes[i]).find(n => (n.children || []).some(c => r.json.nodes[c].name === 'root'));
if (sArm && rArm) for (const key of ['translation', 'rotation', 'scale', 'matrix']) { if (rArm[key]) sArm[key] = rArm[key].slice(); else delete sArm[key]; }
if (missing.length) { console.error('joints missing from the game skeleton:', missing); process.exit(1); }

// check: world matrices now equal the game's
const sw = worlds(s.json), rw = worlds(r.json);
let worst = 0, worstName = '';
sSkin.joints.forEach(ni => { const name = s.json.nodes[ni].name; const a = sw(ni), b = rw(rByName[name].ni);
  const d = Math.max(...a.map((x, i) => Math.abs(x - b[i]))); if (d > worst) { worst = d; worstName = name; } });
saveGlb(out, s.json, s.bin);
console.log(`rebound ${sSkin.joints.length} joints; max world-matrix diff vs game ${worst.toExponential(2)} (${worstName}) -> ${out}`);
