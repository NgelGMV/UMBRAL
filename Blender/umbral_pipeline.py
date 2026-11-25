# UMBRAL - Segunda etapa del pipeline de Blender (se ejecuta después de umbral_kit.py, con UMBRAL_Kit.blend abierto).
#  1. Cornisas procedurales con Geometry Nodes (GN_Cornisa): un solo grupo de nodos genera los módulos de 2 m y de 1 m.
#  2. Horneado de mapas Normal y Ambient Occlusion de la puerta y del marco, desde modelos de alta resolución.
#  3. Exportación a FBX de los assets que cambiaron (cornisas, puerta y marco con dos canales UV).
#  4. Organización en colecciones y marcado de los assets en el Asset Browser, con catálogos y etiquetas.
#  5. Importación del blocking de ProBuilder (.obj) como referencia arquitectónica.
# Cada paso es una función; se pueden correr por separado desde la consola de Python de Blender:
#   exec(open(r"C:\Users\angel\UMBRAL\Blender\umbral_pipeline.py", encoding="utf-8").read()); todo()
import bpy, bmesh, math, os, uuid
from mathutils import Matrix, Vector

ROOT = r"C:\Users\angel\UMBRAL"
FBX_DIR = os.path.join(ROOT, "Assets", "UMBRAL", "Models")
TEX_DIR = os.path.join(ROOT, "Assets", "UMBRAL", "Textures")
BLEND_DIR = os.path.join(ROOT, "Blender")
KIT = "UMBRAL_Kit"
AUX_ALTA = "AUX_AltaResolucion"
AUX_REF = "AUX_Referencias"
T = 0.25          # medio espesor del muro
RES = 1024        # resolución de los mapas horneados


def coleccion(nombre, padre=None):
    c = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
    padre = padre or bpy.context.scene.collection
    if c.name not in padre.children: padre.children.link(c)
    return c


def _capa(nombre, lc=None):
    lc = lc or bpy.context.view_layer.layer_collection
    if lc.name == nombre: return lc
    for h in lc.children:
        r = _capa(nombre, h)
        if r: return r


def mover_a(ob, col):
    for c in list(ob.users_collection): c.objects.unlink(ob)
    col.objects.link(ob)


# ======================================================================= 1. Geometry Nodes: cornisa
def grupo_cornisa():
    """GN_Cornisa: cornisa con tres molduras y dentículos, a las dos caras del muro.
    Entradas: Largo, Vuelo (cuánto sobresale de la cara del muro), Separación de dentículos."""
    ng = bpy.data.node_groups.get("GN_Cornisa")
    if ng: bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new("GN_Cornisa", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s = ng.interface.new_socket("Largo", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 2.0; s.min_value = 0.1
    s = ng.interface.new_socket("Vuelo", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 0.12; s.min_value = 0.0
    s = ng.interface.new_socket("Separacion denticulos", in_out="INPUT", socket_type="NodeSocketFloat"); s.default_value = 0.125; s.min_value = 0.05
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gi = N.new("NodeGroupInput"); gi.location = (-1400, 0)
    go = N.new("NodeGroupOutput"); go.location = (1400, 0)

    def mate(op, a, b=None, x=0, y=0):
        n = N.new("ShaderNodeMath"); n.operation = op; n.location = (x, y)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]

    def xyz(x, y, z, px=0, py=0):
        n = N.new("ShaderNodeCombineXYZ"); n.location = (px, py)
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]

    mitad = mate("MULTIPLY", gi.outputs["Largo"], 0.5, -1150, 300)
    piezas = []
    # molduras: (vuelo relativo, alto, z del centro)
    bandas = [(1.00, 0.075, 2.9625), (0.70, 0.050, 2.900), (0.25, 0.035, 2.7725)]
    for k, (rel, alto, zc) in enumerate(bandas):
        prof = mate("MULTIPLY_ADD", gi.outputs["Vuelo"], rel, -1000, -200 * k)
        prof.node.inputs[2].default_value = T
        ancho = mate("MULTIPLY", prof, 2.0, -850, -200 * k)
        cubo = N.new("GeometryNodeMeshCube"); cubo.location = (-650, -200 * k)
        L.new(xyz(gi.outputs["Largo"], ancho, alto, -800, -200 * k - 80), cubo.inputs["Size"])
        tr = N.new("GeometryNodeTransform"); tr.location = (-400, -200 * k)
        L.new(cubo.outputs["Mesh"], tr.inputs["Geometry"])
        L.new(xyz(mitad, 0.0, zc, -550, -200 * k - 120), tr.inputs["Translation"])
        piezas.append(tr.outputs["Geometry"])
    # dentículos: una fila de bloques repartidos a lo largo, entre la moldura media y la inferior
    cuenta = mate("FLOOR", mate("DIVIDE", gi.outputs["Largo"], gi.outputs["Separacion denticulos"], -1150, -700), None, -1000, -700)
    linea = N.new("GeometryNodeMeshLine"); linea.location = (-800, -700); linea.mode = "OFFSET"
    L.new(cuenta, linea.inputs["Count"])
    sep = gi.outputs["Separacion denticulos"]
    L.new(xyz(mate("MULTIPLY", sep, 0.5, -1000, -850), 0.0, 2.8275, -900, -850), linea.inputs["Start Location"])
    L.new(xyz(sep, 0.0, 0.0, -900, -950), linea.inputs["Offset"])
    dent = N.new("GeometryNodeMeshCube"); dent.location = (-800, -1100)
    prof_d = mate("MULTIPLY_ADD", gi.outputs["Vuelo"], 0.45, -1100, -1100); prof_d.node.inputs[2].default_value = T
    L.new(xyz(mate("MULTIPLY", sep, 0.45, -1000, -1200), mate("MULTIPLY", prof_d, 2.0, -950, -1100), 0.075, -900, -1150), dent.inputs["Size"])
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.location = (-550, -800)
    L.new(linea.outputs["Mesh"], inst.inputs["Points"]); L.new(dent.outputs["Mesh"], inst.inputs["Instance"])
    real = N.new("GeometryNodeRealizeInstances"); real.location = (-350, -800)
    L.new(inst.outputs["Instances"], real.inputs["Geometry"])
    piezas.append(real.outputs["Geometry"])
    une = N.new("GeometryNodeJoinGeometry"); une.location = (-150, -300)
    for p in reversed(piezas): L.new(p, une.inputs["Geometry"])
    # las primitivas traen una ranura de material vacía: se reemplaza por la madera oscura (Set Material añadiría una segunda ranura)
    mat = N.new("GeometryNodeReplaceMaterial"); mat.location = (50, -300)
    mat.inputs["New"].default_value = bpy.data.materials["MAT_MaderaOscura"]
    L.new(une.outputs["Geometry"], mat.inputs["Geometry"])
    # UV por proyección de caja en metros (igual que el resto del kit): cada esquina toma el plano de su eje dominante
    pos = N.new("GeometryNodeInputPosition"); pos.location = (50, -600)
    nor = N.new("GeometryNodeInputNormal"); nor.location = (50, -750)
    absn = N.new("ShaderNodeVectorMath"); absn.operation = "ABSOLUTE"; absn.location = (220, -750)
    L.new(nor.outputs["Normal"], absn.inputs[0])
    sn = N.new("ShaderNodeSeparateXYZ"); sn.location = (380, -750); L.new(absn.outputs[0], sn.inputs[0])
    sp = N.new("ShaderNodeSeparateXYZ"); sp.location = (380, -560); L.new(pos.outputs["Position"], sp.inputs[0])
    def mayor(a, b, x, y):
        c = N.new("FunctionNodeCompare"); c.data_type = "FLOAT"; c.operation = "GREATER_THAN"; c.location = (x, y)
        L.new(a, c.inputs[0]); L.new(b, c.inputs[1]); return c.outputs[0]
    def y_logico(a, b, x, y):
        n = N.new("FunctionNodeBooleanMath"); n.operation = "AND"; n.location = (x, y)
        L.new(a, n.inputs[0]); L.new(b, n.inputs[1]); return n.outputs[0]
    es_x = y_logico(mayor(sn.outputs["X"], sn.outputs["Y"], 560, -700), mayor(sn.outputs["X"], sn.outputs["Z"], 560, -820), 720, -760)
    es_y = mayor(sn.outputs["Y"], sn.outputs["Z"], 720, -880)
    uv_x = xyz(sp.outputs["Y"], sp.outputs["Z"], 0.0, 560, -450)
    uv_y = xyz(sp.outputs["X"], sp.outputs["Z"], 0.0, 560, -520)
    uv_z = xyz(sp.outputs["X"], sp.outputs["Y"], 0.0, 560, -590)
    def cambia(cond, falso, verdadero, x, y):
        n = N.new("GeometryNodeSwitch"); n.input_type = "VECTOR"; n.location = (x, y)
        L.new(cond, n.inputs["Switch"]); L.new(falso, n.inputs["False"]); L.new(verdadero, n.inputs["True"])
        return n.outputs[0]
    uv = cambia(es_x, cambia(es_y, uv_z, uv_y, 880, -600), uv_x, 1040, -560)
    guarda = N.new("GeometryNodeStoreNamedAttribute"); guarda.location = (1200, -300)
    guarda.data_type = "FLOAT2"; guarda.domain = "CORNER"; guarda.inputs["Name"].default_value = "UVMap"
    L.new(mat.outputs["Geometry"], guarda.inputs["Geometry"]); L.new(uv, guarda.inputs["Value"])
    L.new(guarda.outputs["Geometry"], go.inputs["Geometry"])
    ng.description = "Cornisa modular de UMBRAL: molduras y dentículos a lo largo del muro (origen en un extremo, se extiende en +X)."
    return ng


def crear_cornisas():
    """Dos módulos generados por el mismo grupo de nodos: EST_Cornisa (2 m) y EST_CornisaMedia (1 m)."""
    ng = grupo_cornisa()
    kit = coleccion(KIT)
    obs = []
    for nombre, largo, x in (("EST_Cornisa", 2.0, 0.0), ("EST_CornisaMedia", 1.0, 3.0)):
        ob = bpy.data.objects.get(nombre)
        if ob is None:
            ob = bpy.data.objects.new(nombre, bpy.data.meshes.new(nombre))
            kit.objects.link(ob)
        ob.modifiers.clear()
        md = ob.modifiers.new("GN_Cornisa", "NODES"); md.node_group = ng
        entrada = getattr(md.properties.inputs, ng.interface.items_tree["Largo"].identifier)   # Blender 5: valores en md.properties.inputs
        entrada.value = largo
        ob.data.materials.clear()   # el material lo pone el nodo Replace Material
        ob.location = (x, -6.0, -2.7)   # vitrina del .blend (la exportación la pone en el origen)
        obs.append(ob)
    return [(o.name, len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)) for o in obs]


# ======================================================================= 2. Horneado de la puerta y el marco
def _caja(bm, x0, x1, y0, y1, z0, z1):
    M = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def _tronco(bm, x0, x1, z0, z1, ybase, ytope, inset):
    """Tablero con chaflán: base rectangular sobre la hoja y tapa más chica, unidas por cuatro caras inclinadas."""
    pts = [Vector((x, ybase, z)) for x in (x0, x1) for z in (z0, z1)]
    pts += [Vector((x, ytope, z)) for x in (x0 + inset, x1 - inset) for z in (z0 + inset, z1 - inset)]
    vs = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=vs)


def _detalle_puerta(bm):
    """Molduras de los tableros, a las dos caras, y la placa del cerrojo: solo existen en el modelo de alta."""
    for z0, z1 in ((0.20, 1.10), (1.30, 2.15)):
        x0, x1, za, zb, w = 0.16, 1.04, z0 + 0.01, z1 - 0.01, 0.024
        for s in (-1, 1):
            ya, yb = sorted((s * 0.035, s * 0.047))
            _caja(bm, x0, x1, ya, yb, za, za + w); _caja(bm, x0, x1, ya, yb, zb - w, zb)
            _caja(bm, x0, x0 + w, ya, yb, za, zb); _caja(bm, x1 - w, x1, ya, yb, za, zb)
            # tablero central levantado, con chaflán ancho (tronco de pirámide)
            _tronco(bm, x0 + 0.06, x1 - 0.06, za + 0.06, zb - 0.06, s * 0.035, s * 0.047, 0.045)
    for s in (-1, 1):   # placa del cerrojo bajo la manija
        ya, yb = sorted((s * 0.05, s * 0.058))
        _caja(bm, 1.085, 1.155, ya, yb, 0.80, 0.93)


def _detalle_marco(bm):
    """Junquillos verticales en las jambas y horizontales en el dintel, a las dos caras."""
    for s in (-1, 1):
        ya, yb = sorted((s * T, s * (T + 0.012)))
        for xa in (0.035, 0.09, 1.395, 1.45):
            _caja(bm, xa, xa + 0.022, ya, yb, 0.0, 2.3)
        for za in (2.35, 2.43):
            _caja(bm, 0.0, 1.5, ya, yb, za, za + 0.022)


def _copiar_materiales(ob, prefijo):
    """La pieza horneada usa sus propios materiales (copias), para que Unity les asigne los mapas horneados."""
    for i, m in enumerate(ob.data.materials):
        base = m.name.replace("MAT_", "")
        if base.startswith(prefijo): continue
        nombre = "MAT_" + prefijo + ("" if prefijo == "MarcoPuerta" else base)
        nuevo = bpy.data.materials.get(nombre) or m.copy()
        nuevo.name = nombre
        ob.data.materials[i] = nuevo


def _uv_horneado(ob):
    """Canal 0 = UV desdoblada sin solapes (para los mapas horneados); canal 1 = UV en metros (para la madera repetida)."""
    me = ob.data
    if "UVHorneado" in me.uv_layers: return
    me.uv_layers[0].name = "UVHorneado"
    me.uv_layers.active = me.uv_layers[0]
    me.uv_layers.new(name="UVMetros", do_init=True)        # copia de la UV en metros
    me.uv_layers.active = me.uv_layers["UVHorneado"]
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    area = next(a for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    with bpy.context.temp_override(area=area, region=region, active_object=ob, object=ob, selected_objects=[ob]):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.015, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    me.uv_layers["UVMetros"].active_render = True   # el visor de Blender sigue mostrando la madera en metros


def _triangular(ob):
    """Triángulos y caras separadas (sombreado plano): las tangentes de Blender y de Unity quedan iguales al hornear."""
    me = ob.data
    if all(len(p.vertices) == 3 for p in me.polygons): return
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.split_edges(bm, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="BEAUTY")
    bm.to_mesh(me); bm.free()


def material_alta():
    """El modelo de alta usa un material liso: si llevara el mapa de normales de la madera, se hornearía también."""
    m = bpy.data.materials.get("MAT_AltaResolucion")
    if m is None:
        m = bpy.data.materials.new("MAT_AltaResolucion"); m.use_nodes = True
        m.diffuse_color = (0.6, 0.6, 0.6, 1)
    return m


def preparar_horneado(nombre, prefijo, detalle):
    ob = bpy.data.objects[nombre]
    _copiar_materiales(ob, prefijo)
    _uv_horneado(ob)
    _triangular(ob)
    alta = bpy.data.objects.get(nombre + "_Alta")
    if alta: bpy.data.objects.remove(alta, do_unlink=True)
    me = ob.data.copy(); me.name = nombre + "_Alta"
    bm = bmesh.new(); bm.from_mesh(me); detalle(bm)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False   # sombreado plano: las caras grandes quedan rectas y el bisel da el redondeo
    me.materials.clear(); me.materials.append(material_alta())
    for p in me.polygons: p.material_index = 0
    alta = bpy.data.objects.new(nombre + "_Alta", me)
    coleccion(AUX_ALTA).objects.link(alta)
    alta.matrix_world = ob.matrix_world.copy()
    bv = alta.modifiers.new("Bisel", "BEVEL"); bv.width = 0.008; bv.segments = 4; bv.limit_method = "ANGLE"
    return alta.name, len(me.polygons)


def hornear(nombre, imagen, tipo):
    """Hornea de <nombre>_Alta hacia <nombre> (selected to active) y guarda el PNG en Assets/UMBRAL/Textures."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = 32 if tipo == "AO" else 8
    baja, alta = bpy.data.objects[nombre], bpy.data.objects[nombre + "_Alta"]
    capa = _capa(AUX_ALTA); capa.exclude = False; capa.collection.hide_viewport = False; capa.collection.hide_render = False
    img = bpy.data.images.get(imagen)
    if img: bpy.data.images.remove(img)
    res = RES * 2 if tipo == "NORMAL" else RES     # el normal necesita más resolución para que se lean los biseles
    img = bpy.data.images.new(imagen, res, res, alpha=False, float_buffer=False, is_data=True)
    img.colorspace_settings.name = "Non-Color"
    img.generated_color = (0.5, 0.5, 1.0, 1.0) if tipo == "NORMAL" else (1, 1, 1, 1)
    temporales = []
    for m in baja.data.materials:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; n.name = "_HORNEADO"
        uvn = m.node_tree.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVHorneado"; uvn.name = "_HORNEADO_UV"
        m.node_tree.links.new(uvn.outputs["UV"], n.inputs["Vector"])
        m.node_tree.nodes.active = n
        temporales.append((m, n, uvn))
    for o in bpy.context.selected_objects: o.select_set(False)
    alta.hide_set(False); alta.hide_render = False
    alta.select_set(True); baja.select_set(True); bpy.context.view_layer.objects.active = baja
    bk = sc.render.bake
    bk.use_selected_to_active = True; bk.use_cage = False; bk.cage_extrusion = 0.02; bk.max_ray_distance = 0.05
    bk.margin = 8; bk.normal_space = "TANGENT"; bk.target = "IMAGE_TEXTURES"; bk.use_clear = True
    bpy.ops.object.bake(type=tipo)
    ruta = os.path.join(TEX_DIR, imagen + ".png")
    img.filepath_raw = ruta; img.file_format = "PNG"; img.save()
    for m, n, uvn in temporales:
        m.node_tree.nodes.remove(n); m.node_tree.nodes.remove(uvn)
    sc.render.engine = "BLENDER_EEVEE"
    capa.exclude = True    # vuelve a quedar fuera, como lo deja on_scene_load.py
    return ruta


def conectar_horneado(nombre, normal, ao):
    """Muestra el resultado en Blender: el mapa normal horneado (canal UVHorneado) entra al BSDF de las copias."""
    for m in bpy.data.objects[nombre].data.materials:
        nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
        for n in [n for n in nt.nodes if n.name.startswith("HORNEADO")]: nt.nodes.remove(n)
        uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "UVHorneado"; uvn.name = "HORNEADO_UV"; uvn.location = (-900, -400)
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.name = "HORNEADO_N"; tn.location = (-650, -400)
        tn.image = bpy.data.images.load(os.path.join(TEX_DIR, normal + ".png"), check_existing=True); tn.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.name = "HORNEADO_NM"; nm.uv_map = "UVHorneado"; nm.location = (-350, -400)
        nt.links.new(uvn.outputs["UV"], tn.inputs["Vector"]); nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        ta = nt.nodes.new("ShaderNodeTexImage"); ta.name = "HORNEADO_AO"; ta.location = (-650, -700)
        ta.image = bpy.data.images.load(os.path.join(TEX_DIR, ao + ".png"), check_existing=True); ta.image.colorspace_settings.name = "Non-Color"
        nt.links.new(uvn.outputs["UV"], ta.inputs["Vector"])


# ======================================================================= 3. Exportación
def exportar(nombres):
    hechos = []
    for nombre in nombres:
        ob = bpy.data.objects[nombre]
        loc = ob.location.copy(); ob.location = (0, 0, 0)
        for o in bpy.context.selected_objects: o.select_set(False)
        ob.hide_set(False); ob.select_set(True)
        for ch in ob.children_recursive: ch.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(FBX_DIR, nombre + ".fbx"), use_selection=True,
            apply_scale_options="FBX_SCALE_UNITS", axis_forward="-Z", axis_up="Y", bake_space_transform=True,
            object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True, mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
        ob.location = loc
        hechos.append(nombre)
    return hechos


# ======================================================================= 4. Asset Browser
CATALOGOS = {
    "Estructura":  "EST_",
    "Interactivos": "INT_",
    "Props": "PRP_",
    "Entidad": "ENT_",
}
ETIQUETAS = {
    "EST_": ["modular", "estructura", "1:1"], "INT_": ["interactivo"], "PRP_": ["prop"], "ENT_": ["entidad", "personaje"],
}


def marcar_assets():
    """Marca cada asset del kit en el Asset Browser, con su catálogo, etiquetas y descripción, y escribe blender_assets.cats.txt."""
    ids = {}
    ruta_cats = os.path.join(BLEND_DIR, "blender_assets.cats.txt")
    previos = {}
    if os.path.exists(ruta_cats):
        for linea in open(ruta_cats, encoding="utf-8"):
            p = linea.strip().split(":")
            if len(p) == 3 and not linea.startswith("#"): previos[p[1]] = p[0]
    lineas = ["# This is an Asset Catalog Definition file for Blender.", "#", "# Empty lines and lines starting with `#` will be ignored.",
              "# The first non-ignored line should be the version indicator.", '# Other lines are of the format "UUID:catalog/path/for/assets:simple catalog name"', "", "VERSION 1", ""]
    for cat in ["UMBRAL"] + ["UMBRAL/" + c for c in CATALOGOS] + ["UMBRAL/Procedural"]:
        ids[cat] = previos.get(cat) or str(uuid.uuid4())
        lineas.append("%s:%s:%s" % (ids[cat], cat, cat.replace("/", "-")))
    open(ruta_cats, "w", encoding="utf-8", newline="\n").write("\n".join(lineas) + "\n")
    marcados = []
    for ob in coleccion(KIT).objects:
        if ob.parent is not None: continue
        pref = next((p for p in ETIQUETAS if ob.name.startswith(p)), None)
        if pref is None: continue
        ob.asset_mark()
        ad = ob.asset_data
        cat = "UMBRAL/Procedural" if ob.name.startswith("EST_Cornisa") else "UMBRAL/" + next(c for c, p in CATALOGOS.items() if p == pref)
        ad.catalog_id = ids[cat]
        for t in list(ad.tags): ad.tags.remove(t)
        for t in ETIQUETAS[pref] + (["geometry nodes"] if "Cornisa" in ob.name else []) + (["horneado"] if ob.name in ("INT_Puerta", "EST_MarcoPuerta") else []):
            ad.tags.new(t, skip_if_exists=True)
        ad.author = "Angel Márquez y Eriol Tuñón"
        ad.description = "UMBRAL - %s. Escala 1:1 (metros), exportado a Assets/UMBRAL/Models/%s.fbx" % (ob.name, ob.name)
        marcados.append(ob.name)
    ng = bpy.data.node_groups.get("GN_Cornisa")
    if ng:
        ng.asset_mark(); ng.asset_data.catalog_id = ids["UMBRAL/Procedural"]
        ng.asset_data.tags.new("geometry nodes", skip_if_exists=True)
        ng.asset_data.description = "Genera cornisas modulares con molduras y dentículos; entradas: Largo, Vuelo, Separación de dentículos."
        marcados.append(ng.name)
    return marcados


def previsualizaciones():
    hechos = 0
    for ob in coleccion(KIT).objects:
        if ob.asset_data:
            with bpy.context.temp_override(id=ob):
                bpy.ops.ed.lib_id_generate_preview()
            hechos += 1
    return hechos


# ======================================================================= 5. Referencia del blocking
def importar_blocking():
    ruta = os.path.join(BLEND_DIR, "Referencias", "UMBRAL_Blocking.obj")
    ref = coleccion(AUX_REF)
    for o in list(ref.objects):
        if o.name.startswith("Blocking"): bpy.data.objects.remove(o, do_unlink=True)
    antes = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=ruta, forward_axis="NEGATIVE_Z", up_axis="Y")
    nuevos = [o for o in bpy.data.objects if o not in antes]
    for o in nuevos:
        mover_a(o, ref); o.name = "Blocking_" + o.name; o.display_type = "WIRE"
    return [o.name for o in nuevos]


def luces_de_prueba():
    """Luces que solo sirven para revisar el kit en el visor; on_scene_load.py las oculta."""
    ref = coleccion(AUX_REF)
    for nombre, loc, e in (("LuzPrueba_Sol", (10, -8, 8), 3.0), ("LuzPrueba_Relleno", (30, -6, 4), 200.0)):
        ob = bpy.data.objects.get(nombre)
        if ob is None:
            tipo = "SUN" if "Sol" in nombre else "AREA"
            ob = bpy.data.objects.new(nombre, bpy.data.lights.new(nombre, tipo)); ref.objects.link(ob)
        ob.location = loc; ob.data.energy = e
    return [o.name for o in ref.objects if o.type == "LIGHT"]


def todo():
    print(crear_cornisas())
    print(preparar_horneado("INT_Puerta", "Puerta", _detalle_puerta))
    print(preparar_horneado("EST_MarcoPuerta", "MarcoPuerta", _detalle_marco))
    for n, base in (("INT_Puerta", "T_Puerta"), ("EST_MarcoPuerta", "T_MarcoPuerta")):
        print(hornear(n, base + "_N", "NORMAL")); print(hornear(n, base + "_AO", "AO"))
        conectar_horneado(n, base + "_N", base + "_AO")
    print(exportar(["EST_Cornisa", "EST_CornisaMedia", "INT_Puerta", "EST_MarcoPuerta"]))
    print(marcar_assets())
    print(luces_de_prueba())
    print(importar_blocking())
