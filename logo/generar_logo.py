from PIL import Image, ImageDraw, ImageFilter
import math

S = 1024  # lienzo de trabajo

def bez(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        x = (1-t)**3*p0[0] + 3*(1-t)**2*t*p1[0] + 3*(1-t)*t**2*p2[0] + t**3*p3[0]
        y = (1-t)**3*p0[1] + 3*(1-t)**2*t*p1[1] + 3*(1-t)*t**2*p2[1] + t**3*p3[1]
        out.append((x, y))
    return out

def shield_points():
    pts = []
    pts += [(512, 70)]
    pts += bez((512, 70), (610, 130), (740, 160), (880, 165))      # arriba derecha
    pts += bez((880, 165), (890, 520), (820, 800), (512, 960))      # lado derecho
    pts += bez((512, 960), (204, 800), (134, 520), (144, 165))      # lado izquierdo
    pts += bez((144, 165), (284, 160), (414, 130), (512, 70))       # arriba izquierda
    return pts

def gradient(size, c1, c2):
    g = Image.new("RGB", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            t = (x * 0.35 + y * 0.65) / size
            px[x, y] = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    return g

def make_shield():
    pts = shield_points()
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    base = gradient(S, (124, 58, 237), (6, 182, 212))   # violeta -> cian
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(base, (0, 0), mask)

    # brillo suave en la mitad izquierda (profundidad)
    hl = Image.new("L", (S, S), 0)
    ImageDraw.Draw(hl).polygon([p for p in pts if p[0] <= 512] + [(512, 960), (512, 70)], fill=255)
    hl = Image.composite(hl, Image.new("L", (S, S), 0), mask).point(lambda v: 34 if v else 0)
    img.paste(Image.new("RGBA", (S, S), (255, 255, 255, 255)), (0, 0), hl)

    # borde interior fino
    inner = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner).polygon(pts, fill=255)
    inner_small = inner.filter(ImageFilter.MinFilter(41))
    ring = Image.composite(inner, Image.new("L", (S, S), 0), mask)
    ring = Image.eval(ImageChops_sub(ring, inner_small), lambda v: v)
    return img, mask

def ImageChops_sub(a, b):
    from PIL import ImageChops
    return ImageChops.subtract(a, b)

def draw_A(img):
    d = ImageDraw.Draw(img)
    w = 92
    apex = (512, 285)
    left = (350, 740)
    right = (674, 740)
    white = (255, 255, 255, 255)
    # patas
    d.line([left, apex, right], fill=white, width=w, joint="curve")
    for p in (left, apex, right):
        d.ellipse([p[0]-w/2, p[1]-w/2, p[0]+w/2, p[1]+w/2], fill=white)
    # barra transversal
    d.line([(408, 590), (616, 590)], fill=white, width=70)
    # "bloqueo": barra diagonal tipo prohibido, sutil, en cian claro
    return img

def build():
    shield, mask = make_shield()
    # sombra
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh.paste((10, 8, 40, 110), (0, 12), mask)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    out = Image.alpha_composite(sh, shield)
    out = draw_A(out)
    return out

if __name__ == "__main__":
    import sys, os
    logo = build()
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    logo.resize((512, 512), Image.LANCZOS).save(f"{outdir}/logo512.png")
    for s in (16, 32, 48, 128):
        logo.resize((s, s), Image.LANCZOS).save(f"{outdir}/icon{s}.png")
    logo.save(f"{outdir}/adblyap.ico", sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
    # vista previa sobre fondos claro/oscuro
    prev = Image.new("RGB", (1100, 560), (15, 23, 30))
    ImageDraw.Draw(prev).rectangle([550, 0, 1100, 560], fill=(244, 247, 248))
    big = logo.resize((380, 380), Image.LANCZOS)
    prev.paste(big, (80, 40), big)
    prev.paste(big, (630, 40), big)
    x = 90
    for s in (128, 48, 32, 16):
        im = logo.resize((s, s), Image.LANCZOS)
        prev.paste(im, (x, 440), im)
        prev.paste(im, (x + 550, 440), im)
        x += s + 30
    prev.save(f"{outdir}/preview.png")
