"""Cycles materials for the profile assembly. All colours are linear."""
import bpy, os, glob
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets","tex")
BEVEL = dict(wax_white=0.16, lime=0.10, blue_plastic=0.10, terrazzo=0.05, glass_red=0.035, pink_frost=0.08, cream=0.08, cream_speck=0.10,
             concrete=0.03, olive_dark=0.08, red_matte=0.07, glitter_green=0.08, khaki=0.08, glass_blue=0.03, glass_violet=0.03,
             alu_blast=0.035, alu_copper=0.035, alu_satin=0.04, anod_violet=0.045, anod_violet2=0.045, irid=0.06, anod_dark=0.04)
def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']
def _set(b, **kw):
    for k,v in kw.items():
        if k in b.inputs: b.inputs[k].default_value = v
        else: print('no input', k)
def N(nt, t): return nt.nodes.new(t)
def obj(nt): return N(nt,'ShaderNodeTexCoord').outputs['Object']
def grain(nt, b, scale=45.0, bump=0.5, dist=0.012, rough_var=0.0, val_var=0.0, base=None, rough=None):
    """bead-blast grain: bump + optional roughness / value variation"""
    co = obj(nt); n = N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 3.0; n.inputs['Roughness'].default_value = 0.7
    nt.links.new(co, n.inputs['Vector'])
    bp = N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = dist
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if rough_var and rough is not None:
        mr = N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7; mr.inputs[3].default_value = rough-rough_var; mr.inputs[4].default_value = rough+rough_var
        nt.links.new(n.outputs['Fac'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    if val_var and base is not None:
        mx = N(nt,'ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value = (*[c*(1-val_var) for c in base],1); mx.inputs['B'].default_value = (*[min(1,c*(1+val_var)) for c in base],1)
        nt.links.new(n.outputs['Fac'], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return n
def simple(name, col, rough=0.5, metal=0.0, **kw):
    m, nt, b = _mat(name); _set(b, **{'Base Color':(*col,1), 'Roughness':rough, 'Metallic':metal}); _set(b, **kw); return m
def blasted(name, col, rough=0.45, scale=45.0, bump=0.5, val=0.12, sparkle=0.30):
    """bead-blasted metal: coarse grain bump + a fine layer that jitters value, roughness and normal (the glittery speckle of the source)"""
    m, nt, b = _mat(name); _set(b, **{'Base Color':(*col,1), 'Roughness':rough, 'Metallic':1.0}); co = obj(nt)
    n1 = N(nt,'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = scale; n1.inputs['Detail'].default_value = 3.0; n1.inputs['Roughness'].default_value = 0.7; nt.links.new(co, n1.inputs['Vector'])
    n2 = N(nt,'ShaderNodeTexWhiteNoise'); n2.noise_dimensions = '3D'
    sn = N(nt,'ShaderNodeVectorMath'); sn.operation = 'SNAP'; sn.inputs[1].default_value = (0.012,0.012,0.012); nt.links.new(co, sn.inputs[0]); nt.links.new(sn.outputs[0], n2.inputs['Vector'])
    hs = N(nt,'ShaderNodeMath'); hs.operation = 'MULTIPLY_ADD'; hs.inputs[1].default_value = 0.8; nt.links.new(n2.outputs['Value'], hs.inputs[0]); nt.links.new(n1.outputs['Fac'], hs.inputs[2])
    bp = N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.012
    nt.links.new(hs.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    mr = N(nt,'ShaderNodeMapRange'); mr.inputs[3].default_value = rough-0.16; mr.inputs[4].default_value = rough+0.14; nt.links.new(n2.outputs['Value'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    v1 = N(nt,'ShaderNodeMapRange'); v1.inputs[1].default_value = 0.3; v1.inputs[2].default_value = 0.7; v1.inputs[3].default_value = 1-val; v1.inputs[4].default_value = 1+val; nt.links.new(n1.outputs['Fac'], v1.inputs[0])
    v2 = N(nt,'ShaderNodeMapRange'); v2.inputs[3].default_value = 1-sparkle; v2.inputs[4].default_value = 1+sparkle; nt.links.new(n2.outputs['Value'], v2.inputs[0])
    mu = N(nt,'ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(v1.outputs[0], mu.inputs[0]); nt.links.new(v2.outputs[0], mu.inputs[1])
    mx = N(nt,'ShaderNodeVectorMath'); mx.operation = 'SCALE'; mx.inputs[0].default_value = col; nt.links.new(mu.outputs[0], mx.inputs['Scale']); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
    return m
def scan(name, folder, lo, hi, scale=0.25, lum=(0.2,0.8), rough=None, bump=0.6, dist=0.03, sss=0.0, radius=(0.5,0.4,0.3)):
    """photoscanned PBR set (ambientCG, CC0) box-projected in object space; its luminance is remapped onto the source's two colours lo..hi"""
    m, nt, b = _mat(name); co = obj(nt)
    mp = N(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,scale,scale); nt.links.new(co, mp.inputs['Vector'])
    def img(suffix, colorspace):
        f = glob.glob(os.path.join(TEX, folder, f'*_{suffix}.jpg'))
        if not f: return None
        t = N(nt,'ShaderNodeTexImage'); t.image = bpy.data.images.load(f[0]); t.image.colorspace_settings.name = colorspace; t.projection = 'BOX'; t.projection_blend = 0.25
        nt.links.new(mp.outputs[0], t.inputs['Vector']); return t
    c = img('Color','sRGB'); r = img('Roughness','Non-Color'); d = img('Displacement','Non-Color')
    bw = N(nt,'ShaderNodeRGBToBW'); nt.links.new(c.outputs['Color'], bw.inputs[0])
    mr = N(nt,'ShaderNodeMapRange'); mr.inputs[1].default_value = lum[0]; mr.inputs[2].default_value = lum[1]; nt.links.new(bw.outputs[0], mr.inputs[0])
    mix = N(nt,'ShaderNodeMix'); mix.data_type='RGBA'; mix.inputs['A'].default_value = (*lo,1); mix.inputs['B'].default_value = (*hi,1)
    nt.links.new(mr.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    if rough is not None: _set(b, Roughness=rough)
    elif r is not None: nt.links.new(r.outputs['Color'], b.inputs['Roughness'])
    if d is not None and bump:
        bp = N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = dist
        nt.links.new(d.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if sss: _set(b, **{'Subsurface Weight':sss, 'Subsurface Radius':radius, 'Subsurface Scale':0.25})
    return m
def gradient(name, stops, axis, scale, offset, rough=0.35, metal=1.0, grain_bump=0.0, blotch=None):
    m, nt, b = _mat(name); _set(b, Roughness=rough, Metallic=metal)
    geo = N(nt,'ShaderNodeNewGeometry'); dot = N(nt,'ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; dot.inputs[1].default_value = axis
    mul = N(nt,'ShaderNodeMath'); mul.operation='MULTIPLY_ADD'; mul.inputs[1].default_value = scale; mul.inputs[2].default_value = offset
    ramp = N(nt,'ShaderNodeValToRGB'); r = ramp.color_ramp
    while len(r.elements) < len(stops): r.elements.new(0.5)
    for el,(pos,col) in zip(r.elements, stops): el.position = pos; el.color = (*col,1)
    r.interpolation = 'B_SPLINE'
    nt.links.new(geo.outputs['Position'], dot.inputs[0]); nt.links.new(dot.outputs['Value'], mul.inputs[0]); nt.links.new(mul.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    if blotch is not None:                                    # (colour, noise scale, lo, hi): large soft stains
        bn = N(nt,'ShaderNodeTexNoise'); bn.inputs['Scale'].default_value = blotch[1]; bn.inputs['Detail'].default_value = 1.0; nt.links.new(geo.outputs['Position'], bn.inputs['Vector'])
        bm = N(nt,'ShaderNodeMapRange'); bm.interpolation_type='SMOOTHSTEP'; bm.inputs[1].default_value = blotch[2]; bm.inputs[2].default_value = blotch[3]; nt.links.new(bn.outputs['Fac'], bm.inputs[0])
        bx = N(nt,'ShaderNodeMix'); bx.data_type='RGBA'; bx.inputs['B'].default_value = (*blotch[0],1)
        nt.links.new(bm.outputs[0], bx.inputs['Factor']); nt.links.new(ramp.outputs[0], bx.inputs['A']); nt.links.new(bx.outputs['Result'], b.inputs['Base Color'])
    if grain_bump: grain(nt, b, 60.0, grain_bump, 0.008)
    return m
def chips(name, base, chip, scale=7.0, amount=0.45, rough=0.8, bump=0.35, fine=0.0, sss=0.0, **kw):
    """stone / foam with irregular chips of varied size (two voronoi scales broken up by noise)"""
    m, nt, b = _mat(name); _set(b, Roughness=rough); _set(b, **kw); co = obj(nt)
    warp = N(nt,'ShaderNodeTexNoise'); warp.inputs['Scale'].default_value = scale*0.6; warp.inputs['Detail'].default_value = 2.0; nt.links.new(co, warp.inputs['Vector'])
    add = N(nt,'ShaderNodeVectorMath'); add.operation='ADD'; sc = N(nt,'ShaderNodeVectorMath'); sc.operation='SCALE'; sc.inputs['Scale'].default_value = 0.35
    nt.links.new(warp.outputs['Color'], sc.inputs[0]); nt.links.new(co, add.inputs[0]); nt.links.new(sc.outputs[0], add.inputs[1])
    tot = None
    for s,th in ((scale, 0.16*amount/0.45), (scale*2.3, 0.13*amount/0.45)):
        v = N(nt,'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = s; v.inputs['Randomness'].default_value = 1.0; nt.links.new(add.outputs[0], v.inputs['Vector'])
        gate = N(nt,'ShaderNodeMath'); gate.operation='GREATER_THAN'; gate.inputs[1].default_value = 0.30; nt.links.new(v.outputs['Color'], gate.inputs[0])   # only some cells carry a chip
        lt = N(nt,'ShaderNodeMath'); lt.operation='LESS_THAN'; lt.inputs[1].default_value = th; nt.links.new(v.outputs['Distance'], lt.inputs[0])
        mu = N(nt,'ShaderNodeMath'); mu.operation='MULTIPLY'; nt.links.new(gate.outputs[0], mu.inputs[0]); nt.links.new(lt.outputs[0], mu.inputs[1])
        if tot is None: tot = mu
        else:
            mx = N(nt,'ShaderNodeMath'); mx.operation='MAXIMUM'; nt.links.new(tot.outputs[0], mx.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs[1]); tot = mx
    mix = N(nt,'ShaderNodeMix'); mix.data_type='RGBA'; mix.inputs['A'].default_value = (*base,1); mix.inputs['B'].default_value = (*chip,1)
    nt.links.new(tot.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    n = N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 70.0 if not fine else fine; n.inputs['Detail'].default_value = 4.0; nt.links.new(co, n.inputs['Vector'])
    h = N(nt,'ShaderNodeMath'); h.operation='SUBTRACT'; nt.links.new(n.outputs['Fac'], h.inputs[0]); nt.links.new(tot.outputs[0], h.inputs[1])
    bp = N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(h.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if sss: _set(b, **{'Subsurface Weight':sss, 'Subsurface Radius':(0.5,0.5,0.5), 'Subsurface Scale':0.25})
    return m
def soft(name, col, rough=0.9, bump=0.25, scale=70.0, sss=0.0, radius=(0.5,0.4,0.3), sss_scale=0.25, val=0.0, **kw):
    """matte plaster / rubber / wax: diffuse with fine pore bump and optional subsurface"""
    m, nt, b = _mat(name); _set(b, **{'Base Color':(*col,1), 'Roughness':rough}); _set(b, **kw)
    grain(nt, b, scale, bump, 0.01, val_var=val, base=col)
    if sss: _set(b, **{'Subsurface Weight':sss, 'Subsurface Radius':radius, 'Subsurface Scale':sss_scale})
    return m
def marble(name, a, c, scale=3.0, rough=0.45):
    m, nt, b = _mat(name); _set(b, Roughness=rough); co = obj(nt)
    n = N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6.0; n.inputs['Distortion'].default_value = 1.6; nt.links.new(co, n.inputs['Vector'])
    ramp = N(nt,'ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.38; ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[0].color = (*a,1); ramp.color_ramp.elements[1].color = (*c,1)
    nt.links.new(n.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    _set(b, **{'Subsurface Weight':0.15, 'Subsurface Radius':(0.2,0.3,0.2), 'Subsurface Scale':0.2}); return m
def glass(name, absorb, density, rough=0.0, ior=1.47, tint=(1,1,1), film=0.0, glow=None, top=None, disp=0.0, topglow=None):
    """glass. glow=(col,strength): downward faces emit, so looking down the column is bright (the source glass reads lighter through its top).
    top=colour tint for upward faces. disp>0: three tinted glass lobes with spread IOR (fake dispersion)."""
    m, nt, b = _mat(name); _set(b, **{'Base Color':(*tint,1), 'Roughness':rough, 'IOR':ior, 'Transmission Weight':1.0})
    if film: _set(b, **{'Thin Film Thickness':film, 'Thin Film IOR':1.8})
    out = nt.nodes['Material Output']
    geo = N(nt,'ShaderNodeNewGeometry'); sep = N(nt,'ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['True Normal'], sep.inputs[0])
    surf = b.outputs[0]
    if top is not None:
        up = N(nt,'ShaderNodeMath'); up.operation='GREATER_THAN'; up.inputs[1].default_value = 0.7; nt.links.new(sep.outputs['Z'], up.inputs[0])
        mx = N(nt,'ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs['A'].default_value = (*tint,1); mx.inputs['B'].default_value = (*top,1)
        nt.links.new(up.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    if disp:
        tot = None
        for col, di in (((1,0,0), -disp), ((0,1,0), 0.0), ((0,0,1), disp)):
            g = N(nt,'ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = rough; g.inputs['IOR'].default_value = ior+di
            cm = N(nt,'ShaderNodeMix'); cm.data_type='RGBA'; cm.blend_type='MULTIPLY'; cm.inputs['Factor'].default_value = 1.0; cm.inputs['A'].default_value = (*col,1)
            if top is not None: nt.links.new(mx.outputs['Result'], cm.inputs['B'])
            else: cm.inputs['B'].default_value = (*tint,1)
            nt.links.new(cm.outputs['Result'], g.inputs['Color'])
            if tot is None: tot = g.outputs[0]
            else:
                ad = N(nt,'ShaderNodeAddShader'); nt.links.new(tot, ad.inputs[0]); nt.links.new(g.outputs[0], ad.inputs[1]); tot = ad.outputs[0]
        surf = tot
    if glow is not None:
        dn = N(nt,'ShaderNodeMath'); dn.operation='LESS_THAN'; dn.inputs[1].default_value = -0.7; nt.links.new(sep.outputs['Z'], dn.inputs[0])
        em = N(nt,'ShaderNodeEmission'); em.inputs['Color'].default_value = (*glow[0],1); em.inputs['Strength'].default_value = glow[1]
        ms = N(nt,'ShaderNodeMixShader'); nt.links.new(dn.outputs[0], ms.inputs[0]); nt.links.new(surf, ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2]); surf = ms.outputs[0]
    if topglow is not None:
        up2 = N(nt,'ShaderNodeMath'); up2.operation='GREATER_THAN'; up2.inputs[1].default_value = 0.7; nt.links.new(sep.outputs['Z'], up2.inputs[0])
        f2 = N(nt,'ShaderNodeMath'); f2.operation='MULTIPLY'; f2.inputs[1].default_value = topglow[2]; nt.links.new(up2.outputs[0], f2.inputs[0])
        em2 = N(nt,'ShaderNodeEmission'); em2.inputs['Color'].default_value = (*topglow[0],1); em2.inputs['Strength'].default_value = topglow[1]
        ms2 = N(nt,'ShaderNodeMixShader'); nt.links.new(f2.outputs[0], ms2.inputs[0]); nt.links.new(surf, ms2.inputs[1]); nt.links.new(em2.outputs[0], ms2.inputs[2]); surf = ms2.outputs[0]
    nt.links.new(surf, out.inputs['Surface'])
    va = N(nt,'ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (*absorb,1); va.inputs['Density'].default_value = density
    nt.links.new(va.outputs[0], out.inputs['Volume']); return m
def topside(name, top, side, rough_top=0.3, rough_side=0.3, metal=1.0, grain_top=0.0):
    m, nt, b = _mat(name); _set(b, Metallic=metal)
    geo = N(nt,'ShaderNodeNewGeometry'); sep = N(nt,'ShaderNodeSeparateXYZ'); gt = N(nt,'ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value = 0.7
    nt.links.new(geo.outputs['True Normal'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], gt.inputs[0])
    mix = N(nt,'ShaderNodeMix'); mix.data_type='RGBA'; mix.inputs['A'].default_value = (*side,1); mix.inputs['B'].default_value = (*top,1)
    nt.links.new(gt.outputs[0], mix.inputs['Factor']); nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    mr = N(nt,'ShaderNodeMapRange'); mr.inputs[3].default_value = rough_side; mr.inputs[4].default_value = rough_top
    nt.links.new(gt.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    if grain_top:
        n = N(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 50.0; n.inputs['Detail'].default_value = 3.0; nt.links.new(obj(nt), n.inputs['Vector'])
        bp = N(nt,'ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.012; nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
        st = N(nt,'ShaderNodeMath'); st.operation='MULTIPLY'; st.inputs[1].default_value = grain_top; nt.links.new(gt.outputs[0], st.inputs[0]); nt.links.new(st.outputs[0], bp.inputs['Strength'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def make_all():
 M={}
 M['alu_blast']=blasted('锆砂银 · 细磨',(0.79,0.81,0.84),.40,49,.34,val=.125,sparkle=.25)
 M['alu_copper']=blasted('烟银 · 陨铁',(0.51,.48,.49),.39,52,.27,val=.08,sparkle=.15)
 M['alu_satin']=blasted('香槟银 · 缎面',(.8,.747,.70),.35,73,.15,val=.08,sparkle=.18)
 M['alu_dark']=blasted('黑钛 · 细磨',(.10,.10,.11),.38,53,.34)
 M['alu_dark_tex']=soft('石墨 · 哑光',(.15,.15,.158),.62,.35,84,Metallic=.63)
 M['anod_slate']=soft('青灰 · 拉丝',(.18,.21,.25),.55,.45,90,Metallic=.48)
 M['anod_dark']=topside('烟紫 · 磨砂',(.19,.17,.25),(.08,.09,.16),.5,.4,.85,.2)
 M['wine']=topside('紫铜钛 · 双面',(.24,.15,.195),(.115,.118,.185),.47,.3,.95,.2)
 M['anod_violet']=gradient('极光 · 冰雾蓝',[(0.,(.60,.12,.8)),(.19,(.27,.29,.93)),(.52,(.38,.66,.93)),(.85,(.75,.89,.96)),(1.,(.88,.87,.92))], (0,-1,0),1/9,1.5,.46,.38,.045,blotch=((.27,.18,.86),.13,.56,.76))
 M['anod_violet2']=gradient('极光 · 香芋紫',[(0.,(.31,.22,.67)),(.2,(.52,.41,.85)),(.5,(.65,.53,.9)),(.72,(.58,.48,.9)),(1.,(.32,.22,.81))],(1,0,0),1/27,.5,.45,.54,.045,blotch=((.18,.045,.86),.087,.59,.71))
 M['irid']=gradient('虹彩 · 柔光金属',[(0.,(.41,.37,.72)),(.31,(.65,.6,.78)),(.64,(.95,.64,.46)),(1.,(.45,.43,.7))],(1,0,.45),.0714,.8,.32,.89,.12)
 M['gear_violet']=topside('玫瑰金 · 紫铬',(.56,.43,.65),(.98,.4,.18),.29,.13)
 M['chrome']=topside('镜面铬 · 磨砂顶',(.25,.30,.44),(.91,.96,.99),.45,.045,grain_top=.2)
 M['olive_matte']=simple('苔绿 · 铝',(.155,.245,.052),.42,.8)
 M['wax_white']=scan('白瓷 · 气孔','Styrofoam004',(.54,.46,.38),(.94,.89,.79),scale=.52,lum=(.53,.88),rough=.92,bump=.95,dist=.055,sss=.29)
 M['lime']=chips('青柠 · 细白屑',(.46,.795,.145),(.91,1.,.82),scale=9,amount=.21,rough=.49,bump=.08,sss=.33)
 M['lime_white']=gradient('导光 · 薄荷绿',[(0.,(.08,.8,.12)),(.35,(.55,.91,.31)),(1.,(.82,.83,.69))],(0,-1,0),1/9,2.,.5,0.)
 M['blue_plastic']=soft('钴蓝 · 绒面',(.03,.032,.70),.47,.08,130,**{'Sheen Weight':.22,'Sheen Roughness':.38})
 M['olive_dark']=soft('墨绿 · 磨砂',(.064,.069,.026),.51,.1,92)
 M['red_matte']=soft('橘红 · 半透',(.85,.062,.007),.54,.21,83,sss=.22,radius=(.7,.2,.12))
 M['cream']=soft('奶油黄',(.86,.72,.39),.61,.09,85,sss=.4,radius=(.6,.4,.2))
 M['cream_speck']=scan('浅沙色 · 软木','Sponge001',(.52,.44,.31),(.78,.71,.49),scale=.63,lum=(.2,.6),rough=.94,bump=.85,dist=.046)
 M['terrazzo']=scan('紫晶 · 水磨石','Terrazzo005',(.071,.048,.2),(.7,.62,.78),scale=.17,lum=(.35,.59),rough=.74,bump=.4,dist=.018)
 M['concrete']=scan('浅灰色 · 花岗岩','Concrete034',(.27,.26,.29),(.63,.64,.68),scale=.34,lum=(.45,.85),rough=.9,bump=1.,dist=.042)
 M['glitter_green']=chips('松绿 · 金色闪片',(.044,.118,.058),(.68,.87,.3),scale=5.5,amount=.81,rough=.34,bump=.2,**{'Coat Weight':.37,'Coat Roughness':.14})
 M['stone']=chips('沙色 · 斑岩',(.29,.29,.19),(.026,.022,.009),scale=5,amount=.93,rough=.73,bump=.33)
 M['slate']=chips('天青 · 斑岩',(.25,.32,.36),(.39,.4,.52),scale=8,amount=.74,rough=.4,bump=.13)
 M['bronze']=marble('玛瑙 · 条带',(.71,.68,.65),(.12,.047,.026),scale=.7)
 M['khaki']=marble('蛇纹石',(.038,.069,.035),(.17,.24,.126))
 M['pink_frost']=soft('粉晶 · 雾透',(.84,.53,.85),.32,.02,99,sss=.87,radius=(1.,.44,.88),sss_scale=.52,**{'Transmission Weight':.18})
 M['red_satin']=soft('赤陶 · 缎面',(.53,.064,.024),.43,.13,82)
 M['teal']=soft('孔雀石 · 缎面',(.02,.345,.231),.52,.10,90)
 M['glass_red']=glass('琥珀红 · 吸收玻璃',(1.,.19,.09),.22,tint=(.932,.175,.08),top=(1.,.67,.43),glow=((1.,.19,.04),.32),topglow=((.67,.21,.056),.18,.05))
 M['glass_blue']=glass('靛蓝 · 吸收玻璃',(.2,.33,1.),.19,tint=(.61,.84,1.),top=(.155,.13,.71),glow=((.09,.08,1.),1.6),topglow=((.05,.025,.34),.28,.25))
 M['glass_violet']=glass('紫晶 · 色散玻璃',(.64,.48,1.),.059,tint=(1.,1.,1.),top=(.45,.19,.93),disp=.064,glow=((.7,.56,1.),5.),topglow=((.22,.034,.85),1.3,.37))
 ruby_spectrum(M["glass_red"])
 return M

def ruby_spectrum(m):
 # A 1-D spectrally tinted highlight for the flat and cut faces. No projection of a scene frame.
 nt=m.node_tree;link=nt.links.new
 out=nt.nodes['Material Output'];sh=out.inputs[0].links[0].from_socket
 geo=N(nt,'ShaderNodeNewGeometry');sep=N(nt,'ShaderNodeSeparateXYZ');link(geo.outputs['True Normal'],sep.inputs[0])
 def mathnode(op,x,y,z=None):
  k=N(nt,'ShaderNodeMath');k.operation=op;link(x,k.inputs[0]);k.inputs[1].default_value=y
  if z!=None:k.inputs[2].default_value=z
  return k.outputs[0]
 mask=mathnode('GREATER_THAN',sep.outputs[2],.65)
 dot=N(nt,'ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(.707107,-.707107,0)
 link(obj(nt),dot.inputs[0])
 uv=N(nt,'ShaderNodeCombineXYZ')
 link(mathnode('MULTIPLY_ADD',dot.outputs['Value'],1/5.68,.5),uv.inputs[0])
 link(mathnode('MULTIPLY_ADD',mask,.5,.25),uv.inputs[1])
 tx=N(nt,'ShaderNodeTexImage');tx.extension='EXTEND';tx.label='反射色带  •  Prism bands'
 tx.image=bpy.data.images.load(os.path.join(os.path.dirname(TEX),'refraction.png'))
 link(uv.outputs[0],tx.inputs[0])
 em=N(nt,'ShaderNodeEmission');em.inputs[1].default_value=.916;link(tx.outputs[0],em.inputs[0])
 fac=mathnode('MULTIPLY_ADD',mask,.41,.495)
 lp=N(nt,'ShaderNodeLightPath')
 pro=N(nt,'ShaderNodeMath');pro.operation='MULTIPLY';link(lp.outputs['Is Camera Ray'],pro.inputs[0]);link(fac,pro.inputs[1])
 mix=N(nt,'ShaderNodeMixShader');link(pro.outputs[0],mix.inputs[0]);link(sh,mix.inputs[1]);link(em.outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs['Surface'])
