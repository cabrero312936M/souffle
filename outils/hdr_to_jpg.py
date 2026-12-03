"""Convertit un panorama Radiance .hdr (RGBE, RLE) en JPG sRGB pour le casque.
Python pur + Pillow (pas de numpy). Exposition automatique (moyenne logarithmique), courbe filmique ACES.
Usage : python hdr_to_jpg.py entree.hdr sortie.jpg [largeur] [compensation_EV]
"""
import math, sys, time
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
out_w = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
ev = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
t0 = time.time()

data = open(src, "rb").read()
# --- en-tête
end = data.index(b"\n\n") + 2
nl = data.index(b"\n", end)
res = data[end:nl].decode().split()            # ex. -Y 2048 +X 4096
H, W = int(res[1]), int(res[3])
pos = nl + 1

# --- décodage RLE ligne par ligne : 4 canaux R, G, B, E stockés séparément
def scanline(pos):
    if data[pos] != 2 or data[pos + 1] != 2:
        raise ValueError("format RLE ancien non géré")
    pos += 4
    chans = []
    for _ in range(4):
        buf = bytearray()
        while len(buf) < W:
            c = data[pos]; pos += 1
            if c > 128:
                buf += bytes([data[pos]]) * (c - 128); pos += 1
            else:
                buf += data[pos:pos + c]; pos += c
        chans.append(buf)
    return chans, pos

rows = []
for y in range(H):
    ch, pos = scanline(pos)
    rows.append(ch)

# --- exposition automatique : moyenne logarithmique de la luminance (sur un échantillon)
def val(m, e):
    return 0.0 if e == 0 else (m + 0.5) * math.ldexp(1.0, e - 136)
acc, n = 0.0, 0
for y in range(0, H, 16):
    r, g, b, e = rows[y]
    for x in range(0, W, 16):
        ex = e[x]
        if ex:
            lum = 0.2126 * val(r[x], ex) + 0.7152 * val(g[x], ex) + 0.0722 * val(b[x], ex)
            acc += math.log(1e-6 + lum); n += 1
logavg = math.exp(acc / max(n, 1))
exposure = 0.18 / logavg * (2 ** ev)

# --- table (exposant, mantisse) -> octet sRGB, courbe ACES (Narkowicz) puis gamma sRGB
def aces(x):
    return max(0.0, min(1.0, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)))
def srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
LUT = []
for e in range(256):
    LUT.append(bytes(int(round(255 * srgb(aces(val(m, e) * exposure)))) for m in range(256)))

# --- image de sortie
img = Image.new("RGB", (W, H))
px = bytearray(W * H * 3)
i = 0
for y in range(H):
    r, g, b, e = rows[y]
    for x in range(W):
        t = LUT[e[x]]
        px[i] = t[r[x]]; px[i + 1] = t[g[x]]; px[i + 2] = t[b[x]]
        i += 3
img = Image.frombytes("RGB", (W, H), bytes(px))
if out_w != W:
    img = img.resize((out_w, out_w // 2), Image.LANCZOS)
img.save(dst, "JPEG", quality=86, optimize=True, progressive=True)
img.resize((1024, 512), Image.LANCZOS).save(dst.replace(".jpg", "_apercu.jpg"), "JPEG", quality=80)
print(f"{W}x{H} -> {img.size[0]}x{img.size[1]}  logavg={logavg:.4g}  exposure={exposure:.4g}  {time.time() - t0:.0f}s")
