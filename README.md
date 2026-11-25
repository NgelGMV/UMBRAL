# UMBRAL

Videojuego de terror en primera persona para el proyecto semestral de Animación y Producción Audiovisual (FISC, UTP).
Estás encerrado en un hotel abandonado: un solo mapa de 20 × 40 m con 10 habitaciones encadenadas. Para salir hay que abrir
las 10 puertas, y no todas se abren igual. Cuando las luces parpadean, el espectro va a recorrer las habitaciones abiertas:
escóndete en un clóset, porque si te encuentra dentro de la misma habitación te atrapa.

Integrantes: Angel Márquez y Eriol Tuñón.

## Cómo abrirlo

1. Instala **Unity 6000.6.6f1** desde Unity Hub (con otra versión de Unity 6 puede pedir actualizar el proyecto).
2. Clona el repositorio:
   ```
   git clone https://github.com/NgelGMV/UMBRAL.git
   ```
3. En Unity Hub: **Add > Add project from disk** y elige la carpeta clonada. La primera vez tarda unos minutos porque Unity genera la carpeta `Library`.
4. Abre la escena `Assets/UMBRAL/Scenes/Menu.unity` y presiona **Play**.

## Controles

| Tecla | Acción |
|---|---|
| W A S D | Moverse |
| Shift | Correr |
| Ratón | Mirar |
| E | Interactuar (puertas, cajones, clósets, palancas, notas, teclado, fusibles) |
| 0 a 9 | Escribir el código en un teclado (Retroceso borra, E lo suelta) |
| Esc | Pausa |
| R | Reintentar desde la última habitación alcanzada (al ser atrapado) |
| M | Volver al menú (en pausa, derrota o victoria) |

## Las 10 habitaciones

El recorrido va en zigzag de sur a norte. La recepción es zona segura.

| # | Habitación | Cómo se abre su puerta |
|---|---|---|
| 1 | Recepción | Puerta 001: se abre con E |
| 2 | Dormitorio | Puerta 002: llave escondida en uno de 3 cajones |
| 3 | Salón | Puerta 003: palanca escondida (1 de 3 sitios) |
| 4 | Cuarto de servicio | Puerta 004: se abre con E, pero la habitación está a oscuras hasta encontrar el interruptor |
| 5 | Oficina | Puerta 005: teclado con código de 3 dígitos; el código está en una nota (1 de 3 sitios). Al abrirla, el espectro aparece siempre |
| 6 | Guardarropa | Puerta 006: se abre con E |
| 7 | Cuarto eléctrico | Puerta 007: sin corriente; hay que reunir 3 fusibles (6 sitios posibles) y colocarlos en la caja |
| 8 | Dormitorio doble | Puerta 008: llave escondida en uno de 4 cajones |
| 9 | Biblioteca | Puerta 009: dos palancas (2 de 4 sitios), casi a oscuras |
| 10 | Sala final | Puerta 010: teclado; el código está repartido en 3 notas, un dígito en cada una |

La llave, las palancas, las notas, los fusibles y los códigos cambian de sitio o de valor en cada partida.

## Pipeline Blender → Unity

1. **Blocking (Fase 1):** menú **UMBRAL > 0. Blocking del mapa (ProBuilder)** arma `Scenes/Blocking.unity` con cubos de ProBuilder
   (losa de 20 × 40 m, muros con los vanos de las 10 puertas, pilares) y lo exporta a `Blender/Referencias/UMBRAL_Blocking.obj`,
   que está importado en el `.blend` (colección `AUX_Referencias`) como referencia arquitectónica.
2. **Kit modular (Fase 2):** `Blender/umbral_kit.py` modela los assets a escala 1:1 (metros) con el origen en el pivote de uso
   (la puerta, en la bisagra) y exporta los FBX a `Assets/UMBRAL/Models` (Y-Up, adelante -Z, escala aplicada).
3. **Segunda etapa:** `Blender/umbral_pipeline.py`
   - **Geometry Nodes:** el grupo `GN_Cornisa` genera las cornisas con molduras y dentículos; un mismo grupo da el módulo de 2 m
     (`EST_Cornisa`) y el de 1 m (`EST_CornisaMedia`).
   - **Horneado:** modelos de alta resolución de la puerta y del marco (colección `AUX_AltaResolucion`) horneados en Cycles a mapas
     Normal (2048 px) y Ambient Occlusion (1024 px) sobre la malla de juego: `T_Puerta_N/AO`, `T_MarcoPuerta_N/AO`.
     Canal UV0 = desdoblado para los mapas horneados; canal UV1 = UV en metros para la madera repetida.
   - **Asset Browser:** los 31 assets y el grupo de nodos están marcados, con catálogos (`UMBRAL/Estructura`, `Interactivos`,
     `Props`, `Entidad`, `Procedural`, archivo `Blender/blender_assets.cats.txt`), etiquetas y descripción.
4. **`Blender/on_scene_load.py`:** guardado dentro del `.blend` como texto registrado; al abrir el archivo oculta y excluye las
   colecciones `AUX_*` y las luces de prueba, para que al reimportar en Unity solo llegue el kit (requiere permitir la ejecución
   automática de scripts en Blender).
5. **Unity (Fases 3 y 4):** menú **UMBRAL > 1. Preparar materiales y prefabs** y **UMBRAL > 2. Construir el juego**.
   - `Assets/UMBRAL/Shaders/SG_UMBRAL_PBR.shadergraph`: Shader Graph Lit con color base y tiling, normal de detalle con intensidad,
     normal y AO horneados (UV0), metálico, suavidad, opacidad y selección de canal UV. Lo usan los materiales del entorno.
   - Texturas de color en sRGB; mapas normales como *Normal Map* y AO como dato lineal (Non-Color).
   - Iluminación URP: luz direccional de luna, lámparas y candelabros con luces puntuales, volumen con Bloom, Tonemapping y Vignette.

## Estructura

- `Assets/UMBRAL/Scenes`: `Menu` (pantalla de inicio), `Hotel` (el mapa) y `Blocking` (white-boxing con ProBuilder).
- `Assets/UMBRAL/Scripts`: lógica del juego.
- `Assets/UMBRAL/Editor/ConstructorNiveles.cs`: arma el blocking y las dos escenas del juego con el kit modular (menú **UMBRAL** del editor).
- `Assets/UMBRAL/Models`, `Prefabs`, `Materials`, `Shaders`, `Textures`, `Audio`: assets del juego.
- `Blender/UMBRAL_Kit.blend`: kit modular (31 assets), espectro, modelos de alta resolución y referencia del blocking.

Las escenas se generan con el constructor: los cambios hechos a mano en una escena se pierden al reconstruir.
