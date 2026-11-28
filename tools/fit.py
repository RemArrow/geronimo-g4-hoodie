# Fit pass: Source/G4Hoodie_work.blend -> Source/G4Hoodie_fit.blend
#   1. slices the G4 sleeves with a plane at CUT along the shoulder->elbow axis and turns a hem inward
#   2. keeps the whole hoodie down to the G4 hem (minus the hood rim in front of the throat)
#   3. hood pushed OUT over the G4 collar; torso and sleeve tops pushed IN under the G4 (weld-aware, so the
#      split vertices along UV seams move together and no seam opens)
# blender -b Source/G4Hoodie_work.blend --python tools/fit.py [-- CUT COLLAR_Z FRONT_CLEAR]
import bpy, bmesh, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CUT = float(argv[0]) if argv else 0.80      # 0 = shoulder joint, 1 = elbow (0.80: just above the elbow)
ARM_RADIUS = 0.11                           # m from the arm axis that still counts as arm
COLLAR_Z = float(argv[1]) if len(argv) > 1 else 1.47   # above: hood over the G4; below: hoodie under the G4
NECK_Y = 0.01
FRONT_CLEAR = float(argv[2]) if len(argv) > 2 else 9.0    # hood rim removed this far in front of the neck (9 = keep it: the throat must stay covered)
HOOD_GAP = 0.006                            # how far the hood sits off the G4 (12 mm spread a jagged black V over the chest)
COLLAR_BAND = 0.05                          # in front, the tuck is smoothed this far either side of COLLAR_Z
COVER_RAY = 0.08                            # a hoodie vertex is tucked only if the G4 is within this along its normal
NECK_R = 0.12                               # hood zone radius round the neck, in front
NECK_R_BACK = 0.17                          # ...and behind (the bunched hood hangs further back)
HEM_CLEAR = 0.03                            # hoodie ends this far above the G4 hem
HEM = 0.012                                 # hem turned inward (m)
GAP = 0.006                                 # clearance between the layers (m)
MAX_PUSH = 0.06
GAP_IN = 0.018                              # how deep the covered hoodie is tucked under the G4 (m)

root = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
rig = bpy.data.objects["SK_Mannequin"]
g4 = bpy.data.objects["G4_Top"]
hd = bpy.data.objects["Hoodie_PCU_HoodDown"]

def joint(name):
    return rig.matrix_world @ rig.data.bones[name].head_local
ARMS = {s: (joint(f"upperarm_{s}"), joint(f"lowerarm_{s}"), joint(f"hand_{s}")) for s in ("l", "r")}

def arm_t(co):
    """Position along the arm (0 shoulder, 1 elbow, 2 wrist) or None when not on the arm."""
    sh, el, wr = ARMS["l" if co.x > 0 else "r"]
    if abs(co.x) < abs(sh.x) - 0.01:
        return None
    for a, b, base in ((sh, el, 0.0), (el, wr, 1.0)):
        ax = b - a
        t = (co - a).dot(ax) / ax.length_squared
        if t <= 1.0 or base == 1.0:
            if (co - (a + ax * t)).length > ARM_RADIUS * (1.6 if t < 0.25 and base == 0 else 1.0):
                return None
            return base + t

# ---------- 1. G4: slice sleeves at CUT, hem ----------
bm = bmesh.new(); bm.from_mesh(g4.data)
for s, (sh, el, wr) in ARMS.items():
    ax = (el - sh)
    p = sh + ax * CUT
    arm_faces = [f for f in bm.faces if arm_t(f.calc_center_median()) is not None and (f.calc_center_median().x > 0) == (s == "l")]
    geom = list({v for f in arm_faces for v in f.verts}) + list({e for f in arm_faces for e in f.edges}) + arm_faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p, plane_no=ax.normalized())
    bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if (f.calc_center_median().x > 0) == (s == "l")
            and arm_t(f.calc_center_median()) is not None and (f.calc_center_median() - p).dot(ax) > 0]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

def near_cut(v):
    sh, el, _ = ARMS["l" if v.co.x > 0 else "r"]
    ax = el - sh
    return abs((v.co - (sh + ax * CUT)).dot(ax.normalized())) < 0.004
cut_edges = [e for e in bm.edges if e.is_boundary and all(near_cut(v) for v in e.verts)]
res = bmesh.ops.extrude_edge_only(bm, edges=cut_edges)
for v in (g for g in res["geom"] if isinstance(g, bmesh.types.BMVert)):
    sh, el, _ = ARMS["l" if v.co.x > 0 else "r"]
    axis = (el - sh).normalized()
    foot = sh + axis * (v.co - sh).dot(axis)
    v.co += (foot - v.co).normalized() * HEM * 0.5 - axis * HEM
bm.normal_update(); bm.to_mesh(g4.data); bm.free()
print("G4 cut: hem edges", len(cut_edges), "faces left", len(g4.data.polygons))

# ---------- 2. hoodie: keep everything that can show, tuck the rest under the G4 ----------
# Kept: the hood (round the neck, minus the rim in front of the throat), the sleeves, and the torso down to just above
# the G4's hem. The torso and the sleeve tops are pushed INSIDE the G4 (step 3), so any opening in the G4 - the zip
# collar, the cut sleeves, the armholes - shows black hoodie instead of the body's skin.
g4_hem_z = min(v.co.z for v in g4.data.vertices)
def keep_vert(v):
    c = v.co
    if c.z > COLLAR_Z and c.y < NECK_Y - FRONT_CLEAR and abs(c.x) < 0.09 and Vector((c.x, (c.y - NECK_Y) * 1.15)).length < NECK_R:
        return False                                  # the hood's rim in front of the throat
    if c.z < g4_hem_z + HEM_CLEAR:
        return False                                  # below the G4's hem (tucked, and it would poke out)
    return True
keep = [keep_vert(v) for v in hd.data.vertices]
bm = bmesh.new(); bm.from_mesh(hd.data); bm.faces.ensure_lookup_table()
kill = [f for f in bm.faces if not all(keep[v.index] for v in f.verts)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(hd.data); bm.free()
print("Hoodie trim: removed", len(kill), "faces, left", len(hd.data.polygons), "G4 hem z", round(g4_hem_z, 3))

# ---------- 3. resolve the overlap (weld-aware: split seam copies move together) ----------
def weld_groups(me):
    key = {}
    grp = []
    for v in me.vertices:
        k = (round(v.co.x * 1e4), round(v.co.y * 1e4), round(v.co.z * 1e4))
        grp.append(key.setdefault(k, len(key)))
    return grp, len(key)

def push(obj, ref_obj, weight, inward, ref_face_ok=lambda c: True, gap=None):
    """Move obj's verts so they sit GAP outside (or inside, if inward) ref_obj's surface. weight(co) in 0..1 scales
    how much a vertex takes part; 0 = left alone."""
    rbm = bmesh.new(); rbm.from_mesh(ref_obj.data)
    bmesh.ops.delete(rbm, geom=[f for f in rbm.faces if not ref_face_ok(f.calc_center_median())], context='FACES')
    rbm.normal_update()
    tree = BVHTree.FromBMesh(rbm)
    me = obj.data
    grp, ng = weld_groups(me)
    gpush = [Vector() for _ in range(ng)]
    for v in me.vertices:
        w = weight(v)
        if w <= 0: continue
        loc, nrm, idx, dist = tree.find_nearest(v.co, 0.06)
        if loc is None: continue
        s = (v.co - loc).dot(nrm)
        if inward:
            need = (-GAP) - s                         # negative: move inward
            p = nrm * max(need, -MAX_PUSH) * w if need < 0 else Vector()
        else:
            need = (GAP if gap is None else gap) - s
            p = nrm * min(need, MAX_PUSH) * w if need > 0 else Vector()
        g = grp[v.index]
        if p.length > gpush[g].length: gpush[g] = p
    rbm.free()
    gn = [set() for _ in range(ng)]
    for e in me.edges:
        a, b = grp[e.vertices[0]], grp[e.vertices[1]]
        if a != b: gn[a].add(b); gn[b].add(a)
    for _ in range(6):   # spread so the push has no creases
        gpush = [max((gpush[i], sum((gpush[j] for j in gn[i]), Vector()) / len(gn[i]) * 0.9), key=lambda p: p.length)
                 if gn[i] else gpush[i] for i in range(ng)]
    moved = 0
    for v in me.vertices:
        p = gpush[grp[v.index]]
        if p.length > 1e-5: v.co += p; moved += 1
    me.update()
    print(f"push {'in ' if inward else 'out'} {obj.name}: moved {moved} verts, max {max(p.length for p in gpush):.4f}")

HOOD_BAND = 0.02                            # the hood blends from over the G4 to under it across this band (m)
def hood_w(v):
    """1 in the bunched hood round the neck (above COLLAR_Z, within NECK_R in front / NECK_R_BACK behind), fading to 0
    across HOOD_BAND outside that, so the hood meets the G4 smoothly instead of ending in a jagged edge."""
    co = v.co
    if co.z <= COLLAR_Z - HOOD_BAND: return 0.0
    r = Vector((co.x, (co.y - NECK_Y) * 1.15)).length
    R = NECK_R if co.y < NECK_Y else NECK_R_BACK
    radial = min(1.0, max(0.0, (R + HOOD_BAND - r) / HOOD_BAND)) if r > R else 1.0
    vertical = min(1.0, max(0.0, (co.z - (COLLAR_Z - HOOD_BAND)) / HOOD_BAND))
    return radial * vertical
def in_hood(v): return hood_w(v) >= 1.0

_g4_tree = None
_posn = None
def _pos_normal(v):
    """The vertex normal averaged over every copy at the same position (split UV-seam copies), so the cover test -
    like every move - is a function of position and seams stay shut."""
    global _posn
    if _posn is None:
        acc = {}
        for u in hd.data.vertices:
            k = (round(u.co.x * 1e4), round(u.co.y * 1e4), round(u.co.z * 1e4))
            acc[k] = acc.get(k, Vector()) + u.normal
        _posn = {k: n.normalized() if n.length > 1e-9 else n for k, n in acc.items()}
    return _posn[(round(v.co.x * 1e4), round(v.co.y * 1e4), round(v.co.z * 1e4))]
def g4_over(v):
    """True when G4 fabric lies over (or under) this hoodie vertex: a ray along its normal, out or in, meets the G4
    within COVER_RAY. False in the G4's openings - the zip collar's V, the neckline - where the hoodie must show."""
    global _g4_tree
    if _g4_tree is None:
        b = bmesh.new(); b.from_mesh(g4.data); _g4_tree = BVHTree.FromBMesh(b); b.free()
    n = _pos_normal(v)
    if n.length < 1e-6: return True
    for d in (n, -n):
        hit = _g4_tree.ray_cast(v.co + d * 0.001, d, COVER_RAY)
        if hit[0] is not None: return True
    return False

def covered(v):
    """1 where the G4 covers the hoodie (torso, shoulders, sleeve tops), fading to 0 at the sleeve cut; 0 in the hood
    and wherever no G4 fabric lies over the hoodie (the throat and the collar opening show black hoodie, not skin)."""
    h = hood_w(v)
    t = arm_t(v.co)
    if t is None or t < CUT - 0.015: a = 1.0
    elif t >= CUT: a = 0.0
    else: a = (CUT - t) / 0.015
    hb = h if v.co.y > NECK_Y else 0.0   # behind the neck the bunched hood lies over the G4 (good in VR); in front and
    return a * (1.0 - hb)                # over the shoulders the G4 is on top (user, 3rd VR round)

def project_in(obj, ref_obj, weight):
    """Every vertex of obj that is outside ref_obj (or less than GAP inside) goes to the nearest point of ref_obj's
    surface, GAP inside it - blended by weight(co). A pure function of position, so split seam copies stay together."""
    rbm = bmesh.new(); rbm.from_mesh(ref_obj.data); rbm.normal_update()
    tree = BVHTree.FromBMesh(rbm)
    moved, worst = 0, 0.0
    for v in obj.data.vertices:
        w = weight(v)
        if w <= 0: continue
        loc, nrm, idx, dist = tree.find_nearest(v.co, 0.25)
        if loc is None: continue
        if (v.co - loc).dot(nrm) > -GAP_IN:
            target = loc - nrm * GAP_IN
            d = (target - v.co) * w
            worst = max(worst, d.length)
            v.co += d; moved += 1
    rbm.free(); obj.data.update()
    print(f"project in {obj.name}: moved {moved} verts, max {worst:.4f}")

def project_fill(obj, ref_obj, cov, opn):
    """Tuck the hoodie under the G4: covered vertices go to the nearest G4 surface point GAP_IN inside it (as
    project_in); vertices in a G4 opening (the collar V, the neckline) get the same kind of displacement, filled in
    smoothly from their tucked neighbours, so the hoodie shows recessed in the opening instead of bulging through it.
    Works on welded groups (split seam copies move together)."""
    rbm = bmesh.new(); rbm.from_mesh(ref_obj.data); rbm.normal_update()
    tree = BVHTree.FromBMesh(rbm)
    me = obj.data
    grp, ng = weld_groups(me)
    disp = [None] * ng; known = [False] * ng; unknown = [False] * ng
    for v in me.vertices:
        g = grp[v.index]
        if cov[v.index] > 0 and not known[g]:
            loc, nrm, idx, dist = tree.find_nearest(v.co, 0.25)
            d = Vector()
            if loc is not None and (v.co - loc).dot(nrm) > -GAP_IN:
                d = ((loc - nrm * GAP_IN) - v.co) * cov[v.index]
            disp[g] = d; known[g] = True
    for v in me.vertices:
        g = grp[v.index]
        if opn[v.index] and not known[g]: unknown[g] = True
    for g in range(ng):
        if not known[g] and not unknown[g]: disp[g] = Vector(); known[g] = True   # hood, exposed sleeves: stay put
    rbm.free()
    gn = [set() for _ in range(ng)]
    for e in me.edges:
        a, b = grp[e.vertices[0]], grp[e.vertices[1]]
        if a != b: gn[a].add(b); gn[b].add(a)
    todo = [g for g in range(ng) if unknown[g]]
    for g in todo: disp[g] = Vector()
    for _ in range(80):                                          # Jacobi fill: each open vertex = mean of its neighbours
        new = {}
        for g in todo:
            if gn[g]: new[g] = sum((disp[j] for j in gn[g]), Vector()) / len(gn[g])
        for g, d in new.items(): disp[g] = d
    # in front, ramp the tuck across a band round the collar line so tucked and free fabric meet without spikes
    rep = {}
    for v in me.vertices: rep.setdefault(grp[v.index], v.co.copy())
    ramp = [g for g in range(ng) if rep[g].y < NECK_Y and abs(rep[g].z - COLLAR_Z) < COLLAR_BAND and gn[g]]
    for _ in range(15):
        new = {g: (disp[g] + sum((disp[j] for j in gn[g]), Vector())) / (len(gn[g]) + 1) for g in ramp}
        for g, d in new.items(): disp[g] = d
    print("collar ramp groups", len(ramp))
    worst = 0.0
    for v in me.vertices:
        d = disp[grp[v.index]]
        if d.length > 1e-6: v.co += d; worst = max(worst, d.length)
    me.update()
    print(f"tuck {obj.name}: {sum(known) - sum(1 for g in range(ng) if disp[g].length < 1e-6)} covered groups moved, "
          f"{len(todo)} open groups filled, max {worst:.4f}")

# the hood lies OVER the G4 collar and shoulders; everything else of the hoodie goes UNDER the G4
# split the hood from the tucked torso: drop the band ring between them, so the hood ends in a free edge resting ON
# the G4 (like the hood-only version) and the torso carries on under it - no faces passing through the G4 surface
bm = bmesh.new(); bm.from_mesh(hd.data); bm.verts.ensure_lookup_table()
hw = [hood_w(v) for v in hd.data.vertices]
band = [f for f in bm.faces if f.calc_center_median().y > NECK_Y and (any(0.0 < hw[v.index] < 1.0 for v in f.verts) or (any(hw[v.index] >= 1.0 for v in f.verts) and any(hw[v.index] <= 0.0 for v in f.verts)))]   # behind the neck only
bmesh.ops.delete(bm, geom=band, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.to_mesh(hd.data); bm.free(); hd.data.update()
print("hood split from torso: removed", len(band), "band faces")
push(hd, g4, lambda v: hood_w(v) if v.co.y > NECK_Y else 0.0, inward=False, gap=HOOD_GAP)   # only behind the neck
# decide once, before anything moves (the cover test reads positions and normals): used for the tuck and the weights
BASE = [covered(v) for v in hd.data.vertices]
OVER = [b > 0 and g4_over(v) for v, b in zip(hd.data.vertices, BASE)]
COV = [b if o else 0.0 for b, o in zip(BASE, OVER)]                 # under G4 fabric: projected in
OPEN = [b > 0 and not o and v.co.z < COLLAR_Z for v, b, o in zip(hd.data.vertices, BASE, OVER)]   # a G4 opening below the collar line: sinks with its neighbours
print("open (collar V, neckline) vertices", sum(OPEN))
print("covered vertices", sum(1 for c in COV if c > 0), "of", len(COV))
project_fill(hd, g4, COV, OPEN)

# The tucked parts must bend exactly like the G4 over them, or they poke through when posed (the PCU and the G4 are
# weighted differently). Covered hoodie vertices take the G4's skin weights (interpolated from the nearest G4 face),
# blended by the same covered() factor, so the exposed sleeves and the hood keep their own.
mask = hd.vertex_groups.new(name="_covered")
for v in hd.data.vertices:
    w = COV[v.index] if COV[v.index] > 0 else (BASE[v.index] if OPEN[v.index] else 0.0)
    if w > 0: mask.add([v.index], w, 'REPLACE')
for vg in g4.vertex_groups:
    if vg.name not in hd.vertex_groups: hd.vertex_groups.new(name=vg.name)
dt = hd.modifiers.new("weights_from_g4", 'DATA_TRANSFER')
dt.object = g4
dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}
dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'
dt.layers_vgroup_select_dst = 'NAME'
dt.mix_mode = 'REPLACE'
dt.vertex_group = "_covered"
dt.mix_factor = 1.0
# the armature modifier must not deform the source while transferring; apply the transfer first in the stack
bpy.context.view_layer.objects.active = hd
while hd.modifiers[0] != dt: bpy.ops.object.modifier_move_up(modifier=dt.name)
with bpy.context.temp_override(object=hd, active_object=hd):
    bpy.ops.object.modifier_apply(modifier=dt.name)
hd.vertex_groups.remove(hd.vertex_groups["_covered"])
# renormalise and keep the 4 strongest influences (what the export writes anyway); read by name first, then write
names = {vg.index: vg.name for vg in hd.vertex_groups}
table = [sorted(((names[g.group], g.weight) for g in v.groups if g.weight > 0), key=lambda nw: -nw[1]) for v in hd.data.vertices]
for vg in hd.vertex_groups: vg.remove(range(len(hd.data.vertices)))
for i, ws in enumerate(table):
    ws = ws[:4]; tot = sum(w for _, w in ws)
    for n, w in ws: hd.vertex_groups[n].add([i], w / tot, 'REPLACE')
print("weights: covered hoodie vertices now follow the G4")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(root, "Source", "G4Hoodie_fit.blend"))
print("SAVED")
