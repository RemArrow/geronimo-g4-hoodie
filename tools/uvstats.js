// node tools/uvstats.js <a.glb>: min/max and distinct-value count of every TEXCOORD_n and COLOR_0 per primitive
const fs = require('fs');
for (const f of process.argv.slice(2)) {
  const b = fs.readFileSync(f); const len = b.readUInt32LE(12); const j = JSON.parse(b.slice(20, 20 + len).toString());
  const bin = b.slice(20 + len + 8);
  const read = (ai) => { const a = j.accessors[ai], v = j.bufferViews[a.bufferView]; const n = { VEC2: 2, VEC3: 3, VEC4: 4, SCALAR: 1 }[a.type];
    const off = (v.byteOffset || 0) + (a.byteOffset || 0), stride = v.byteStride || 0; const out = [];
    const size = { 5126: 4, 5123: 2, 5121: 1 }[a.componentType];
    for (let i = 0; i < a.count; i++) { const row = []; for (let c = 0; c < n; c++) { const o = off + i * (stride || n * size) + c * size;
      let x = a.componentType === 5126 ? bin.readFloatLE(o) : a.componentType === 5123 ? bin.readUInt16LE(o) : bin.readUInt8(o);
      if (a.normalized) x /= a.componentType === 5123 ? 65535 : 255; row.push(x); } out.push(row); } return out; };
  console.log('==', f.split(/[\/]/).pop());
  for (const m of j.meshes) for (const p of m.primitives) for (const [k, ai] of Object.entries(p.attributes)) {
    if (!/TEXCOORD|COLOR/.test(k)) continue;
    const d = read(ai); const dims = d[0].length;
    const s = []; for (let c = 0; c < dims; c++) { const col = d.map(r => r[c]); s.push(`[${Math.min(...col).toFixed(3)},${Math.max(...col).toFixed(3)} n=${new Set(col.map(x => x.toFixed(3))).size}]`); }
    console.log(' ', (j.materials[p.material] || {}).name, k, s.join(' '));
  }
}
