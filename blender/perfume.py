"""Nine to Nine: a perfume bottle, its liquid, and the three layers inside it. Units are centimetres, Z is up, the camera looks along +Y."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); pi, sin, cos = math.pi, math.sin, math.cos

# ---------- materials ----------
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree
def node(t, typ, props=None, **inp):
    n = t.nodes.new(typ)
    for k, v in (props or {}).items(): setattr(n, k, v)
    for k, v in inp.items(): n.inputs[k.replace('_', ' ')].default_value = v
    return n
def bump(t, b, scale, dist, detail=4, vec=None, typ='ShaderNodeTexNoise'):
    tc = node(t, 'ShaderNodeTexCoord'); mp = node(t, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = vec or (1,1,1); n = node(t, typ); n.inputs['Scale'].default_value = scale
    if typ == 'ShaderNodeTexNoise': n.inputs['Detail'].default_value = detail
    t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], n.inputs['Vector']); bp = node(t, 'ShaderNodeBump', Distance=dist); t.links.new(n.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal']); return n
def solid(name, col, rough=.5, metal=0., bmp=None, **k):
    m, t = mat(name); b = node(t, 'ShaderNodeBsdfPrincipled', Base_Color=(*col,1), Roughness=rough, Metallic=metal, **k); o = node(t, 'ShaderNodeOutputMaterial'); t.links.new(b.outputs[0], o.inputs[0])
    if bmp: bump(t, b, *bmp)
    return m
def two(name, a, b_, scale, vec, rough=.5, dist=.03, **k):
    m, t = mat(name); b = node(t, 'ShaderNodeBsdfPrincipled', Roughness=rough, **k); o = node(t, 'ShaderNodeOutputMaterial'); n = bump(t, b, scale, dist, 6, vec); r = node(t, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65; r.color_ramp.elements[0].color = (*a,1); r.color_ramp.elements[1].color = (*b_,1); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Base Color']); t.links.new(b.outputs[0], o.inputs[0]); return m
def clear(name, ior, col=(1,1,1), absorb=None, density=0., rough=0., shadow=(1,1,1)):
    """Refracts for the eye, lets light through for shadows, and colours light by how much liquid it crosses."""
    m, t = mat(name); g = node(t, 'ShaderNodeBsdfGlass', Color=(*col,1), IOR=ior, Roughness=rough); tr = node(t, 'ShaderNodeBsdfTransparent', Color=(*shadow,1)); lp = node(t, 'ShaderNodeLightPath'); mx = node(t, 'ShaderNodeMixShader'); o = node(t, 'ShaderNodeOutputMaterial')
    mm = node(t, 'ShaderNodeMath', {'operation':'MAXIMUM'}); t.links.new(lp.outputs['Is Shadow Ray'], mm.inputs[0]); t.links.new(lp.outputs['Is Diffuse Ray'], mm.inputs[1]); t.links.new(mm.outputs[0], mx.inputs[0]); t.links.new(g.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
    if absorb: v = node(t, 'ShaderNodeVolumeAbsorption', Color=(*absorb,1), Density=density); v.name = 'dye'; t.links.new(v.outputs[0], o.inputs['Volume'])
    return m
AMBER = ((.98,.50,.07), .62); TOPC, HEARTC, BASEC = ((.93,.86,.16), .50), ((.98,.46,.38), .42), ((.72,.24,.04), .62)
PINK = (.70,.36,.31)

# ---------- shapes ----------
class Scene:
    def __init__(s): s.col = bpy.context.scene.collection; s.g = {}
    def group(s, n):
        if n not in s.g: e = bpy.data.objects.new(n, None); s.col.objects.link(e); s.g[n] = e
        return s.g[n]
    def put(s, me, m, g, loc=(0,0,0), rot=(0,0,0), angle=40):
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); me.materials.append(m); o = bpy.data.objects.new(me.name, me); s.col.objects.link(o); o.parent = s.group(g); o.location = loc; o.rotation_euler = rot; return o
    def loft(s, rings, m, g, N=128, name='loft', **k):   # ring = (half width, half depth, squareness, z)
        v, f = [], []
        for hx, hy, n, z in rings:
            for i in range(N): a = i/N*2*pi; c, q = cos(a), sin(a); v.append((hx*math.copysign(abs(c)**(2/n), c), hy*math.copysign(abs(q)**(2/n), q), z))
        for r in range(len(rings)-1):
            for i in range(N): j = (i+1) % N; f.append((r*N+i, r*N+j, (r+1)*N+j, (r+1)*N+i))
        f += [tuple(range(N))[::-1], tuple((len(rings)-1)*N+i for i in range(N))]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); return s.put(me, m, g, **k)
def rounded(hx, hy, n, z0, z1, r0, r1, K=9):
    R = []
    for i in range(K+1): a = i/K*pi/2; R.append((hx-r0+r0*sin(a), hy-r0+r0*sin(a), n, z0+r0-r0*cos(a)))
    for i in range(K+1): a = i/K*pi/2; R.append((hx-r1+r1*cos(a), hy-r1+r1*cos(a), n, z1-r1+r1*sin(a)))
    return R
def egg(z): t = min(1, abs((z-4.25)/3.05)); return max(1e-3, 1-t**2.5)**(1/2.5)
EX, EY, EN = 2.28, 1.12, 2.35
def eggrings(z0, z1, r=0., K=30):
    out = []
    for i in range(K+1):
        u = i/K; z = z0+(z1-z0)*(.5-.5*cos(pi*u)); d = min(z-z0, z1-z); ins = 0
        if r and ((z-z0 < r and z0 > 1.5) or z1-z < r): d2 = (z1-z if z1-z < r else z-z0); ins = r-math.sqrt(max(0, r*r-(r-d2)**2))
        e = egg(z); out.append((max(.001, EX*e-ins), max(.001, EY*e-ins), EN, z))
    return out
CUTS = [1.24, 3.25, 5.05, 6.55]

def build(word=True):
    S = Scene(); M = S.M = {}
    M['glass'] = clear('glass', 1.5, (.985,.99,.99)); M['void'] = clear('void', .667); M['liquid'] = clear('liquid', 1.36, absorb=AMBER[0], density=AMBER[1])
    for n in ('top','heart','base'): M[n] = clear(n, 1.36, absorb=AMBER[0], density=AMBER[1])
    M['lacquer'] = solid('lacquer', (.24,.006,.010), .14, Coat_Weight=1., Coat_Roughness=.03); M['steel'] = solid('steel', (.72,.70,.68), .16, 1.); M['tube'] = clear('tube', 1.12, (.96,.97,.97)); M['plastic'] = solid('plastic', (.75,.72,.68), .3)
    M['set'] = solid('set', PINK, .82, 0., (7., .012, 6)); M['word'] = solid('word', (.36,.010,.014), .55)
    # glass block, thick at the foot
    S.loft(rounded(3.05, 1.72, 5.2, 0, 8.2, .22, .55), M['glass'], 'glass', 176, 'bottle'); S.loft([(1.0,1.0,2,8.12),(1.0,1.0,2,8.2),(.82,.82,2,8.26),(.82,.82,2,9.0),(.74,.74,2,9.08)], M['glass'], 'glass', 72, 'neck')
    S.loft(eggrings(CUTS[3]+.02, 7.26, 0, 14)[:-1]+[(.42,.42,2,7.32),(.42,.42,2,8.95)], M['void'], 'glass', 96, 'air'); S.void = S.loft(eggrings(CUTS[0], CUTS[3]+.01), M['void'], 'glass', 128, 'hollow')
    S.full = S.loft(eggrings(CUTS[0]+.012, CUTS[3], .05), M['liquid'], 'liquid', 160, 'liquid')
    for i, n in enumerate(('base','heart','top')): S.loft(eggrings(CUTS[i]+.012, CUTS[i+1]-.012, .09), M[n], n, 160, n)
    # pump
    S.loft([(.98,.98,2,8.28),(1.02,1.02,2,8.32),(1.02,1.02,2,9.02),(.96,.96,2,9.1),(.4,.4,2,9.14),(.36,.36,2,9.5),(.36,.36,2,9.55)], M['steel'], 'pump', 80, 'collar'); S.loft(rounded(.62,.62,2,9.5,10.35,.05,.12,5), M['steel'], 'pump', 72, 'button'); S.loft([(.075,.075,2,9.92),(.075,.075,2,9.98)], M['plastic'], 'pump', 24, 'hole', loc=(0,-10.55,9.95), rot=(pi/2,0,0)) if 0 else None
    S.loft([(.34,.34,2,7.35),(.36,.36,2,7.4),(.36,.36,2,8.6)], M['plastic'], 'pump', 40, 'chamber'); S.loft([(.115,.115,2,1.62),(.115,.115,2,7.4)], M['tube'], 'pump', 28, 'dip')
    # cap: a lacquered pebble
    cap = []
    for i in range(25): a = i/24*pi/2; cap.append((1.52*cos(a)**.42 if i < 24 else .01, 1.3*cos(a)**.42 if i < 24 else .01, 2.5, 8.75+2.05*sin(a)**1.05))
    S.loft([(1.30,1.08,2.5,8.34),(1.42,1.20,2.5,8.38),(1.50,1.28,2.5,8.5)]+cap, M['lacquer'], 'cap', 128, 'cap')
    ingredients(S); room(S, word); return S

def ribbon(pts, w, th):   # strip of peel following (position, across, up)
    v, f = [], []
    for p, ac, up in pts:
        for a, b in ((-w,-th),(w,-th),(w,th),(-w,th)): v.append(p+ac*a+up*b)
    for i in range(len(pts)-1):
        for k in range(4): f.append((i*4+k, i*4+(k+1)%4, i*4+4+(k+1)%4, i*4+4+k))
    f += [(3,2,1,0), tuple(len(v)-4+k for k in range(4))]; me = bpy.data.meshes.new('peel'); me.from_pydata(v, [], f); return me
def blob(r, sq=(1,1,1), amp=.2, fr=1.2, seed=0, sub=4, chunky=False):
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1)
    for q in b.verts:
        n = q.co.normalized()
        if chunky: m = max(abs(n.x), abs(n.y), abs(n.z)); n = n*(.35+.65/m*.75)
        k = 1+amp*noise.noise(n*fr+Vector((seed*3.1,seed,0))); q.co = Vector((n.x*sq[0], n.y*sq[1], n.z*sq[2]))*r*k
    me = bpy.data.meshes.new('blob'); b.to_mesh(me); b.free(); return me
def ingredients(S):
    R = random.Random(5); M = S.M
    M['peel'] = solid('peel', (.50,.60,.04), .35, 0., (9., .05, 2), Subsurface_Weight=.2, Subsurface_Radius=(.2,.2,.05)); M['pepper'] = two('pepper', (.55,.05,.05), (.85,.22,.20), 5, (1,1,1), .5, .05)
    M['petal'] = solid('petal', (.72,.06,.12), .5, 0., (3., .05, 3), Subsurface_Weight=.12, Subsurface_Radius=(.4,.1,.1)); M['wood'] = two('wood', (.045,.016,.008), (.24,.10,.045), 3.2, (1,1,.16), .65, .10); M['resin'] = solid('resin', (.85,.30,.03), .1, 0., Transmission_Weight=.55, IOR=1.5); M['pod'] = two('pod', (.018,.009,.006), (.06,.028,.016), 5, (2,2,2), .3, .02)
    # top: a curl of bergamot peel and pink pepper
    c = Vector((0,0,5.72)); pts = []
    for i in range(121):
        t = i/120; a = t*2*pi*1.75-.6; x = (t-.5)*2.5; p = c+Vector((x, .42*sin(a), .36*cos(a))); T = Vector((2.5/(2*pi*1.75), .42*cos(a), -.36*sin(a))).normalized(); up = Vector((0, sin(a), cos(a))); ac = T.cross(up).normalized(); pts.append((p, ac*(.55+.45*sin(pi*t)), up))
    S.put(ribbon(pts, .25, .035), M['peel'], 'in_top', angle=60)
    for x, y, z in ((-1.5,-.2,5.45),(1.45,.1,5.5),(1.15,-.45,6.05),(-1.0,.35,6.1),(.2,-.62,5.42),(-.55,-.6,5.55),(1.75,-.1,5.35),(-1.25,-.35,5.95)): S.put(blob(.155, amp=.12, fr=3, seed=x, sub=3), M['pepper'], 'in_top', (x,y,z), angle=80)
    # heart: a rose, a few loose petals, and cloves
    def patch(fn, n=16, m=12):
        v = [fn(a/n*2-1, b_/m) for a in range(n+1) for b_ in range(m+1)]; f = [(a*(m+1)+c, (a+1)*(m+1)+c, (a+1)*(m+1)+c+1, a*(m+1)+c+1) for a in range(n) for c in range(m)]; me = bpy.data.meshes.new('petal'); me.from_pydata(v, [], f); return me
    rose = bpy.data.objects.new('rose', None); S.col.objects.link(rose); rose.parent = S.group('in_heart'); rose.location = (-.72,-.02,3.86); rose.rotation_euler = (math.radians(52), math.radians(-10), .3); K = 21
    for i in range(K):
        q = i/(K-1); ph = i*2.399; r0 = .05+.30*q**.9; hh = .60-.16*q; op = q**1.6; ww = 1.55-.45*q
        def fn(u, v, r0=r0, hh=hh, op=op, ww=ww, ph=ph, i=i):
            edge = 1-.30*abs(u)**2.6-.05*cos(u*3+i); vv = v*edge; r = r0*(.35+.65*min(1,vv*2.2)**.6)+op*.44*vv**2.1+.06*op*max(0,vv-.72)/.28+.02*sin(u*4+i)*vv; a_ = ph+u*ww*(.45+.55*min(1,vv*2)); return (r*cos(a_), r*sin(a_), hh*vv*(1-.42*op*vv)-.10*op*max(0,vv-.75))
        o = S.put(patch(fn), M['petal'], 'in_heart', angle=180); o.parent = rose; so = o.modifiers.new('t','SOLIDIFY'); so.thickness = .012
    for x, y, z, sz, rt in ((.95,-.25,4.62,.40,(1.1,.4,.5)),(1.55,.1,3.85,.38,(.5,-.5,2.2)),(.62,-.45,3.62,.34,(1.9,.3,4.0)),(-1.72,.1,4.45,.30,(1.2,.9,1.2))):
        def fl(u, v, sz=sz): w = (1-abs(2*v-1.15)**2.3*.72); return (u*sz*max(.12,w), sz*(2*v-1)*1.05-.10*sz*(1-abs(u))*(v > .9), sz*(.42*u*u+.38*(v-.4)**2+.05*sin(5*u+3*v)))
        o = S.put(patch(fl,18,18), M['petal'], 'in_heart', (x,y,z), rt, 180); so = o.modifiers.new('t','SOLIDIFY'); so.thickness = .012
    M['clove'] = two('clove', (.055,.018,.008), (.17,.062,.026), 7, (1,1,.5), .6, .03)
    for x, y, z, rt in ((.42,-.5,4.38,(.5,.9,0)),(1.22,-.35,4.22,(-.4,-1.0,.6)),(1.75,-.1,4.55,(1.2,.3,1)),(.95,-.5,3.55,(.2,1.5,.3)),(.25,-.62,3.55,(-.6,.5,2)),(-1.55,-.45,3.60,(.3,-1.2,1))):
        e = bpy.data.objects.new('clove', None); S.col.objects.link(e); e.parent = S.group('in_heart'); e.location = (x,y,z); e.rotation_euler = rt
        for me in [None]:
            o = S.loft([(.02,.02,2,-.30),(.045,.045,2.4,-.28),(.055,.055,2.6,-.1),(.075,.075,2.6,.06),(.085,.085,2.8,.14),(.05,.05,2,.17)], M['clove'], 'in_heart', 24, 'stem'); o.parent = e; o = S.put(blob(.072, amp=.06, fr=3, seed=x, sub=3), M['clove'], 'in_heart', (0,0,.20)); o.parent = e
            for k in range(4): o = S.loft([(.045,.022,2,0),(.036,.018,2,.07),(.004,.004,2,.14)], M['clove'], 'in_heart', 12, 'sepal', loc=(.066*cos(k*pi/2),.066*sin(k*pi/2),.13), rot=(0,.75,0)); o.rotation_euler = (0,.75,0); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix.Rotation(k*pi/2,3,'Z').to_quaternion() @ Matrix.Rotation(.75,3,'Y').to_quaternion(); o.parent = e
    # base: oud chips, amber tears, vanilla
    for x, y, z, r, s in ((-1.15,.1,2.35,.42,1),(-.35,-.25,2.1,.46,2),(.55,.2,2.45,.44,3),(1.2,-.1,2.3,.36,4),(.15,.1,2.85,.34,5),(-.75,-.1,2.9,.30,6)): S.put(blob(r, (1.25,.62,.72), .42, 1.7, s, 4, True), M['wood'], 'in_base', (x,y,z), (s*1.1,s*.7,s*2.3), 25)
    for x, y, z, r in ((.95,-.45,2.75,.17),(-1.5,-.1,2.75,.15),(.1,-.55,2.55,.15),(1.55,.05,2.75,.13),(-.6,-.5,2.5,.12)): S.put(blob(r, (1,1,1.25), .2, 1.4, x), M['resin'], 'in_base', (x,y,z))
    for j, (x0, sg) in enumerate(((-1.55,1),(1.5,-1))):
        cu = bpy.data.curves.new('pod','CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .062; cu.bevel_resolution = 4; cu.use_fill_caps = True; sp = cu.splines.new('POLY'); sp.points.add(40)
        for i, q in enumerate(sp.points): t = i/40; q.co = (x0+sg*t*2.6, .45-j*.9+.15*sin(t*3), 2.05+j*.25+.75*t*(1-.3*t)+.12*sin(t*5), 1); q.radius = .35+.65*sin(pi*min(1,max(0,t*.94+.03)))**.4
        t_ = bpy.data.objects.new('t',cu); S.col.objects.link(t_); me = bpy.data.meshes.new_from_object(t_.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t_); S.put(me, M['pod'], 'in_base')
    for n, z in (('in_top',5.75),('in_heart',4.15),('in_base',2.4)):   # let each cluster grow from its own middle
        g = S.g[n]
        for o in g.children: o.location.z -= z
        S.g[n+'_z'] = z
# where each label should point, in the bottle's own space
SPOTS = {'bergamot':('top',(.42,-.35,5.98)), 'pepper':('top',(-1.5,-.2,5.45)), 'rose':('heart',(-.72,-.45,4.30)), 'clove':('heart',(1.22,-.35,4.22)), 'oud':('base',(-.35,-.55,2.05)), 'amber':('base',(.95,-.55,2.75)), 'vanilla':('base',(-1.05,.1,2.42))}
def room(S, word):
    M = S.M; R = S.put
    prof = [(-60,0),(9,0)]+[(9+4*sin(a),4-4*cos(a)) for a in [i/14*pi/2 for i in range(1,15)]]+[(13,60)]; v, f = [], []
    for x in (-70,70): v += [(x,y,z) for y, z in prof]
    n = len(prof); f = [(i,i+1,n+i+1,n+i) for i in range(n-1)]; me = bpy.data.meshes.new('cove'); me.from_pydata(v, [], f); R(me, M['set'], 'room', (0,0,-1.6))
    S.loft(rounded(5.0, 3.6, 3.2, -1.6, 0, .02, .16), M['set'], 'room', 160, 'plinth')
    fnt = bpy.data.fonts.load(os.path.join(HERE,'wall.ttf'))
    # on the glass: "to" when the wall carries the two nines, the full "9 to 9" mark when it does not
    for body, size, x, z in ((('to',3.5,0,3.55),) if word else (('9',3.3,-1.12,3.3),('to',1.15,0,3.62),('9',3.3,1.12,3.3))):
        cu = bpy.data.curves.new('mark','FONT'); cu.body = body; cu.font = fnt; cu.size = size; cu.offset = .018; cu.extrude = .012; cu.align_x = 'CENTER'; o = bpy.data.objects.new('mark',cu); S.col.objects.link(o); cu.materials.append(M['word']); o.rotation_euler = (pi/2,0,0); o.location = (x,-1.735,z); o.parent = S.group('glass')
    if word:
        fnt = bpy.data.fonts.load(os.path.join(HERE,'wall.ttf'))
        for txt, x, al in (('Nine',-2.7,'RIGHT'),('Nine',3.0,'LEFT')):
            cu = bpy.data.curves.new(txt,'FONT'); cu.body = txt; cu.font = fnt; cu.size = 6.7; cu.extrude = .12; cu.bevel_depth = .02; cu.align_x = al; cu.space_character = .97; o = bpy.data.objects.new(txt,cu); S.col.objects.link(o); cu.materials.append(M['word']); o.rotation_euler = (pi/2,0,0); o.location = (x,12.9,2.6); o.parent = S.group('word')
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; S.world = w.node_tree.nodes['Background']
    def area(n, loc, size, look=(0,0,4)): l = bpy.data.lights.new(n,'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; o = bpy.data.objects.new(n,l); S.col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return l
    S.fill = area('fill', (4,-46,30), (44,26)); S.rim = area('rim', (-26,4,14), (3,26)); S.rim2 = area('rim2', (24,6,16), (2.2,24))
    s_ = bpy.data.lights.new('sun','SUN'); s_.angle = math.radians(.7); S.sun = bpy.data.objects.new('sun', s_); S.col.objects.link(S.sun)
    # a window for the sun to come through: four panes in a dark board
    b = bmesh.new(); me = bpy.data.meshes.new('gobo'); W, H, bar = 7.2, 10.5, .55; X = [-60,-W,-bar/2,bar/2,W,60]; Z = [-60,-H,-bar/2,bar/2,H,60]; vs = {(i,j): b.verts.new((X[i],0,Z[j])) for i in range(6) for j in range(6)}
    for i in range(5):
        for j in range(5):
            if (i in (1,3)) and (j in (1,3)): continue
            b.faces.new([vs[i,j],vs[i+1,j],vs[i+1,j+1],vs[i,j+1]])
    b.to_mesh(me); b.free(); S.gobo = bpy.data.objects.new('gobo', me); S.col.objects.link(S.gobo); S.gobo.visible_camera = S.gobo.visible_glossy = S.gobo.visible_transmission = S.gobo.visible_diffuse = False; me.materials.append(solid('gobo',(0,0,0),1))
    cd = bpy.data.cameras.new('cam'); S.cam = bpy.data.objects.new('cam', cd); S.col.objects.link(S.cam); sc.camera = S.cam; cd.lens = 60; cd.sensor_width = 36
def light(S, az, el, sun, suncol, fill, fillcol, rim, world):
    """az: where the sun comes from (minus = left), el: how high. Aimed so the window falls on the bottle."""
    a, e = math.radians(az), math.radians(el); d = Vector((sin(a)*cos(e), -cos(a)*cos(e), sin(e))); S.sun.rotation_euler = d.to_track_quat('Z','Y').to_euler(); S.sun.data.energy = sun; S.sun.data.color = suncol; S.gobo.location = Vector((.8,4,5.2))+d*42; S.gobo.rotation_euler = (d).to_track_quat('-Y','Z').to_euler()
    S.fill.energy = fill; S.fill.color = fillcol; S.rim.energy = S.rim2.energy = rim; S.world.inputs[0].default_value = (*world,1); S.world.inputs[1].default_value = 1
def camera(S, x, z, dist, stop=None, straight=False):
    S.cam.location = (x if straight else 0, -dist, z+dist*.055); S.cam.rotation_euler = (Vector((x,0,z))-S.cam.location).to_track_quat('-Z','Y').to_euler(); S.cam.data.dof.use_dof = bool(stop)
    if stop: S.cam.data.dof.focus_distance = dist-1; S.cam.data.dof.aperture_fstop = stop
def settings(res, spp, thr):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 11; c.transmission_bounces = 11; c.glossy_bounces = 5; c.diffuse_bounces = 2; c.transparent_max_bounces = 24; c.volume_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.use_persistent_data = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 15
# one day of light: (sun side, height, strength, colour, fill, fill colour, edge lights, room colour)
MORNING = (-42, 30, 6.0, (1,.94,.84), 4600, (1,.95,.92), 1900, (.22,.18,.18)); NOON = (-6, 40, 5.4, (1,.88,.72), 3000, (1,.86,.80), 1700, (.15,.09,.09))
AFTERNOON = (36, 24, 4.8, (1,.70,.42), 1600, (1,.74,.66), 1500, (.085,.035,.04)); DUSK = (46, 32, 1.75, (.46,.54,1.), 1700, (.66,.60,1.), 2300, (.045,.034,.082)); LAMP = (38, 19, 3.3, (1,.52,.27), 620, (.62,.50,.95), 1300, (.030,.018,.042))
