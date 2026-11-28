// node tools/glbinfo.js <a.glb>: scene roots, skin joint count/first joints, mesh primitives (materials, attributes)
const fs = require('fs');
function load(f) { const b = fs.readFileSync(f); const len = b.readUInt32LE(12); return JSON.parse(b.slice(20, 20 + len).toString()); }
for (const f of process.argv.slice(2)) {
  const j = load(f);
  const roots = j.scenes[j.scene || 0].nodes.map(i => j.nodes[i].name);
  const sk = j.skins[0];
  console.log(f.split(/[\/]/).pop(), '| roots', roots, '| skin.skeleton', sk.skeleton != null ? j.nodes[sk.skeleton].name : '-', '| joints', sk.joints.length, sk.joints.slice(0, 4).map(i => j.nodes[i].name));
  const r = j.nodes[sk.joints[0]];
  console.log('  joint0', r.name, 'children of roots:', j.scenes[j.scene || 0].nodes.map(i => (j.nodes[i].children || []).map(c => j.nodes[c].name)));
  for (const m of j.meshes) for (const p of m.primitives)
    console.log('  prim', m.name, 'mat', p.material != null ? j.materials[p.material].name : '-', 'verts', j.accessors[p.attributes.POSITION].count, Object.keys(p.attributes).join(','));
}
