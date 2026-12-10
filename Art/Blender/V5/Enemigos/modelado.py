# Librería de modelado procedural para los enemigos de Midnight Ash (Blender 5.2, modo batch).
# Esqueleto con Skin + Subdivision, esculpido por campos (inflar, ruido), fusión con remallado de vóxeles,
# reducción a low-poly suavizado, pintura por zonas en color de vértice y horneado a una textura pintada
# (oclusión ambiental, realce de bordes y luz cenital) para el mismo estilo que el elfo y el lobo.
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, noise

sc = bpy.context.scene

def limpiar():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)

def activar(ob):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob

def aplicar(ob):
    activar(ob)
    for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)

def esqueleto(nombre, nodos, cadenas, segmentos=24, **_):
    """nodos: (x, y, z, r). cadenas: listas de índices. Volumen exacto: una esfera por nodo y un cono tangente
    por arista (envolvente de dos esferas). Las piezas se solapan y 'fundir' las une en una sola superficie."""
    from mathutils import Matrix
    bm = bmesh.new()
    usados = sorted({j for c in cadenas for j in c})
    for j in usados:
        x, y, z, r = nodos[j][:4]
        bmesh.ops.create_uvsphere(bm, u_segments=segmentos, v_segments=segmentos // 2, radius=r, matrix=Matrix.Translation((x, y, z)))
    for c in cadenas:
        for i, j in zip(c, c[1:]):
            a, b = Vector(nodos[i][:3]), Vector(nodos[j][:3]); ra, rb = nodos[i][3], nodos[j][3]
            L = (b - a).length
            if L <= abs(ra - rb) + 1e-4: continue            # una esfera contiene a la otra
            d = (b - a) / L; s_ = (ra - rb) / L; c_ = math.sqrt(1 - s_ * s_)
            pa, pb = a + d * ra * s_, b + d * rb * s_          # círculos de tangencia
            m = Matrix.Translation((pa + pb) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=segmentos, radius1=ra * c_, radius2=rb * c_, depth=(pb - pa).length, matrix=m)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); sc.collection.objects.link(ob)
    return ob

def mezclar_uniones(ob, iteraciones=12, lam=0.6, proteger=None):
    """Suaviza los pliegues de las uniones conservando el volumen. 'proteger': peso por vértice (0 = no tocar)."""
    m = ob.modifiers.new('Uniones', 'LAPLACIANSMOOTH'); m.iterations = iteraciones; m.lambda_factor = lam
    m.use_volume_preserve = True; m.use_normalized = True
    if proteger is not None:
        g = ob.vertex_groups.new(name='uniones')
        for v, w in enumerate(proteger): g.add([v], float(w), 'REPLACE')
        m.vertex_group = g.name
    aplicar(ob)
    if proteger is not None: ob.vertex_groups.remove(ob.vertex_groups['uniones'])

def primitiva(tipo, nombre, pos, escala=(1, 1, 1), rot=(0, 0, 0), **kw):
    getattr(bpy.ops.mesh, 'primitive_' + tipo + '_add')(location=pos, rotation=rot, **kw)
    ob = bpy.context.active_object; ob.name = nombre; ob.scale = escala
    activar(ob); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return ob

def coords(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)

def poner(ob, co):
    ob.data.vertices.foreach_set('co', co.ravel()); ob.data.update()

def normales(ob):
    ob.data.update()
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('normal', a); return a.reshape(-1, 3)

def inflar(ob, centro, radio, cantidad, eje=None):
    """Empuja la superficie a lo largo de la normal con caída suave alrededor de 'centro'."""
    co = coords(ob); n = normales(ob)
    d = co - np.array(centro)
    if eje is not None: d = d * np.array(eje)          # radio elíptico
    f = np.clip(1 - np.linalg.norm(d, axis=1) / radio, 0, 1) ** 2 * (3 - 2 * np.clip(1 - np.linalg.norm(d, axis=1) / radio, 0, 1))
    poner(ob, co + n * (cantidad * f)[:, None])

def ruido(ob, escala, fuerza, semilla=0.0, mascara=None):
    co = coords(ob); n = normales(ob)
    v = np.array([noise.noise(Vector((x * escala + semilla, y * escala, z * escala))) for x, y, z in co])
    if mascara is not None: v = v * mascara
    poner(ob, co + n * (v * fuerza)[:, None])

def unir(objs, nombre):
    activar(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.ops.object.join(); ob = bpy.context.active_object; ob.name = nombre
    return ob

def fundir(ob, voxel):
    """Remallado de vóxeles: une las piezas en una sola superficie cerrada (como una escultura)."""
    m = ob.modifiers.new('Fundir', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True
    aplicar(ob)

def reducir(ob, triangulos):
    tri = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    m = ob.modifiers.new('Reducir', 'DECIMATE'); m.ratio = min(1.0, triangulos / max(tri, 1))
    aplicar(ob)
    for p in ob.data.polygons: p.use_smooth = True

def suavizar(ob, iteraciones=4, factor=0.5):
    m = ob.modifiers.new('Suavizar', 'SMOOTH'); m.iterations = iteraciones; m.factor = factor
    aplicar(ob)

# ------------------------------------------------------------- pintura
def pintar(ob, color_fn, nombre='Pintura'):
    """color_fn(co, n) -> (N, 4) RGBA en lineal, guardado por vértice en el atributo 'nombre'."""
    co = coords(ob); n = normales(ob)
    col = np.clip(color_fn(co, n), 0, 1).astype(np.float32)
    if nombre in ob.data.color_attributes: ob.data.color_attributes.remove(ob.data.color_attributes[nombre])
    at = ob.data.color_attributes.new(nombre, 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set('color', col.ravel())
    return col

def hex2lin(h, a=1.0):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return np.array([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a])

def ruido_np(co, escala, semilla=0.0):
    return np.array([noise.noise(Vector((x * escala + semilla, y * escala + semilla * 0.7, z * escala))) for x, y, z in co])

def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------- textura horneada
def hornear(ob, ruta_color, ruta_emision=None, tam=2048, ao=0.55, borde=0.35, luz=0.25, alta=None, peso_uv=None):
    """UV automático de 'ob' y horneado de la pintura con AO, realce de bordes (pointiness) y luz cenital.
    Con 'alta' (malla esculpida de alta resolución con los atributos) se hornea de alta a baja.
    Si hay atributo 'Emision' se hornea también un mapa de emisión."""
    fuentes = list(alta) if isinstance(alta, (list, tuple)) else ([alta] if alta else [])
    src = fuentes[0] if fuentes else ob
    activar(ob)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
    if peso_uv is not None:
        # resolución por pieza: escala las islas de cada cara y vuelve a empaquetar (cada isla es de una sola pieza)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = ob.data.uv_layers.active.data; a = np.empty(len(uv) * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
        ini = np.empty(len(ob.data.polygons), np.int64); ob.data.polygons.foreach_get('loop_start', ini)
        tot = np.empty(len(ob.data.polygons), np.int64); ob.data.polygons.foreach_get('loop_total', tot)
        a *= np.repeat(np.asarray(peso_uv, float), tot)[:, None]; uv.foreach_set('uv', a.ravel())
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    try: sc.render.engine = 'CYCLES'
    except TypeError: pass
    sc.cycles.samples = 24; sc.cycles.device = 'CPU'
    mat = bpy.data.materials.new(src.name + '_hornear'); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Pintura'
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.samples = 16; aon.only_local = True
    aon.inputs['Distance'].default_value = 0.25
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    # luz pintada: oscurece cavidades, aclara bordes y caras que miran arriba (va en la intensidad de la emisión)
    m_ao = nt.nodes.new('ShaderNodeMath'); m_ao.operation = 'MULTIPLY_ADD'
    m_ao.inputs[1].default_value = ao; m_ao.inputs[2].default_value = 1 - ao
    nt.links.new(aon.outputs['AO'], m_ao.inputs[0])
    m_bd = nt.nodes.new('ShaderNodeMapRange'); m_bd.inputs[1].default_value = 0.5; m_bd.inputs[2].default_value = 0.6
    m_bd.inputs[3].default_value = 1 - borde * 0.4; m_bd.inputs[4].default_value = 1 + borde
    nt.links.new(geo.outputs['Pointiness'], m_bd.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    m_lz = nt.nodes.new('ShaderNodeMath'); m_lz.operation = 'MULTIPLY_ADD'
    m_lz.inputs[1].default_value = luz; m_lz.inputs[2].default_value = 1.0
    nt.links.new(sep.outputs['Z'], m_lz.inputs[0])
    f1 = nt.nodes.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; nt.links.new(m_ao.outputs[0], f1.inputs[0]); nt.links.new(m_bd.outputs[0], f1.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; nt.links.new(f1.outputs[0], f2.inputs[0]); nt.links.new(m_lz.outputs[0], f2.inputs[1])
    nt.links.new(at.outputs['Color'], em.inputs['Color']); fuerza = nt.links.new(f2.outputs[0], em.inputs['Strength'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    for f_ in (fuentes or [ob]): f_.data.materials.clear(); f_.data.materials.append(mat)
    img = bpy.data.images.new(ob.name + '_color', tam, tam, alpha=False)
    if alta:
        dst = bpy.data.materials.new(ob.name + '_destino'); dst.use_nodes = True
        tex = dst.node_tree.nodes.new('ShaderNodeTexImage'); dst.node_tree.nodes.active = tex
        ob.data.materials.clear(); ob.data.materials.append(dst)
        for f_ in fuentes: f_.hide_render = False; f_.hide_set(False); f_.select_set(True)
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    else:
        tex = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = tex
    tex.image = img
    bk = sc.render.bake; bk.margin = 8; bk.use_selected_to_active = bool(fuentes)
    bk.use_cage = False; bk.cage_extrusion = 0.012; bk.max_ray_distance = 0.03
    bpy.ops.object.bake(type='EMIT')
    img.filepath_raw = ruta_color; img.file_format = 'PNG'; img.save()
    img_em = None
    if ruta_emision and all('Emision' in f_.data.color_attributes for f_ in (fuentes or [ob])):
        at2 = nt.nodes.new('ShaderNodeAttribute'); at2.attribute_name = 'Emision'
        nt.links.new(at2.outputs['Color'], em.inputs['Color']); nt.links.remove(fuerza); em.inputs['Strength'].default_value = 1.0
        img_em = bpy.data.images.new(ob.name + '_emision', tam // 2, tam // 2, alpha=False)
        tex.image = img_em; bpy.ops.object.bake(type='EMIT')
        img_em.filepath_raw = ruta_emision; img_em.file_format = 'PNG'; img_em.save()
    # material final: textura pintada en un Principled
    final = bpy.data.materials.new(ob.name + '_mat'); final.use_nodes = True
    bsdf = next(n for n in final.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = final.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta_color)
    final.node_tree.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.8
    if img_em is not None:
        te = final.node_tree.nodes.new('ShaderNodeTexImage'); te.image = bpy.data.images.load(ruta_emision)
        final.node_tree.links.new(te.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 3.0
    final.node_tree.nodes.active = t   # Workbench muestra la textura activa
    ob.data.materials.clear(); ob.data.materials.append(final)

def normales_ponderadas(ob):
    activar(ob)
    wn = ob.modifiers.new('Normales', 'WEIGHTED_NORMAL'); wn.weight = 50; wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)

def revisar(obs, ruta, vistas=('front', '3q', 'side', 'back'), alto=2.0, w=420, h=560, color='TEXTURE'):
    """Hoja de revisión con la textura (Workbench, luz de estudio y cavidades) desde varias vistas."""
    try: sc.render.engine = 'BLENDER_WORKBENCH'
    except TypeError: pass
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = color; sh.show_cavity = True; sh.single_color = (0.55, 0.75, 1.0)
    sh.show_specular_highlight = False          # el material del juego es mate (rugosidad 0,8)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    cd = bpy.data.cameras.new('Rev'); cam = bpy.data.objects.new('Rev', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.type = 'ORTHO'; cd.ortho_scale = alto * 1.15
    dirs = {'front': (0, -1, 0.05), '3q': (0.8, -1, 0.15), 'side': (1, 0, 0.05), 'back': (-0.5, 1, 0.1), 'cara': (0.3, -1, 0.1)}
    import os
    tiles = []
    for v in vistas:
        d = Vector(dirs[v]).normalized(); tgt = Vector((0, 0, alto * 0.48))
        if v == 'cara': tgt = Vector((0, 0, alto * 0.86)); cd.ortho_scale = alto * 0.35
        else: cd.ortho_scale = alto * 1.15
        cam.location = tgt + d * 8; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
        p = ruta.replace('.png', f'_{v}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p); tiles.append(np.array(im.pixels[:], np.float32).reshape(h, w, 4)); bpy.data.images.remove(im)
    img = np.concatenate(tiles, 1); img[:, ::w, :3] = 0.1
    r = bpy.data.images.new('rev', img.shape[1], img.shape[0]); r.pixels = img.ravel(); r.filepath_raw = ruta; r.file_format = 'PNG'; r.save()
    bpy.data.objects.remove(cam)

def comparar(obs, concepto, ruta, m_px, frente, lado, corte=880, textura=False):
    """Superpone el modelo al concepto (frente a la izquierda, perfil a la derecha) con cámaras ortográficas a la
    misma escala. frente=(px del eje x=0, px del suelo); lado=(px de referencia, y de referencia, px del suelo)."""
    from mathutils import Vector
    con = bpy.data.images.load(concepto); W, H = con.size
    base = np.array(con.pixels[:], np.float32).reshape(H, W, 4)
    try: sc.render.engine = 'BLENDER_WORKBENCH'
    except TypeError: pass
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_cavity = True; sh.show_specular_highlight = False
    sh.color_type = 'TEXTURE' if textura else 'SINGLE'; sh.single_color = (0.55, 0.75, 1.0)
    sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = W, H
    cd = bpy.data.cameras.new('Cmp'); cam = bpy.data.objects.new('Cmp', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.type = 'ORTHO'; cd.ortho_scale = W * m_px
    tomas = {}
    zf = (frente[1] - H / 2) * m_px
    zl = (lado[2] - H / 2) * m_px
    for v, pos, mira in (('frente', ((W / 2 - frente[0]) * m_px, -10, zf), (0, 1, 0)),
                         ('lado', (10, lado[1] - (lado[0] - W / 2) * m_px, zl), (-1, 0, 0))):
        cam.location = pos; cam.rotation_euler = Vector(mira).to_track_quat('-Z', 'Y').to_euler()
        p = ruta.replace('.png', f'_{v}.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p); tomas[v] = np.array(im.pixels[:], np.float32).reshape(H, W, 4); bpy.data.images.remove(im)
    ren = tomas['frente'].copy(); ren[:, corte:] = tomas['lado'][:, corte:]
    a = (ren[:, :, 3] > 0.5).astype(np.float32)
    borde = a - np.minimum.reduce([np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1)])
    out = base.copy()
    out[:, :, :3] = base[:, :, :3] * (1 - 0.55 * a[..., None]) + ren[:, :, :3] * 0.55 * a[..., None]
    out[borde > 0, :3] = (1.0, 0.1, 0.1)
    # y al lado, el render solo (sin concepto) para juzgar la forma
    solo = np.ones_like(base); solo[:, :, :3] = 0.92
    solo[:, :, :3] = solo[:, :, :3] * (1 - a[..., None]) + ren[:, :, :3] * a[..., None]
    img = np.concatenate([out, solo], 1)
    r = bpy.data.images.new('cmp', img.shape[1], img.shape[0]); r.pixels = img.ravel(); r.filepath_raw = ruta; r.file_format = 'PNG'; r.save()
    bpy.data.objects.remove(cam); sc.render.film_transparent = False

# ------------------------------------------------------------- estilo: planos marcados y bordes de tela
def facetar(ob, caras=2500, fuerza=0.55, proteger=None):
    """Planos marcados como el elfo y el lobo: acerca cada vértice a una versión gruesa de sí mismo
    (low-poly), de modo que la escultura conserva los volúmenes pero se lee en facetas.
    'proteger': peso por vértice (0 = no tocar: dedos, pústulas)."""
    from mathutils.bvhtree import BVHTree
    tmp = ob.copy(); tmp.data = ob.data.copy(); sc.collection.objects.link(tmp)
    reducir(tmp, caras)
    bvh = BVHTree.FromPolygons([v.co.copy() for v in tmp.data.vertices], [tuple(p.vertices) for p in tmp.data.polygons])
    bpy.data.objects.remove(tmp, do_unlink=True)
    co = coords(ob); w = np.full(len(co), fuerza) if proteger is None else fuerza * np.asarray(proteger)
    cerca = np.array([bvh.find_nearest(Vector(c))[0] for c in co])
    poner(ob, co + (cerca - co) * w[:, None])

# ------------------------------------------------------------- piezas sueltas: tubos, conos curvos y capas de tela
def malla(nombre, bm):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); sc.collection.objects.link(ob); return ob

def bvh(ob):
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())

def tubo(bm, pts, radio, lados=8, cerrado=False, perfil=None):
    """Tubo por una polilínea con marcos de transporte paralelo (sin giros bruscos). radio: escalar o uno por punto.
    perfil(i, ang) -> factor del radio (cuerda trenzada). En un lazo cerrado reparte el desfase del marco."""
    pts = [Vector(p) for p in pts]; n = len(pts)
    tg = []
    for i in range(n):
        a = pts[(i - 1) % n] if (cerrado or i > 0) else pts[i]
        b = pts[(i + 1) % n] if (cerrado or i < n - 1) else pts[i]
        tg.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tg[0].z) < 0.9 else Vector((1, 0, 0))
    nr = [(ref - tg[0] * ref.dot(tg[0])).normalized()]
    for i in range(1, n): nr.append((nr[-1] - tg[i] * nr[-1].dot(tg[i])).normalized())
    desfase = 0.0
    if cerrado:
        fin = (nr[-1] - tg[0] * nr[-1].dot(tg[0])).normalized()
        desfase = math.atan2(tg[0].cross(nr[0]).dot(fin), nr[0].dot(fin))
    anillos = []
    for i in range(n):
        bi = tg[i].cross(nr[i]); r = radio[i] if hasattr(radio, '__len__') else radio
        giro = -desfase * i / n
        an = []
        for j in range(lados):
            ang = 2 * math.pi * j / lados + giro
            f = perfil(i, ang) if perfil else 1.0
            an.append(bm.verts.new(pts[i] + (nr[i] * math.cos(ang) + bi * math.sin(ang)) * r * f))
        anillos.append(an)
    caras = []
    for a, b in list(zip(anillos, anillos[1:])) + ([(anillos[-1], anillos[0])] if cerrado else []):
        for j in range(lados): caras.append(bm.faces.new((a[j], a[(j + 1) % lados], b[(j + 1) % lados], b[j])))
    if not cerrado:
        caras.append(bm.faces.new(anillos[0][::-1])); caras.append(bm.faces.new(anillos[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=caras)

def cono_curvo(bm, base, dirv, curva, largo, radio, lados=6, segs=4):
    """Garra o diente: cono que se curva hacia 'curva' y acaba en punta."""
    base, dirv, curva = Vector(base), Vector(dirv).normalized(), Vector(curva)
    ts = np.linspace(0, 1, segs + 1)
    pts = [base + dirv * largo * t + curva * largo * 0.35 * t * t for t in ts]
    tubo(bm, pts, [radio * max(1 - t, 0.04) ** 0.8 for t in ts], lados)

def capa(base, mascara, sep, nombre, caras, islas_min=150):
    """Capa de tela sobre 'base': las caras con todos sus vértices en 'mascara', separadas 'sep' por la normal,
    sin islas sueltas y reducidas a 'caras' triángulos."""
    co = coords(base) + normales(base) * sep
    bm = bmesh.new(); bm.from_mesh(base.data); bm.verts.ensure_lookup_table()
    for v in bm.verts: v.co = Vector(co[v.index])
    m = np.asarray(mascara, bool)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(m[v.index] for v in f.verts)], context='FACES')
    bm.faces.index_update(); visto = set(); borrar = []
    for f in bm.faces:
        if f.index in visto: continue
        isla, pila = [], [f]; visto.add(f.index)
        while pila:
            g = pila.pop(); isla.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in visto: visto.add(h.index); pila.append(h)
        if len(isla) < islas_min: borrar += isla
    bmesh.ops.delete(bm, geom=borrar, context='FACES')
    ob = malla(nombre, bm)
    reducir(ob, caras)
    suavizar(ob, 6, 0.5)          # deshace los pliegues que deja la separación en los valles (columna, axilas)
    return ob

def colgar(ob, largo_fn, dir_fn, anillos=2, min_lazo=0.6):
    """Dobladillo que cuelga: extruye los bordes libres de abajo (la tela queda por encima del borde y el borde es
    casi horizontal). largo_fn(co) -> metros (0 = no cuelga); dir_fn(co) -> dirección unitaria."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    # solo el dobladillo exterior: los agujeros (lazos cortos) no cuelgan, o la tela se monta sobre sí misma
    lazo, largo_lazo = {}, []
    for e0 in bm.edges:
        if not e0.is_boundary or e0 in lazo: continue
        pila, n, tot = [e0], len(largo_lazo), 0.0
        lazo[e0] = n
        while pila:
            e = pila.pop(); tot += e.calc_length()
            for v in e.verts:
                for f in v.link_edges:
                    if f.is_boundary and f not in lazo: lazo[f] = n; pila.append(f)
        largo_lazo.append(tot)
    sel = []
    for e in bm.edges:
        if not e.is_boundary or largo_lazo[lazo[e]] < min_lazo: continue
        a, b = e.verts; d = b.co - a.co
        if abs(d.z) > 0.6 * d.length: continue
        if e.link_faces[0].calc_center_median().z < (a.co.z + b.co.z) / 2 + 0.002: continue
        sel.append(e)
    raiz = {v: v for e in sel for v in e.verts}
    L = {v: float(largo_fn(np.array(v.co))) for v in raiz}
    D = {v: Vector(dir_fn(np.array(v.co))) for v in raiz}
    sel = [e for e in sel if all(L[v] > 0.004 for v in e.verts)]
    for k in range(1, anillos + 1):
        if not sel: break
        res = bmesh.ops.extrude_edge_only(bm, edges=sel)
        nuevos = [g for g in res['geom'] if isinstance(g, bmesh.types.BMVert)]
        for nv in nuevos:
            o = next(e.other_vert(nv) for e in nv.link_edges if e.other_vert(nv) in raiz)
            r = raiz[o]; raiz[nv] = r
            nv.co = r.co + D[r] * L[r] * k / anillos
        nset = set(nuevos)
        sel = [g for g in res['geom'] if isinstance(g, bmesh.types.BMEdge) and all(v in nset for v in g.verts)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()

def bordes(ob):
    """Posiciones de los vértices de borde libre (para pintar el deshilachado)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    p = np.array([list(v.co) for v in bm.verts if v.is_boundary]); bm.free(); return p

def separar(ob, arboles, hueco, pasadas=3, suaviza=0.3):
    """Nada atraviesa nada: empuja fuera los vértices que quedan dentro (o a menos de 'hueco') de las piezas
    cerradas de 'arboles'. arboles[0] es la piel y da la dirección hacia fuera (capas de cebolla)."""
    piel = arboles[0]
    for k in range(pasadas):
        co = coords(ob); mov = 0
        for i in range(len(co)):
            v = Vector(co[i])
            for _ in range(3):
                nb = piel.find_nearest(v)[1]; cambio = False
                for t in arboles:
                    if interior(t, v):                                   # dentro: sale hacia fuera de la piel
                        for _ in range(40):
                            v = v + nb * 0.0025
                            if not interior(t, v): break
                        v = v + nb * hueco; cambio = True
                    else:
                        p, nn, _, _ = t.find_nearest(v)
                        if (v - p).dot(nn) < hueco and nn.dot(nb) > 0.2: v = p + nn * hueco; cambio = True
                mov += cambio
                if not cambio: break
            co[i] = v
        poner(ob, co)
        if not mov: break
        if suaviza and k < pasadas - 1: suavizar(ob, 1, suaviza)
    return mov

def interior(t, v, d=Vector((0.31, 0.57, 0.76)).normalized()):
    """Paridad de cortes de un rayo: dentro de una malla cerrada si corta un número impar de caras."""
    n, o = 0, Vector(v)
    for _ in range(16):
        h = t.ray_cast(o, d)[0]
        if h is None: break
        n += 1; o = h + d * 1e-5
    return n % 2 == 1

def solidificar(ob, grosor):
    m = ob.modifiers.new('Grosor', 'SOLIDIFY'); m.thickness = grosor; m.offset = 1.0; m.use_even_offset = False; m.use_rim = True   # sin 'even': no dispara pinchos en los pliegues
    aplicar(ob)

def copia(ob, nombre, subdiv=0):
    cp = ob.copy(); cp.data = ob.data.copy(); cp.name = nombre; sc.collection.objects.link(cp)
    if subdiv:
        m = cp.modifiers.new('Sub', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = subdiv; aplicar(cp)
    return cp

def hornear_partes(ob, partes, ruta_color, ruta_emision=None, tam=2048, ao=0.55, borde=0.35, luz=0.25, peso_uv=None):
    """Como 'hornear', pero cada pieza de 'ob' se hornea solo desde su fuente con su propio rayo, para que la
    tela no robe el color de la piel ni al revés. partes[i] = (fuente, cage, rayo) para las caras con atributo
    'parte' == i; peso_uv[i] = resolución relativa de esa pieza."""
    pid = np.empty(len(ob.data.polygons), np.int32); ob.data.attributes['parte'].data.foreach_get('value', pid)
    activar(ob)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')
    if peso_uv is not None:
        uv = ob.data.uv_layers.active.data; a = np.empty(len(uv) * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
        tot = np.empty(len(ob.data.polygons), np.int64); ob.data.polygons.foreach_get('loop_total', tot)
        a *= np.repeat(np.asarray(peso_uv, float)[pid], tot)[:, None]; uv.foreach_set('uv', a.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    try: bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=0.004)
    except TypeError: bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    try: sc.render.engine = 'CYCLES'
    except TypeError: pass
    sc.cycles.samples = 24; sc.cycles.device = 'CPU'
    mat = bpy.data.materials.new('Hornear'); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Pintura'
    at2 = nt.nodes.new('ShaderNodeAttribute'); at2.attribute_name = 'Emision'
    aon = nt.nodes.new('ShaderNodeAmbientOcclusion'); aon.samples = 16; aon.only_local = True; aon.inputs['Distance'].default_value = 0.25
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    m_ao = nt.nodes.new('ShaderNodeMath'); m_ao.operation = 'MULTIPLY_ADD'; m_ao.inputs[1].default_value = ao; m_ao.inputs[2].default_value = 1 - ao
    nt.links.new(aon.outputs['AO'], m_ao.inputs[0])
    m_bd = nt.nodes.new('ShaderNodeMapRange'); m_bd.inputs[1].default_value = 0.5; m_bd.inputs[2].default_value = 0.6
    m_bd.inputs[3].default_value = 1 - borde * 0.4; m_bd.inputs[4].default_value = 1 + borde
    nt.links.new(geo.outputs['Pointiness'], m_bd.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Normal'], sep.inputs[0])
    m_lz = nt.nodes.new('ShaderNodeMath'); m_lz.operation = 'MULTIPLY_ADD'; m_lz.inputs[1].default_value = luz; m_lz.inputs[2].default_value = 1.0
    nt.links.new(sep.outputs['Z'], m_lz.inputs[0])
    f1 = nt.nodes.new('ShaderNodeMath'); f1.operation = 'MULTIPLY'; nt.links.new(m_ao.outputs[0], f1.inputs[0]); nt.links.new(m_bd.outputs[0], f1.inputs[1])
    f2 = nt.nodes.new('ShaderNodeMath'); f2.operation = 'MULTIPLY'; nt.links.new(f1.outputs[0], f2.inputs[0]); nt.links.new(m_lz.outputs[0], f2.inputs[1])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    def modo(emision):
        for l in list(em.inputs['Color'].links) + list(em.inputs['Strength'].links): nt.links.remove(l)
        if emision: nt.links.new(at2.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
        else: nt.links.new(at.outputs['Color'], em.inputs['Color']); nt.links.new(f2.outputs[0], em.inputs['Strength'])
    img = bpy.data.images.new(ob.name + '_color', tam, tam, alpha=False)
    img_em = bpy.data.images.new(ob.name + '_emision', tam // 2, tam // 2, alpha=False) if ruta_emision else None
    bk = sc.render.bake; bk.margin = 4; bk.use_selected_to_active = True; bk.use_cage = False
    for i, (src, cage, rayo) in enumerate(partes):
        src.data.materials.clear(); src.data.materials.append(mat)
        dup = copia(ob, f'{ob.name}_p{i}')
        bm = bmesh.new(); bm.from_mesh(dup.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if pid[f.index] != i], context='FACES')
        bm.to_mesh(dup.data); bm.free()
        dst = bpy.data.materials.new(f'destino{i}'); dst.use_nodes = True
        tex = dst.node_tree.nodes.new('ShaderNodeTexImage'); dst.node_tree.nodes.active = tex
        dup.data.materials.clear(); dup.data.materials.append(dst)
        bk.cage_extrusion = cage; bk.max_ray_distance = rayo
        for im_, emis in ((img, False), (img_em, True)):
            if im_ is None: continue
            modo(emis); tex.image = im_
            for o in bpy.context.selected_objects: o.select_set(False)
            src.hide_render = False; src.select_set(True); dup.select_set(True); bpy.context.view_layer.objects.active = dup
            bpy.ops.object.bake(type='EMIT', use_clear=(i == 0))
        bpy.data.objects.remove(dup, do_unlink=True)
    img.filepath_raw = ruta_color; img.file_format = 'PNG'; img.save()
    if img_em is not None: img_em.filepath_raw = ruta_emision; img_em.file_format = 'PNG'; img_em.save()
    final = bpy.data.materials.new(ob.name + '_mat'); final.use_nodes = True
    bsdf = next(n for n in final.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    t = final.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta_color)
    final.node_tree.links.new(t.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.8
    if img_em is not None:
        te = final.node_tree.nodes.new('ShaderNodeTexImage'); te.image = bpy.data.images.load(ruta_emision)
        final.node_tree.links.new(te.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 3.0
    final.node_tree.nodes.active = t
    ob.data.materials.clear(); ob.data.materials.append(final)

def vecinos(ob):
    e = np.empty(len(ob.data.edges) * 2, np.int64); ob.data.edges.foreach_get('vertices', e); return e.reshape(-1, 2)

def difundir(ob, valor, iteraciones=4, aristas=None):
    """Promedia un campo por vértice con sus vecinos (sirve para bordes de máscara y transiciones)."""
    a = vecinos(ob) if aristas is None else aristas
    v = np.asarray(valor, float); grado = np.bincount(a.ravel(), minlength=len(v)).astype(float) + 1
    for _ in range(iteraciones):
        s = v.copy(); np.add.at(s, a[:, 0], v[a[:, 1]]); np.add.at(s, a[:, 1], v[a[:, 0]]); v = s / grado
    return v
