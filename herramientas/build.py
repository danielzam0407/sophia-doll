# -*- coding: utf-8 -*-
"""Arma un GLB web-ready de Sophia a partir del FBX convertido + las texturas crudas."""
import io, json, os, struct, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.abspath(__file__))
TEX  = os.path.join(ROOT, "sophia", "Sophia (Doll)", "Sophia (Doll)", "Raw Files", "Tex")
OUT  = os.path.join(ROOT, "dist")
os.makedirs(os.path.join(OUT, "textures"), exist_ok=True)

def tex(name):
    return Image.open(os.path.join(TEX, name))

# ---------- conversiones de textura ----------

def color(name, size, q=88):
    """Base color / emisiva -> JPEG sRGB."""
    im = tex(name).convert("RGB").resize((size, size), Image.LANCZOS)
    return im, "image/jpeg", dict(format="JPEG", quality=q, subsampling=0, optimize=True)

def normal_bc5(name, size):
    """BC5 de 2 canales -> normal RGB con Z reconstruida y verde volteado (UE DirectX -> glTF OpenGL)."""
    im = tex(name).convert("RGB").resize((size, size), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    x = a[..., 0] * 2.0 - 1.0
    y = a[..., 1] * 2.0 - 1.0
    y = -y                                          # UE guarda Y hacia abajo
    z = np.sqrt(np.clip(1.0 - x * x - y * y, 0.0, 1.0))
    out = np.stack([x, y, z], -1) * 0.5 + 0.5
    im = Image.fromarray((out * 255.0 + 0.5).astype(np.uint8), "RGB")
    return im, "image/jpeg", dict(format="JPEG", quality=95, subsampling=0, optimize=True)

def normal_rgb(name, size):
    """Normal ya de 3 canales: solo voltear el verde."""
    im = tex(name).convert("RGB").resize((size, size), Image.LANCZOS)
    a = np.asarray(im).copy()
    a[..., 1] = 255 - a[..., 1]
    return Image.fromarray(a, "RGB"), "image/jpeg", dict(format="JPEG", quality=95, subsampling=0, optimize=True)

def orm(name, size):
    """ARM de Unreal (R=AO, G=Rough, B=Metal) ya es el layout ORM de glTF."""
    im = tex(name).convert("RGB").resize((size, size), Image.LANCZOS)
    return im, "image/jpeg", dict(format="JPEG", quality=92, subsampling=0, optimize=True)

def orm_from(size, ao=None, rough=None, metal=None, rough_default=200, metal_default=0):
    """Arma un ORM desde canales sueltos."""
    def ch(src, default):
        if src is None:
            return np.full((size, size), default, np.uint8)
        img, idx = src
        c = img.convert("RGBA" if "A" in img.mode else "RGB").getchannel(idx)
        return np.asarray(c.resize((size, size), Image.LANCZOS))
    a = np.stack([ch(ao, 255), ch(rough, rough_default), ch(metal, metal_default)], -1)
    return Image.fromarray(a, "RGB"), "image/jpeg", dict(format="JPEG", quality=92, subsampling=0, optimize=True)

def mask_alpha(base_rgb, mask_img, mask_idx, size):
    """RGB plano + un canal de otra textura como alfa -> PNG RGBA."""
    m = mask_img.getchannel(mask_idx).resize((size, size), Image.LANCZOS)
    if isinstance(base_rgb, tuple):
        rgb = Image.new("RGB", (size, size), base_rgb)
    else:
        rgb = base_rgb.convert("RGB").resize((size, size), Image.LANCZOS)
    rgb.putalpha(m)
    return rgb, "image/png", dict(format="PNG", optimize=True)

# ---------- las 8 recetas, una por material ----------
# nombre glTF -> (baseColor, normal, ORM, emisiva, alphaMode, baseColorFactor, extras)
BUILD = {}

BUILD["body"] = dict(
    bc=color("T_CH_NPC_SophiaDoll_01A_Basic_Body_BC.dds", 2048),
    n=normal_bc5("T_CH_NPC_SophiaDoll_01A_Basic_Body_N.dds", 1024),
    orm=orm("T_CH_NPC_SophiaDoll_01A_Basic_Body_ARM.tga", 1024),
)
BUILD["face"] = dict(
    bc=color("T_CH_NPC_SophiaDoll_01A_Basic_Face_BC.dds", 2048),
    n=normal_bc5("T_CH_NPC_SophiaDoll_01A_Basic_Face_N.dds", 2048),
    orm=orm("T_CH_NPC_SophiaDoll_01A_Basic_Face_ARM.tga", 1024),
)
BUILD["outer"] = dict(
    bc=color("T_CH_NPC_Sophia_01A_Basic_Outer_BC.dds", 2048),
    n=normal_bc5("T_CH_NPC_Sophia_01A_Basic_Outer_N.dds", 1024),
    orm=orm("T_CH_NPC_Sophia_01A_Basic_Outer_ARM.tga", 512),
    em=color("T_CH_NPC_Sophia_01A_Basic_Outer_E.tga", 1024, q=90),
)
BUILD["watch"] = dict(
    bc=color("T_CH_NPC_SophiaDoll_01A_Basic_Watch_BC.dds", 1024),
    n=normal_bc5("T_CH_NPC_SophiaDoll_01A_Basic_Watch_N.dds", 512),
    orm=orm("T_CH_NPC_SophiaDoll_01A_Basic_Watch_ARM.dds", 512),
)
# Pelo: DOU.G es la mascara de opacidad; ASR es R=AO G=especular B=rugosidad.
_dou = tex("T_CH_NPC_SophiaDoll_01A_Basic_Hair_DOU.dds")
_asr = tex("T_CH_NPC_SophiaDoll_01A_Basic_Hair__ASR.dds")
BUILD["hair"] = dict(
    bc=mask_alpha((36, 26, 22), _dou, 1, 1024),
    orm=orm_from(1024, ao=(_asr, 0), rough=(_asr, 2), metal=None),
    alpha="MASK", cutoff=0.5,
)
# Pestanas: el dds es una mascara en escala de grises.
_lash = tex("T_CH_NPC_SophiaDoll_01A_Basic_Eyelash.dds")
BUILD["eyelash"] = dict(
    bc=mask_alpha((14, 10, 9), _lash, 0, 512),
    alpha="BLEND", rough=0.55, metal=0.0,
)
BUILD["eye"] = dict(
    bc=color("eye_iris_blue03.png", 1024, q=92),
    n=normal_rgb("T_Eye_Ball_N.png", 512),
    rough=0.08, metal=0.0,
)
# Sombra de cuenca: plano negro cuya opacidad sale de la oclusion.
import numpy as _np
_eyeao = tex("T_EyeOcclusion.png").convert("RGB").resize((256, 256), Image.LANCZOS)
_a = ((255 - _np.asarray(_eyeao.getchannel(0)).astype(_np.float32)) * 0.6).astype(_np.uint8)
_shadow = Image.new("RGB", (256, 256), (0, 0, 0))
_shadow.putalpha(Image.fromarray(_a, "L"))
BUILD["eyeao"] = dict(
    bc=(_shadow, "image/png", dict(format="PNG", optimize=True)),
    alpha="BLEND", rough=1.0, metal=0.0,
)

MATCH = {  # nombre de material en el FBX -> receta
    "MI_CH_NPC_SophiaDoll_01A_Basic_Body": "body",
    "MI_CH_NPC_SophiaDoll_01A_Basic_Face": "face",
    "MI_CH_NPC_SophiaDoll_01A_Basic_Outer": "outer",
    "MI_CH_NPC_SophiaDoll_01A_Basic_Watch": "watch",
    "MI_NPC_SophiaDoll_01A_Basic_Hair": "hair",
    "MI_CH_NPC_SophiaDoll_01A_Basic_Eyelash": "eyelash",
    "MI_CH_NPC_SophiaDoll_01A_Basic_eye": "eye",
    "MI_NPC_SophiaDoll_01A_EyeAo": "eyeao",
}

# ---------- reempaque del GLB ----------

def load_glb(path):
    d = open(path, "rb").read()
    assert d[:4] == b"glTF"
    off, js, bn = 12, None, b""
    while off < len(d):
        ln, ty = struct.unpack_from("<II", d, off); off += 8
        if ty == 0x4E4F534A: js = json.loads(d[off:off + ln])
        elif ty == 0x004E4942: bn = d[off:off + ln]
        off += ln
    return js, bn

def encode(entry, name):
    im, mime, kw = entry
    buf = io.BytesIO(); im.save(buf, **kw)
    data = buf.getvalue()
    ext = "jpg" if mime == "image/jpeg" else "png"
    with open(os.path.join(OUT, "textures", f"{name}.{ext}"), "wb") as f:
        f.write(data)
    return data, mime, f"{name}.{ext}", im.size

g, BIN = load_glb(os.path.join(ROOT, "out", "sophia.glb"))

# 1. fuera COLOR_0 (blanco donde importa, negro en el plano del ojo) y fuera los
#    TANGENT de los materiales que no llevan normal map.
for mi, mesh in enumerate(g["meshes"]):
    for prim in mesh["primitives"]:
        prim["attributes"].pop("COLOR_0", None)
        if "n" not in BUILD[MATCH[g["materials"][prim["material"]]["name"]]]:
            prim["attributes"].pop("TANGENT", None)

# 2. accessors vivos, y su renumeracion
alive = []
def keep(i):
    if i not in alive: alive.append(i)
    return i
for mesh in g["meshes"]:
    for prim in mesh["primitives"]:
        for a in prim["attributes"].values(): keep(a)
        if "indices" in prim: keep(prim["indices"])
for sk in g.get("skins", []):
    if "inverseBindMatrices" in sk: keep(sk["inverseBindMatrices"])
for an in g.get("animations", []):
    for smp in an["samplers"]: keep(smp["input"]); keep(smp["output"])
acc_map = {old: new for new, old in enumerate(alive)}

for mesh in g["meshes"]:
    for prim in mesh["primitives"]:
        prim["attributes"] = {k: acc_map[v] for k, v in prim["attributes"].items()}
        if "indices" in prim: prim["indices"] = acc_map[prim["indices"]]
for sk in g.get("skins", []):
    if "inverseBindMatrices" in sk: sk["inverseBindMatrices"] = acc_map[sk["inverseBindMatrices"]]
for an in g.get("animations", []):
    for smp in an["samplers"]:
        smp["input"] = acc_map[smp["input"]]; smp["output"] = acc_map[smp["output"]]

# 3. buffer nuevo: solo lo que sigue vivo, luego las imagenes
new_bin, new_views, view_map = bytearray(), [], {}
def push(data, extra=None):
    while len(new_bin) % 4: new_bin.append(0)
    off = len(new_bin); new_bin.extend(data)
    v = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
    if extra: v.update(extra)
    new_views.append(v); return len(new_views) - 1

accessors = []
for old in alive:
    acc = dict(g["accessors"][old])
    bvi = acc["bufferView"]
    if bvi not in view_map:
        bv = g["bufferViews"][bvi]
        o = bv.get("byteOffset", 0)
        extra = {k: bv[k] for k in ("byteStride", "target") if k in bv}
        view_map[bvi] = push(BIN[o:o + bv["byteLength"]], extra)
    acc["bufferView"] = view_map[bvi]
    accessors.append(acc)
g["accessors"] = accessors

geom_bytes = len(new_bin)

# 4. texturas
images, textures, report = [], [], []
def add_tex(entry, name, srgb):
    data, mime, fname, size = encode(entry, name)
    bvi = push(data)
    images.append({"name": name, "bufferView": bvi, "mimeType": mime})
    textures.append({"source": len(images) - 1, "sampler": 0})
    report.append((fname, size[0], len(data)))
    return len(textures) - 1

g["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]

# 5. materiales
new_mats = []
for m in g["materials"]:
    key = MATCH[m["name"]]
    r = BUILD[key]
    pbr = {"baseColorFactor": [1, 1, 1, 1],
           "metallicFactor": r.get("metal", 1.0 if "orm" in r else 0.0),
           "roughnessFactor": r.get("rough", 1.0 if "orm" in r else 0.5)}
    mat = {"name": m["name"], "alphaMode": r.get("alpha", "OPAQUE"), "doubleSided": key in ("hair", "eyelash", "eyeao"), "pbrMetallicRoughness": pbr}
    if r.get("cutoff") is not None: mat["alphaCutoff"] = r["cutoff"]
    if "bc" in r:  pbr["baseColorTexture"] = {"index": add_tex(r["bc"], f"{key}_basecolor", True)}
    if "orm" in r:
        i = add_tex(r["orm"], f"{key}_orm", False)
        pbr["metallicRoughnessTexture"] = {"index": i}
        mat["occlusionTexture"] = {"index": i}
    if "n" in r:   mat["normalTexture"] = {"index": add_tex(r["n"], f"{key}_normal", False)}
    if "em" in r:
        mat["emissiveTexture"] = {"index": add_tex(r["em"], f"{key}_emissive", True)}
        mat["emissiveFactor"] = [1, 1, 1]
    new_mats.append(mat)

g["materials"] = new_mats
g["images"] = images
g["textures"] = textures
g["bufferViews"] = new_views
g["buffers"] = [{"byteLength": len(new_bin)}]
g["asset"] = {"version": "2.0", "generator": "FBX2glTF + build.py (Sophia Doll web pack)"}
g.pop("extensionsUsed", None)

# 6. escala. El FBX llega en unidades donde el personaje mide 0.0182 de alto;
#    glTF cuenta metros, asi que la raiz lleva x100 -> 1.82 m, de pie sobre Y=0.
#    Va en la RAIZ y no en los vertices porque los 359 joints cuelgan de ella:
#    skinMatrix = jointGlobal * IBM, y escalar la raiz escala jointGlobal, que
#    es exactamente escalar el resultado. Escalar el nodo de la MALLA no serviria:
#    glTF ignora el transform de un nodo con skin (el esqueleto manda).
ESCALA = 100.0
raiz = g["nodes"][g["scenes"][g.get("scene", 0)]["nodes"][0]]
assert "matrix" not in raiz, "la raiz trae matrix; habria que multiplicarla, no asignar scale"
raiz["scale"] = [ESCALA, ESCALA, ESCALA]

# 7. escribir
js = json.dumps(g, separators=(",", ":")).encode()
js += b" " * (-len(js) % 4)
new_bin.extend(b"\0" * (-len(new_bin) % 4))
glb = (b"glTF" + struct.pack("<II", 2, 12 + 8 + len(js) + 8 + len(new_bin))
       + struct.pack("<II", len(js), 0x4E4F534A) + js
       + struct.pack("<II", len(new_bin), 0x004E4942) + bytes(new_bin))
path = os.path.join(OUT, "sophia.glb")
open(path, "wb").write(glb)

tris = sum(g["accessors"][p["indices"]]["count"] // 3 for m in g["meshes"] for p in m["primitives"])
print(f"geometria: {geom_bytes/1e6:.2f} MB  |  {tris:,} triangulos  |  {len(g['nodes'])} nodos")
for fname, size, nb in report:
    print(f"  {fname:<28} {size}px  {nb/1e6:.2f} MB")
print(f"TOTAL GLB: {len(glb)/1e6:.2f} MB -> {path}")
