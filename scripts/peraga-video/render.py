"""Render klip peraga gerak (MP4 loop) gaya flat explainer.

Pakai (dari root repo):
  python3 -I scripts/peraga-video/render.py                 # semua gerakan -> public/gerakan-video/
  python3 -I scripts/peraga-video/render.py squat-kursi rdl # sebagian
  python3 -I scripts/peraga-video/render.py --kontak /tmp/k # + lembar kontak 5 bingkai (PNG) untuk cek visual
Butuh: Python 3.9+, Pillow, ffmpeg (libx264).
"""
import json
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PIL import Image, ImageDraw  # noqa: E402

import rig as R  # noqa: E402
from gerakan import GERAKAN  # noqa: E402

ROOT = HERE.parent.parent
OUT = ROOT / "public" / "gerakan-video"
W = H = 480
SS = 2
FPS = 30
SKALA_MAKS = 1.9

# ---------- palet ----------
NAVY = (18, 24, 51)
NAVY_2 = (26, 34, 70)
BAYANG = (11, 15, 34)
KUNING, KUNING_G = (255, 212, 59), (240, 160, 20)
KORAL, KORAL_G = (255, 94, 87), (214, 66, 62)
CYAN, CYAN_G = (0, 210, 211), (0, 160, 170)
KULIT, KULIT_G = (247, 201, 160), (226, 166, 122)
MINT, MINT_G = (29, 209, 161), (20, 160, 122)
BESI, BESI_G = (92, 104, 140), (64, 74, 104)
KAYU, KAYU_G = (191, 133, 86), (150, 100, 62)
TEMBOK, TEMBOK_G = (44, 56, 104), (36, 46, 88)
MATRAS, MATRAS_G = (30, 77, 107), (22, 58, 82)
RAMBUT = (43, 33, 30)
PUTIH = (255, 255, 255)
PIPI = (255, 150, 140)

GAYA = {
    "celana": (20, 19, KORAL, KORAL_G), "paha": (15, 14, KULIT, KULIT_G),
    "kering": (14, 12, KULIT, KULIT_G), "sepatu": (12, 12, CYAN, CYAN_G),
    "panggul": (30, 30, KORAL, KORAL_G), "bahu": (20, 20, KUNING, KUNING_G),
    "leher": (10, 10, KULIT, KULIT_G), "lengan_baju": (15, 14, KUNING, KUNING_G),
    "lengan_atas": (12, 11, KULIT, KULIT_G), "lengan_bawah": (11.5, 10, KULIT, KULIT_G),
    "tangan": (13, 13, KULIT, KULIT_G),
}
TORSO_LEBAR = [38, 35, 30]


def gelap(c, f=0.72):
    return tuple(int(v * f) for v in c)


# ---------- kamera ----------
class Kamera:
    def __init__(self, yaw, pitch):
        y, p = math.radians(yaw), math.radians(pitch)
        self.c = (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p))
        self.r = (math.cos(y), 0.0, -math.sin(y))
        self.u = (-math.sin(p) * math.sin(y), math.cos(p), -math.sin(p) * math.cos(y))
        self.s = 1.0
        self.ox = self.oy = 0.0
        self.maks = SKALA_MAKS

    def depth(self, v):
        return R.dot(v, self.c)

    def mentah(self, v):
        return R.dot(v, self.r), -R.dot(v, self.u)

    def proj(self, v):
        x, y = self.mentah(v)
        return ((x * self.s + self.ox) * SS, (y * self.s + self.oy) * SS)

    def pasang(self, bbox):
        x0, y0, x1, y1 = bbox
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        self.s = min(W * 0.82 / bw, H * 0.78 / bh, self.maks)
        self.ox = W / 2 - (x0 + x1) / 2 * self.s
        self.oy = H * 0.52 - (y0 + y1) / 2 * self.s


# ---------- primitif gambar ----------
def kapsul(d, a, b, w0, w1, warna):
    r0, r1 = w0 / 2, w1 / 2
    d.ellipse([a[0] - r0, a[1] - r0, a[0] + r0, a[1] + r0], fill=warna)
    d.ellipse([b[0] - r1, b[1] - r1, b[0] + r1, b[1] + r1], fill=warna)
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-3:
        return
    px, py = -dy / n, dx / n
    d.polygon([(a[0] + px * r0, a[1] + py * r0), (b[0] + px * r1, b[1] + py * r1),
               (b[0] - px * r1, b[1] - py * r1), (a[0] - px * r0, a[1] - py * r0)], fill=warna)


def sisi_bayang(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    if n < 1e-3:
        return 1.0, 0.0
    px, py = -dy / n, dx / n
    if px < 0 or (abs(px) < 1e-6 and py < 0):
        px, py = -px, -py
    return px, py


def kapsul_2tone(d, a, b, w0, w1, terang, bayang):
    kapsul(d, a, b, w0, w1, terang)
    px, py = sisi_bayang(a, b)
    kapsul(d, (a[0] + px * w0 * .25, a[1] + py * w0 * .25), (b[0] + px * w1 * .25, b[1] + py * w1 * .25),
           w0 * .5, w1 * .5, bayang)


def poligon_dunia(d, cam, titik, warna):
    d.polygon([cam.proj(t) for t in titik], fill=warna)


# ---------- kepala ----------
def kepala(d, cam, W_):
    pusat, hadap, atas, samping = W_["kepala"], W_["_hadap"], W_["_atas"], W_["_z"]
    c = cam.proj(pusat)
    r = R.KEPALA_R * cam.s * SS
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=KULIT)
    d.chord([c[0] - r, c[1] - r, c[0] + r, c[1] + r], -70, 70, fill=KULIT_G)

    f2 = cam.proj(R.add(pusat, hadap))
    u2 = cam.proj(R.add(pusat, atas))
    fx, fy = f2[0] - c[0], f2[1] - c[1]
    ux, uy = u2[0] - c[0], u2[1] - c[1]
    a_up = math.degrees(math.atan2(uy, ux))
    tanda = 1 if (ux * fy - uy * fx) > 0 else -1
    if math.hypot(fx, fy) < 0.25 * cam.s * SS:  # wajah menghadap lurus ke/dari kamera
        menghadap = R.dot(hadap, cam.c) > 0
        if not menghadap:
            d.ellipse([c[0] - r * 1.05, c[1] - r * 1.05, c[0] + r * 1.05, c[1] + r * 1.05], fill=RAMBUT)
            return
        a0, a1 = a_up - 80, a_up + 80
    else:
        a0, a1 = sorted((a_up - tanda * 115, a_up + tanda * 55))
    rr = r * 1.07
    d.chord([c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr], a0, a1, fill=RAMBUT)

    Rk = R.KEPALA_R

    def titik(maju, naik, geser):
        v = R.norm(R.add(R.add(R.mul(hadap, maju), R.mul(atas, naik)), R.mul(samping, geser)))
        return cam.proj(R.add(pusat, R.mul(v, Rk * 0.98))), R.dot(v, cam.c) + 0.15

    for sisi in (1, -1):
        p, vis = titik(0.82, 0.12, 0.42 * sisi)
        if vis > 0:
            re = r * 0.2 * min(1, vis + 0.3)
            d.ellipse([p[0] - re, p[1] - re * 1.15, p[0] + re, p[1] + re * 1.15], fill=PUTIH)
            pf = cam.proj(R.add(pusat, R.mul(hadap, Rk * 1.6)))
            ox, oy = pf[0] - p[0], pf[1] - p[1]
            on = math.hypot(ox, oy) or 1
            rp = re * 0.55
            q = (p[0] + ox / on * re * 0.35, p[1] + oy / on * re * 0.35)
            d.ellipse([q[0] - rp, q[1] - rp, q[0] + rp, q[1] + rp], fill=RAMBUT)
        p, vis = titik(0.7, -0.28, 0.62 * sisi)
        if vis > 0:
            rb = r * 0.13
            d.ellipse([p[0] - rb, p[1] - rb * 0.6, p[0] + rb, p[1] + rb * 0.6], fill=PIPI)
    p, vis = titik(0.9, -0.38, 0.0)
    if vis > 0:
        rm = r * 0.16
        d.arc([p[0] - rm, p[1] - rm, p[0] + rm, p[1] + rm], 20, 160, fill=RAMBUT, width=max(2, int(r * 0.07)))


# ---------- alat peraga ----------
def siapkan_alat(alat, frames):
    """Alat yang posisinya tetap sepanjang klip dihitung sekali dari semua bingkai."""
    tetap = {}
    semua = [v for Wf, _ in frames for k, v in Wf.items() if not k.startswith("_")]
    for a in alat:
        j = a["jenis"]
        if j == "matras":
            xs = [v[0] for v in semua]
            tetap["matras"] = (min(xs) - 12, max(xs) + 12)
        elif j == "kursi":
            Wd = min((Wf for Wf, _ in frames), key=lambda Wf: Wf["pelvis"][1])
            tetap["kursi"] = (Wd["pelvis"][0] + 4, max(20.0, Wd["pelvis"][1] - 14))
        elif j == "dinding":
            if a.get("posisi") == "depan":
                x = max(max(Wf["tangan_d"][0], Wf["tangan_j"][0]) for Wf, _ in frames) + 6.5
            else:
                x = min(min(Wf[n][0] for n in ("tl0a", "tl1b", "tl2b", "kepala")) for Wf, _ in frames) - 18
            tetap["dinding"] = (x, a.get("posisi", "belakang"))
        elif j == "band" and a.get("jangkar"):
            Wf = frames[0][0]
            off = a["jangkar"]
            tetap[f"jangkar"] = R.add((Wf["pelvis"][0], 0, 0), off)
    return tetap


def item_alat(alat, tetap, Wf, cam):
    """Kembalikan daftar (kunci_depth, fungsi_gambar)."""
    out = []
    for a in alat:
        j = a["jenis"]
        if j == "matras":
            x0, x1 = tetap["matras"]

            def g(d, x0=x0, x1=x1):
                poligon_dunia(d, cam, [(x0, 0, -26), (x1, 0, -26), (x1, 0, 26), (x0, 0, 26)], MATRAS)
                poligon_dunia(d, cam, [(x0, 0, 26), (x1, 0, 26), (x1, -2.5, 26), (x0, -2.5, 26)], MATRAS_G)
            out.append((-1e6, g))
        elif j == "kursi":
            x0, t = tetap["kursi"]

            def g(d, x0=x0, t=t):
                lebar, z = 30, 16
                ruas = []
                for x, zz in ((x0, -z), (x0 - lebar, -z), (x0, z), (x0 - lebar, z)):
                    ruas.append(((x, 0, zz), (x, t, zz), 6.5))
                ruas += [((x0, t, -z), (x0, t, z), 8), ((x0 - lebar, t, -z), (x0 - lebar, t, z), 8),
                         ((x0, t, z), (x0 - lebar, t, z), 8), ((x0, t, -z), (x0 - lebar, t, -z), 8),
                         ((x0 - lebar, t, -z), (x0 - lebar, t + 45, -z), 6.5),
                         ((x0 - lebar, t, z), (x0 - lebar, t + 45, z), 6.5),
                         ((x0 - lebar, t + 45, -z), (x0 - lebar, t + 45, z), 8)]
                for p0, p1, w in ruas:
                    kapsul_2tone(d, cam.proj(p0), cam.proj(p1), w * cam.s * SS, w * cam.s * SS, KAYU, KAYU_G)
            out.append((-1e5, g))
        elif j == "dinding":
            x, pos = tetap["dinding"]

            def g(d, x=x):
                poligon_dunia(d, cam, [(x, 0, -45), (x, 175, -45), (x, 175, 45), (x, 0, 45)], TEMBOK)
                poligon_dunia(d, cam, [(x, 0, 45), (x, 175, 45), (x - 6, 175, 45), (x - 6, 0, 45)], TEMBOK_G)
            out.append((-1e5 if pos == "belakang" else 1e5, g))
        elif j in ("kb", "db", "tas"):
            tangan = a.get("tangan", "d")
            if tangan == "dua":
                pos = R.mul(R.add(Wf["tangan_d"], Wf["tangan_j"]), 0.5)
            else:
                pos = Wf[f"tangan_{tangan}"]
            kunci = cam.depth(pos) + 3

            def g(d, pos=pos, j=j):
                c = cam.proj(pos)
                s = cam.s * SS
                if j == "kb":
                    bola = cam.proj(R.add(pos, (0, -9, 0)))
                    rb = 9.5 * s
                    d.ellipse([c[0] - 6 * s, c[1] - 6 * s, c[0] + 6 * s, c[1] + 6 * s], outline=BESI_G,
                              width=int(3 * s))
                    d.ellipse([bola[0] - rb, bola[1] - rb, bola[0] + rb, bola[1] + rb], fill=BESI)
                    d.chord([bola[0] - rb, bola[1] - rb, bola[0] + rb, bola[1] + rb], -70, 70, fill=BESI_G)
                elif j == "db":
                    a0 = cam.proj(R.add(pos, (0, 0, 8)))
                    a1 = cam.proj(R.add(pos, (0, 0, -8)))
                    kapsul(d, a0, a1, 4 * s, 4 * s, BESI_G)
                    for e in (a0, a1):
                        kapsul_2tone(d, e, e, 11 * s, 11 * s, BESI, BESI_G)
                else:
                    a0 = cam.proj(R.add(pos, (0, -4, 0)))
                    a1 = cam.proj(R.add(pos, (0, -18, 0)))
                    kapsul_2tone(d, a0, a1, 20 * s, 20 * s, MINT, MINT_G)
            out.append((kunci, g))
        elif j == "band":
            p0 = Wf[a["dari"]]
            p1 = tetap["jangkar"] if a.get("jangkar") else Wf[a["ke"]]
            kunci = max(cam.depth(p0), cam.depth(p1)) + 2

            def g(d, p0=p0, p1=p1):
                kapsul(d, cam.proj(p0), cam.proj(p1), 3.2 * cam.s * SS, 3.2 * cam.s * SS, MINT)
            out.append((kunci, g))
    return out


# ---------- gambar satu bingkai ----------
def gambar(Wf, p, cam, alat, tetap):
    img = Image.new("RGB", (W * SS, H * SS), NAVY)
    d = ImageDraw.Draw(img)
    g = (W * SS / 2, H * SS * 0.5)
    rg = 190 * SS
    d.ellipse([g[0] - rg, g[1] - rg, g[0] + rg, g[1] + rg], fill=NAVY_2)
    for x, y, r, col in ((40, 60, 4, CYAN), (430, 90, 5, KUNING), (70, 300, 3, KORAL), (420, 330, 4, CYAN)):
        d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=col)

    item = item_alat(alat, tetap, Wf, cam)
    xs = [v[0] for k, v in Wf.items() if not k.startswith("_")]
    cx, lx = (min(xs) + max(xs)) / 2, (max(xs) - min(xs)) / 2 + 20
    bayang = [(cx + lx * math.cos(t), 0, 30 * math.sin(t)) for t in [i * math.pi / 24 for i in range(48)]]
    item.append((-5e5, lambda d: poligon_dunia(d, cam, bayang, BAYANG)))

    # sisi jauh = sisi yang bahu+pinggulnya lebih jauh dari kamera
    dd = cam.depth(Wf["bahu_d"]) + cam.depth(Wf["pinggul_d"])
    dj = cam.depth(Wf["bahu_j"]) + cam.depth(Wf["pinggul_j"])
    jauh = None if abs(dd - dj) < 4 else ("j" if dj < dd else "d")

    ruas = R.ruas(Wf, p)
    torso = [r for r in ruas if r[2].startswith("torso")]
    for i, (a, b, bagian, sisi) in enumerate(ruas):
        if bagian.startswith("torso"):
            continue
        kunci = (cam.depth(a) + cam.depth(b)) / 2 + i * 1e-3
        if sisi is not None and sisi == jauh:
            kunci -= 25
        if bagian in ("bahu", "panggul"):
            kunci -= 2

        def gs(d, a=a, b=b, bagian=bagian, sisi=sisi):
            w0, w1, c1, c2 = GAYA[bagian]
            if sisi is not None and sisi == jauh:
                c1, c2 = gelap(c1), gelap(c2)
            k = cam.s * SS
            kapsul_2tone(d, cam.proj(a), cam.proj(b), w0 * k, w1 * k, c1, c2)
        item.append((kunci, gs))

    kt = sum(cam.depth(a) + cam.depth(b) for a, b, _, _ in torso) / 6 - 2

    def gt(d):
        k = cam.s * SS
        perut = p.get("perut", 1.0)
        lebar = [TORSO_LEBAR[0] * perut, TORSO_LEBAR[1] * (0.5 + 0.5 * perut), TORSO_LEBAR[2]]
        for lapis in (0, 1):
            for i, (a, b, _, _) in enumerate(torso):
                w0, w1 = lebar[i] * k, lebar[min(i + 1, 2)] * k
                A, B = cam.proj(a), cam.proj(b)
                if lapis == 0:
                    kapsul(d, A, B, w0, w1, KUNING)
                else:
                    px, py = sisi_bayang(A, B)
                    kapsul(d, (A[0] + px * w0 * .25, A[1] + py * w0 * .25),
                           (B[0] + px * w1 * .25, B[1] + py * w1 * .25), w0 * .5, w1 * .5, KUNING_G)
    item.append((kt, gt))
    item.append((cam.depth(Wf["kepala"]) + 1, lambda d: kepala(d, cam, Wf)))

    item.sort(key=lambda x: x[0])
    for _, fn in item:
        fn(d)
    return img.resize((W, H), Image.LANCZOS)


# ---------- satu klip ----------
def bingkai(g):
    n = int(g["detik"] * FPS)
    frames = []
    for i in range(n):
        p = dict(R.NETRAL)
        p.update(g["pose"](i / n))
        kontak = p.pop("kontak", None) or g.get("kontak")
        Wf = R.pose_dunia(p, kontak=kontak)
        Wf = R.tambatkan(Wf, p, tambat=g.get("tambat"), x_tetap=g.get("x_tetap", "pelvis"))
        frames.append((Wf, p))
    return frames


def periksa(gid, g, frames):
    """Pagar keselamatan & kewajaran. Kembalikan ringkasan; raise bila melanggar."""
    maks = 0.0
    for Wf, p in frames:
        if p["orient"] == "berdiri":
            for s in "dj":
                maks = max(maks, R.tekuk_lutut(p, s))
    batas = g.get("batas_lutut")
    if batas is not None and maks > batas:
        raise AssertionError(f"{gid}: tekuk lutut {maks:.0f}° > batas {batas}°")
    # titik tapak wajib menempel lantai (toleransi 3 satuan)
    melayang = 0.0
    for nama in g.get("wajib_napak", []):
        for Wf, _ in frames:
            melayang = max(melayang, Wf[nama][1])
    return maks, melayang


def render_klip(gid, g, kontak_dir=None):
    frames = bingkai(g)
    lutut, melayang = periksa(gid, g, frames)
    alat = g.get("alat", [])
    tetap = siapkan_alat(alat, frames)

    cam = Kamera(*g.get("kamera", (30, 12)))
    if g.get("fokus"):
        cam.maks = 4.0
    xs, ys = [], []
    fokus = g.get("fokus")
    for Wf, _ in frames[:: max(1, len(frames) // 30)]:
        for k, v in Wf.items():
            if k.startswith("_") or (fokus and k not in fokus):
                continue
            x, y = cam.mentah(v)
            xs.append(x)
            ys.append(y)
        hx, hy = cam.mentah(Wf["kepala"])
        xs += [hx - R.KEPALA_R, hx + R.KEPALA_R]
        ys += [hy - R.KEPALA_R * 1.1, hy + R.KEPALA_R]
    if not fokus:
        ys.append(cam.mentah((0, 0, 0))[1] + 6)
    cam.pasang((min(xs) - 12, min(ys) - 8, max(xs) + 12, max(ys) + 6))

    OUT.mkdir(parents=True, exist_ok=True)
    mp4 = OUT / f"{gid}.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "26",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(mp4)],
        stdin=subprocess.PIPE)
    kontak = []
    langkah = max(1, len(frames) // 5)
    for i, (Wf, p) in enumerate(frames):
        img = gambar(Wf, p, cam, alat, tetap)
        ff.stdin.write(img.tobytes())
        if kontak_dir and i % langkah == 0 and len(kontak) < 5:
            kontak.append(img)
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg gagal untuk {gid}")
    if kontak_dir:
        lembar = Image.new("RGB", (W * len(kontak), H), NAVY)
        for k, im in enumerate(kontak):
            lembar.paste(im, (k * W, 0))
        Path(kontak_dir).mkdir(parents=True, exist_ok=True)
        lembar.save(Path(kontak_dir) / f"{gid}.png")
    return mp4.stat().st_size, lutut, melayang


def main(argv):
    kontak_dir = None
    if "--kontak" in argv:
        i = argv.index("--kontak")
        kontak_dir = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    ids = argv or list(GERAKAN)
    gagal = []
    for gid in ids:
        g = GERAKAN[gid]
        try:
            ukuran, lutut, melayang = render_klip(gid, g, kontak_dir)
            catatan = f" ⚠ tapak melayang {melayang:.1f}" if melayang > 3 else ""
            print(f"{gid:22s} {ukuran // 1024:4d} KB  lutut maks {lutut:3.0f}°{catatan}")
        except AssertionError as e:
            gagal.append(str(e))
            print(f"{gid:22s} GAGAL: {e}")
    # manifes = semua MP4 yang ada (bukan cuma yang barusan dirender)
    ada = sorted(p.stem for p in OUT.glob("*.mp4"))
    (OUT / "index.json").write_text(json.dumps(ada) + "\n")
    if gagal:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
