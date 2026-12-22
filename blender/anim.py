"""python anim.py <width> <samples> <outdir> [start end step]   --gpu: use the graphics card, --tall: the phone film, --plain: wide film without wall lettering"""
import sys, os, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, perfume as P
N = 134
def ease(t): t = max(0., min(1., t)); return t*t*t*(t*(6*t-15)+10)
def tr(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if f <= b: k = ease((f-a)/(b-a)); mix = lambda x, y: tuple(mix(p, q) for p, q in zip(x, y)) if isinstance(x, tuple) else x+(y-x)*k; return mix(va, vb)
    return keys[-1][1]
def pose(S, f, tall=False):
    up = {'cap':tr([(5,0.),(18,11.),(120,11.),(131,0.)], f), 'pump':tr([(11,0.),(26,15.),(114,15.),(127,0.)], f), 'glass':tr([(17,0.),(33,15.),(109,15.),(122,0.)], f)}
    for n, z in up.items():
        S.g[n].location.z = z
        for o in S.g[n].children: o.hide_render = z > (14.9 if n != 'cap' else 10.9)
    S.void.hide_render = up['glass'] < .04 or up['glass'] > 14.9; S.g['cap'].rotation_euler.z = up['cap']*.12
    w = tr([(8,0.),(16,1.),(122,1.),(130,0.)], f); S.group('word').location.y = w*.4
    for o in S.g['word'].children: o.hide_render = w > .99
    k = tr([(36,0.),(48,1.),(104,1.),(112,0.)], f); on = k > .001; S.full.hide_render = on
    turn = {'top':[(44,0.),(50,-.16),(64,.16),(74,0.)], 'heart':[(63,0.),(69,-.16),(84,.16),(94,0.)], 'base':[(83,0.),(89,-.14),(104,.14),(110,0.)]}
    for i, n in enumerate(('base','heart','top')):
        S.g[n].location.z = (i*2.9-1.24)*k if on else 0.; a = tr(turn[n], f)*k; S.g[n].rotation_euler.z = a
        c, d = {'top':P.TOPC,'heart':P.HEARTC,'base':P.BASEC}[n]; v = S.M[n].node_tree.nodes['dye']; v.inputs[0].default_value = (*(a_+(b_-a_)*k for a_, b_ in zip(P.AMBER[0], c)),1); v.inputs[1].default_value = P.AMBER[1]+(d-P.AMBER[1])*k
        g = S.g['in_'+n]; gk = tr([(38+(2-i)*1.5,0.),(49+(2-i)*1.5,1.),(103,1.),(110,0.)], f); g.location.z = S.g['in_'+n+'_z']+S.g[n].location.z; g.scale = (max(gk,.001),)*3; g.rotation_euler.z = a
        for o in S.g[n].children: o.hide_render = not on
        for o in g.children_recursive: o.hide_render = gk < .01
    P.light(S, *tr([(0,P.MORNING),(50,P.MORNING),(66,P.NOON),(80,P.AFTERNOON),(94,P.DUSK),(106,P.DUSK),(128,P.LAMP)], f))
    if tall: P.camera(S, *tr([(0,(0.,4.7,34.)),(8,(0.,4.7,34.)),(22,(-1.75,4.5,34.)),(40,(-1.85,4.8,33.)),(52,(-2.05,9.4,33.)),(64,(-2.05,9.2,32.)),(71,(-2.05,5.7,33.)),(84,(-2.05,5.5,32.)),(91,(-2.05,2.4,33.)),(104,(-2.05,2.3,32.)),(118,(-1.3,4.6,33.)),(130,(0.,4.7,34.)),(133,(0.,4.7,34.))], f), straight=True)
    else: P.camera(S, *tr([(0,(0.,5.2,47.5)),(14,(0.,5.2,43.)),(33,(0.,4.6,36.)),(42,(0.,6.0,40.)),(52,(-1.7,10.4,22.)),(64,(-1.7,10.25,20.)),(71,(-1.7,5.9,22.)),(84,(-1.7,5.75,20.)),(91,(-1.7,1.55,22.)),(104,(-1.7,1.4,20.)),(116,(0.,4.8,38.)),(129,(0.,5.2,47.)),(133,(0.,5.2,47.5))], f))
def spots(S, tall):
    """Where every ingredient sits in the picture, frame by frame, so the page can point at it."""
    import json; from bpy_extras.object_utils import world_to_camera_view as w2c; from mathutils import Vector; out = {n: [] for n in P.SPOTS}
    for f in range(N):
        pose(S, f, tall); bpy.context.view_layer.update()
        for n, (g, p) in P.SPOTS.items(): e = S.g['in_'+g]; q = w2c(bpy.context.scene, S.cam, e.matrix_world @ (Vector(p)-Vector((0,0,S.g['in_'+g+'_z'])))); out[n].append([round(q.x,4), round(1-q.y,4)])
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src','spots-tall.json' if tall else 'spots.json'),'w'))
if __name__ == '__main__':
    gpu = '--gpu' in sys.argv; tall = '--tall' in sys.argv; plain = tall or '--plain' in sys.argv
    a = [x for x in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]) if x not in ('--gpu','--plain','--tall','--spots')]
    bpy.ops.wm.read_factory_settings(use_empty=True); S = P.build(not plain); W = int(a[0]); P.settings((W, W*2) if tall else (W, W*9//16), int(a[1]), .12 if int(a[1]) < 40 else .03); o = os.path.abspath(a[2]); os.makedirs(o, exist_ok=True)
    if '--spots' in sys.argv: spots(S, tall); sys.exit()
    if gpu:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):
            try: pr.compute_device_type = t; pr.get_devices()
            except Exception: continue
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                bpy.context.scene.cycles.device = 'GPU'; break
    for f in range(*([int(x) for x in a[3:]] or [0, N])):
        p = f"{o}/{'t' if tall else 'p' if plain else 'f'}{f:03d}.png"
        if os.path.exists(p): continue
        t = time.time(); pose(S, f, tall); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); print('done', f, round(time.time()-t,1), flush=True)
