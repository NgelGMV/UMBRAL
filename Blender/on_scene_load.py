# UMBRAL - on_scene_load.py
# Se guarda dentro de UMBRAL_Kit.blend como bloque de texto registrado (Text > Register), así que se ejecuta
# cada vez que se abre el archivo, también cuando Unity o el exportador lo abren en segundo plano.
# Oculta y excluye del render y de la exportación todo lo auxiliar:
#   - colecciones que empiezan con "AUX_" (modelos de alta resolución para hornear, blocking de ProBuilder)
#   - luces y cámaras de prueba (objetos que empiezan con "LuzPrueba" o "CamPrueba")
# Así al reimportar en Unity solo llegan los assets del kit.
import bpy
from bpy.app.handlers import persistent

PREFIJO_AUX = "AUX_"
PREFIJOS_PRUEBA = ("LuzPrueba", "CamPrueba")


def _capas(col_layer, encontradas):
    for hijo in col_layer.children:
        if hijo.name.startswith(PREFIJO_AUX):
            encontradas.append(hijo)
        _capas(hijo, encontradas)
    return encontradas


@persistent
def ocultar_auxiliares(_=None):
    ocultos = []
    for escena in bpy.data.scenes:
        for vl in escena.view_layers:
            for capa in _capas(vl.layer_collection, []):
                capa.exclude = True            # fuera de la capa de vista: no se ve, no se exporta, no se hornea por error
                ocultos.append(capa.name)
    for col in bpy.data.collections:
        if col.name.startswith(PREFIJO_AUX):
            col.hide_render = True
            col.hide_viewport = True
    for ob in bpy.data.objects:
        if ob.name.startswith(PREFIJOS_PRUEBA):
            ob.hide_render = True
            ob.hide_viewport = True
            ocultos.append(ob.name)
    print("[UMBRAL] on_scene_load: ocultos", sorted(set(ocultos)))


def register():
    if ocultar_auxiliares not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(ocultar_auxiliares)


def unregister():
    if ocultar_auxiliares in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(ocultar_auxiliares)


# Al ejecutarse como bloque de texto registrado (al abrir el .blend) o con Run Script:
register()
bpy.app.timers.register(lambda: ocultar_auxiliares() or None, first_interval=0.1)
