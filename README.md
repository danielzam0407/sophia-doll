# Sophia (Doll)

El personaje, convertido a formatos que un navegador puede abrir. Nació de
`Sophia (Doll).zip` (118 MB comprimido, 334 MB adentro), que ni cabe en GitHub
—el tope por archivo son 100 MB— ni le sirve a ninguna herramienta web: venía en
`.fbx`, `.pskx`, `.dds`, `.tga`, `.psa` y `.blend`.

Lo que hay aquí sí se abre.

| | |
|---|---|
| **Visor en vivo** | https://danielzam0407.github.io/sophia-doll/ |
| **El modelo** | https://danielzam0407.github.io/sophia-doll/sophia.glb |
| **Peso** | 10.6 MB, todo adentro (geometría + 19 texturas embebidas) |
| **Tamaño real** | 1.82 m de alto, de pie sobre Y=0 |
| **Geometría** | 94,474 triángulos · 66,120 vértices · 8 draw calls · 392 huesos |
| **Validación** | glTF 2.0, **0 errores** en el validador de Khronos |

GitHub Pages sirve con `Access-Control-Allow-Origin: *`, así que ese `.glb` se
puede cargar desde cualquier página sin proxy.

## Usarlo

Un archivo, una línea:

```html
<script type="module" src="https://unpkg.com/@google/model-viewer@4/dist/model-viewer.min.js"></script>

<model-viewer
  src="https://danielzam0407.github.io/sophia-doll/sophia.glb"
  camera-controls auto-rotate shadow-intensity="1"
  style="width:100%;aspect-ratio:3/4;background:#0b0c0e">
</model-viewer>
```

Con three.js, ver [`index.html`](index.html) — trae encuadre automático desde la
caja envolvente, luz de tres puntos y **dibujo bajo demanda** (sin bucle de
animación: se repinta cuando la cámara cambia, y nada queda esperando un frame
que quizá no llegue).

## Qué hay

```
sophia.glb          el modelo, texturas embebidas — esto es lo que se usa
index.html          visor three.js
textures/           los 19 mapas sueltos, por si hay que re-tejer materiales
preview/            los renders que traía el paquete
source/             .fbx (con esqueleto), .pskx y .blend originales
herramientas/       build.py — el script exacto que produjo el .glb
```

## Los ocho materiales

Los nombres del FBX calzaron uno a uno con las texturas:

| material | base color | normal | ORM | otro |
|---|---|---|---|---|
| `Basic_Body` | `Body_BC` 2048 | `Body_N` 1024 | `Body_ARM` 1024 | |
| `Basic_Face` | `Face_BC` 2048 | `Face_N` 2048 | `Face_ARM` 1024 | |
| `Basic_Outer` | `Outer_BC` 2048 | `Outer_N` 1024 | `Outer_ARM` 512 | emisiva `Outer_E` |
| `Basic_Watch` | `Watch_BC` 1024 | `Watch_N` 512 | `Watch_ARM` 512 | |
| `Basic_Hair` | tinte `#241a16` + máscara | — | de `Hair__ASR` | alpha `MASK` 0.5 |
| `Basic_Eyelash` | tinte `#0e0a09` + máscara | — | — | alpha `BLEND` |
| `Basic_eye` | `eye_iris_blue03` | `T_Eye_Ball_N` | — | rugosidad 0.08 |
| `EyeAo` | negro + oclusión invertida | — | — | alpha `BLEND` |

## Las cinco decisiones que no son obvias

Si algo se ve raro, empieza por aquí. Están todas en
[`herramientas/build.py`](herramientas/build.py).

1. **Los normal maps `.dds` son BC5 de dos canales: el azul viene en 0.** Hay que
   reconstruir la Z con `z = √(1 − x² − y²)`. Sin eso la iluminación sale rota,
   y es el error que más fácil se cuela porque el archivo *abre* bien.
2. **El verde va volteado.** Unreal guarda los normales estilo DirectX (Y hacia
   abajo); glTF los quiere estilo OpenGL (Y hacia arriba). Si los relieves se ven
   invertidos —hundido donde debería sobresalir— quita el `y = -y` del script.
3. **`ARM` de Unreal ya es el `ORM` de glTF.** R=oclusión, G=rugosidad,
   B=metalicidad, en ese orden. No hubo que rebarajar canales.
4. **La escala va en la raíz, no en los vértices.** El FBX llega en unidades
   donde el personaje mide 0.018 de alto; glTF cuenta metros, así que la raíz
   lleva ×100 y Sophia queda de **1.82 m, de pie sobre Y=0**. Tiene que ir ahí y
   no en el nodo de la malla: glTF **ignora el transform de un nodo con skin**
   —manda el esqueleto—, y los 359 joints sí cuelgan de la raíz.
5. **Se quitó `COLOR_0`.** Era blanco en las mallas que importan y **negro** en
   el plano de sombra del ojo, donde habría pintado todo de negro. También se
   quitaron los `TANGENT` de los tres materiales sin normal map. Entre las dos
   cosas, medio mega menos.

Sobre el pelo: `Hair_DOU` no trae color, trae máscaras — el canal **verde** es la
opacidad de las tarjetas. `Hair__ASR` es AO / especular / rugosidad. El color del
pelo en el juego lo pone el material, no una textura, así que aquí va como tinte
plano; cámbialo en `build.py` si quieres otro tono.

## Lo que no está, y por qué

- **Las 7 animaciones `.psa`** (87 MB). Son formato de Unreal, ningún navegador
  las lee, y el FBX no traía animación —- el modelo llega en pose de bind.
- **Las texturas crudas** `.dds` / `.tga` (250 MB). Ningún navegador las abre.
  Están convertidas en `textures/`.
- **`Sophia (Doll).blend1`**, que es sólo el respaldo automático del `.blend`.

Todo eso sigue en el zip original. Este repo es para *usar* el personaje, no
para respaldarlo.

## Procedencia

Assets extraídos de **Lies of P** (Round8 Studio / NEOWIZ). Los derechos son de
ellos. Esto se publica como material de referencia y prototipado; no es un
paquete redistribuible ni tiene licencia de uso comercial.
