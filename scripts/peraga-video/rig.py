"""Rig 3D figur peraga: kinematika maju + orientasi global + penambatan lantai.

Koordinat badan (sebelum orientasi global): x = depan, y = atas, z = sisi "d" (dekat kamera).
Semua sudut dalam derajat. Lihat README.md di folder ini.
"""
import math

# ---- tulang (satuan dunia) — proporsi "dewasa" yang disetujui Reza 2026-12-17
PAHA = 33
KERING = 33
TELAPAK = 12
TORSO = 46
LEHER = 6
KEPALA_R = 18
L_ATAS = 25
L_BAWAH = 23
PINGGUL_Z = 8
BAHU_Z = 12
BAHU_TURUN = 3

rad = math.radians


# ---------- vektor kecil ----------
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(v, s):
    return (v[0] * s, v[1] * s, v[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(v):
    n = math.sqrt(dot(v, v))
    return mul(v, 1 / n) if n > 1e-9 else (0.0, 0.0, 0.0)


def lerp(a, b, t):
    return a + (b - a) * t


def putar_sumbu(v, sumbu, sudut):
    """Rotasi Rodrigues: v diputar `sudut` derajat mengelilingi `sumbu` (unit)."""
    k = norm(sumbu)
    c, s = math.cos(rad(sudut)), math.sin(rad(sudut))
    return add(add(mul(v, c), mul(cross(k, v), s)), mul(k, dot(k, v) * (1 - c)))


def arah(fleksi, abduksi, sisi):
    """Arah anggota gerak. fleksi 0 = turun, 90 = depan, 180 = atas; abduksi 0 = turun, 90 = menyamping."""
    ca = math.cos(rad(abduksi))
    return (ca * math.sin(rad(fleksi)), -ca * math.cos(rad(fleksi)), sisi * math.sin(rad(abduksi)))


def arah_atas(sudut):
    """Arah sagital dari vertikal-ATAS, + = condong ke depan."""
    return (math.sin(rad(sudut)), math.cos(rad(sudut)), 0.0)


def ik(akar, target, l1, l2, kutub):
    """IK 2 ruas 3D. `kutub` = arah ke mana sendi tengah (siku/lutut) menonjol."""
    v = sub(target, akar)
    d = max(1e-6, min(math.sqrt(dot(v, v)), l1 + l2 - 1e-6))
    u = norm(v)
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    p = sub(kutub, mul(u, dot(kutub, u)))
    p = norm(p) if dot(p, p) > 1e-9 else norm(cross(u, (0, 0, 1)))
    tengah = add(add(akar, mul(u, a)), mul(p, h))
    ujung = add(tengah, mul(norm(sub(add(akar, mul(u, d)), tengah)), l2))
    return tengah, ujung


# ---------- orientasi global (badan -> dunia), kolom = gambar sumbu badan x,y,z
ORIENTASI = {
    "berdiri": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "telentang": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),  # kepala ke -x, wajah ke atas
    "telungkup": ((0, -1, 0), (1, 0, 0), (0, 0, 1)),  # kepala ke +x, wajah ke bawah
    "miring": ((0, 0, 1), (1, 0, 0), (0, 1, 0)),      # kepala ke +x, sisi "d" di atas, dada ke kamera
}


def terapkan(M, v):
    bx, by, bz = M
    return add(add(mul(bx, v[0]), mul(by, v[1])), mul(bz, v[2]))


def putar_z(v, sudut):
    c, s = math.cos(rad(sudut)), math.sin(rad(sudut))
    return (c * v[0] - s * v[1], s * v[0] + c * v[1], v[2])


NETRAL = dict(
    orient="berdiri", pitch=0.0, spine=[0.0, 0.0, 0.0], leher=0.0, tatap=0.0, perut=1.0,
    paha_d=0.0, abpaha_d=4.0, kering_d=0.0, rotluar_d=0.0, telapak_d=0.0,
    paha_j=0.0, abpaha_j=4.0, kering_j=0.0, rotluar_j=0.0, telapak_j=0.0,
    fl_d=0.0, ab_d=8.0, siku_d=0.0, fl_j=0.0, ab_j=8.0, siku_j=0.0,
    tgt_d=None, tgt_j=None, kutub_d=None, kutub_j=None,
    bawah_d=None, bawah_j=None, geser_x=0.0, geser_y=0.0, lateral=0.0, twist=0.0,
)


def bangun(p):
    """Pose -> titik-titik badan (frame badan) + ruas berlabel."""
    P = {}
    P["pelvis"] = (p["geser_x"], p["geser_y"], 0.0)
    # tulang belakang
    t = P["pelvis"]
    tulang = []
    for s in p["spine"]:
        n = add(t, mul(arah_atas(s), TORSO / 3))
        tulang.append((t, n))
        t = n
    P["leher_bawah"] = t
    arah_leher = arah_atas(p["leher"])
    P["leher_atas"] = add(t, mul(arah_leher, LEHER))
    P["kepala"] = add(t, mul(arah_leher, LEHER + KEPALA_R))
    P["_atas"] = arah_leher
    P["_hadap"] = arah_atas(p["leher"] + 90 - p["tatap"])
    P["dada"] = add(tulang[1][1], mul(arah_atas(p["spine"][2] + 90), 12))
    P["perut"] = add(tulang[0][1], mul(arah_atas(p["spine"][1] + 90), 12))

    # tekuk samping (lateral) & putar (twist) badan atas, berporos di ujung ruas pinggang
    lat, tw = p.get("lateral", 0.0), p.get("twist", 0.0)
    if lat or tw:
        poros = tulang[0][1]
        sumbu_tw = norm(sub(tulang[2][1], poros))

        def rot(v):
            return putar_sumbu(putar_sumbu(v, sumbu_tw, tw), (1, 0, 0), lat)

        tulang = [tulang[0]] + [(add(poros, rot(sub(a, poros))), add(poros, rot(sub(b, poros))))
                                for a, b in tulang[1:]]
        for k in ("leher_bawah", "leher_atas", "kepala", "dada"):
            P[k] = add(poros, rot(sub(P[k], poros)))
        P["_atas"], P["_hadap"] = rot(P["_atas"]), rot(P["_hadap"])
        P["_rot_atas"] = rot

    for s, z in (("d", 1), ("j", -1)):
        hip = add(P["pelvis"], (0, 0, z * PINGGUL_Z))
        dpaha = arah(p[f"paha_{s}"], p[f"abpaha_{s}"], z)
        lutut = add(hip, mul(dpaha, PAHA))
        dker = arah(p[f"kering_{s}"], p[f"abpaha_{s}"], z)
        ankle = add(lutut, mul(dker, KERING))
        if p[f"rotluar_{s}"]:
            sumbu = norm(sub(ankle, hip))
            lutut = add(hip, putar_sumbu(sub(lutut, hip), mul(sumbu, z), p[f"rotluar_{s}"]))
        P[f"pinggul_{s}"], P[f"lutut_{s}"], P[f"kaki_{s}"] = hip, lutut, ankle
        P[f"_kering_{s}"] = norm(sub(ankle, lutut))
        P[f"_samping_{s}"] = (0, 0, z)

        off = (0, -BAHU_TURUN, z * BAHU_Z)
        if "_rot_atas" in P:
            off = P["_rot_atas"](off)
        bahu = add(P["leher_bawah"], off)
        P[f"bahu_{s}"] = bahu
    return P, tulang


def lengan(p, P):
    for s, z in (("d", 1), ("j", -1)):
        bahu = P[f"bahu_{s}"]
        if p[f"tgt_{s}"] is not None:
            nama, off = p[f"tgt_{s}"]
            target = add(P[nama], off)
            kutub = p[f"kutub_{s}"] or (-0.3, -1, z * 0.6)
            siku, tangan = ik(bahu, target, L_ATAS, L_BAWAH, kutub)
        else:
            siku = add(bahu, mul(arah(p[f"fl_{s}"], p[f"ab_{s}"], z), L_ATAS))
            if p[f"bawah_{s}"] is not None:
                fl2, ab2 = p[f"bawah_{s}"]
                d2 = arah(fl2, ab2, z)
            else:
                d2 = arah(p[f"fl_{s}"] + p[f"siku_{s}"], p[f"ab_{s}"], z)
            tangan = add(siku, mul(d2, L_BAWAH))
        P[f"siku_{s}"], P[f"tangan_{s}"] = siku, tangan


def ke_dunia(p, P):
    M = ORIENTASI[p["orient"]]
    W = {}
    for k, v in P.items():
        W[k] = terapkan(M, v)
    return W


def putar_semua(W, sudut, pusat):
    out = {}
    for k, v in W.items():
        if k.startswith("_"):
            out[k] = putar_z(v, sudut)
        else:
            out[k] = add(putar_z(sub(v, pusat), sudut), pusat)
    return out


def telapak(W, p):
    """Telapak dihitung di dunia: tegak lurus kering; bila dekat lantai -> sejajar lantai."""
    for s in "dj":
        ker = W[f"_kering_{s}"]
        # 'depan' relatif kering: putar kering +90 di bidang sagital dunia (sumbu z dunia),
        # pilih yang lebih mendatar bila telapak menapak
        cand = norm((-ker[1], ker[0], 0)) if abs(ker[2]) < 0.9 else norm(cross(ker, (0, 1, 0)))
        cand2 = mul(cand, -1)
        maju = W["_maju"]
        pilih = cand if dot(cand, maju) >= dot(cand2, maju) else cand2
        if p.get("datar", True) and abs(pilih[1]) < 0.6 and p[f"telapak_{s}"] == 0:
            pilih = norm((pilih[0], 0.0, pilih[2])) if abs(pilih[0]) + abs(pilih[2]) > 1e-6 else pilih
        if p[f"telapak_{s}"]:
            sumbu = norm(cross(pilih, ker)) if abs(dot(pilih, ker)) < 0.99 else (0, 0, 1)
            pilih = putar_sumbu(pilih, sumbu, p[f"telapak_{s}"])
        W[f"jari_{s}"] = add(W[f"kaki_{s}"], mul(pilih, TELAPAK))
    return W


JARI_JARI = {"bahu": 15, "kaki": 6, "jari": 6, "lutut": 7.5, "tangan": 6.5, "siku": 6, "pelvis": 19,
             "tl0a": 19, "tl0b": 17.5, "tl1a": 17.5, "tl1b": 15, "tl2a": 15, "tl2b": 15, "leher_bawah": 15,
             "kepala": 18}


def pose_dunia(p, kontak=None, tambat=None):
    """Bangun pose lengkap di dunia. `kontak`: 2 titik yang dipaksa sama tinggi (memutar seluruh badan).
    `tambat`: daftar titik yang dianggap menapak lantai (yang terendah = lantai)."""
    P, tulang = bangun(p)
    lengan(p, P)
    P.pop("_rot_atas", None)
    P["_maju"] = (1, 0, 0)
    P["_z"] = (0, 0, 1)
    for i, (a, b) in enumerate(tulang):
        P[f"tl{i}a"], P[f"tl{i}b"] = a, b
    W = ke_dunia(p, P)

    pitch = p["pitch"]
    if kontak:
        a, b = kontak

        def bawah(X, n):
            # titik kontak = permukaan bawah bagian tubuh, bukan sumbunya
            return X[n][1] - JARI_JARI.get(n.rsplit("_", 1)[0] if n[-2:] in ("_d", "_j") else n, 6)

        def selisih(sudut):
            X = telapak(putar_semua(W, sudut, W["pelvis"]), p)
            ya = sum(bawah(X, n) for n in a) / len(a)
            yb = sum(bawah(X, n) for n in b) / len(b)
            return ya - yb

        lo, hi = -80.0, 80.0
        flo = selisih(lo)
        for _ in range(50):
            mid = (lo + hi) / 2
            fm = selisih(mid)
            if (fm > 0) == (flo > 0):
                lo, flo = mid, fm
            else:
                hi = mid
        pitch += (lo + hi) / 2
    if pitch:
        W = putar_semua(W, pitch, W["pelvis"])
    W = telapak(W, p)
    return W


def ruas(W, p):
    """Daftar ruas berlabel untuk digambar: (a, b, bagian, sisi)."""
    R = []
    for s in "dj":
        hip, lut = W[f"pinggul_{s}"], W[f"lutut_{s}"]
        tengah = add(hip, mul(sub(lut, hip), 0.6))
        R += [(hip, tengah, "celana", s), (tengah, lut, "paha", s),
              (lut, W[f"kaki_{s}"], "kering", s), (W[f"kaki_{s}"], W[f"jari_{s}"], "sepatu", s)]
        bahu, siku = W[f"bahu_{s}"], W[f"siku_{s}"]
        m = add(bahu, mul(sub(siku, bahu), 0.3))
        R += [(bahu, m, "lengan_baju", s), (m, siku, "lengan_atas", s),
              (siku, W[f"tangan_{s}"], "lengan_bawah", s), (W[f"tangan_{s}"], W[f"tangan_{s}"], "tangan", s)]
    R.append((W["pinggul_d"], W["pinggul_j"], "panggul", None))
    for i in range(3):
        R.append((W[f"tl{i}a"], W[f"tl{i}b"], f"torso{i}", None))
    R.append((W["bahu_d"], W["bahu_j"], "bahu", None))
    R.append((W["leher_bawah"], W["leher_atas"], "leher", None))
    return R


# setengah lebar per bagian (untuk penambatan lantai)
SETENGAH = {"celana": 10, "paha": 7.5, "kering": 7, "sepatu": 6, "panggul": 15, "torso0": 19,
            "torso1": 17.5, "torso2": 15, "bahu": 10, "leher": 5, "lengan_baju": 7.5,
            "lengan_atas": 6, "lengan_bawah": 5.5, "tangan": 6.5}


def tambatkan(W, p, tambat=None, x_tetap="pelvis"):
    """Geser supaya titik terendah (di antara bagian `tambat`, default semua) tepat di lantai y=0,
    dan `x_tetap` (nama titik / daftar nama) di x=0."""
    calon = []
    for a, b, bagian, _ in ruas(W, p):
        if tambat is None or bagian in tambat or bagian.rstrip("012") in tambat:
            r = SETENGAH[bagian]
            calon += [a[1] - r, b[1] - r]
    if tambat is None or "kepala" in tambat:
        calon.append(W["kepala"][1] - KEPALA_R)
    miny = min(calon)
    nama = [x_tetap] if isinstance(x_tetap, str) else list(x_tetap)
    gx = -sum(W[n][0] for n in nama) / len(nama)
    geser = (gx, -miny, 0.0)
    return {k: (v if k.startswith("_") else add(v, geser)) for k, v in W.items()}


def tekuk_lutut(p, s):
    """Sudut tekuk lutut (0 = lurus)."""
    return p[f"paha_{s}"] - p[f"kering_{s}"]
