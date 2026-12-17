"""Definisi 49 gerakan peraga. Tiap gerakan = fungsi pose(t) untuk t di [0, 1) + konfigurasi klip.

Konvensi sudut (frame badan, derajat) — lihat rig.py:
  paha     fleksi paha dari vertikal-bawah (+ ke depan, - ke belakang)
  kering   sudut mutlak tulang kering di bidang tungkai; tekuk lutut = paha - kering
  fl/ab    lengan atas: fleksi (0 turun, 90 depan, 180 atas) & abduksi (90 = menyamping)
  bawah    (fl, ab) arah lengan bawah bila tak sama dengan lengan atas
  tgt      (titik, offset) target tangan lewat IK; kutub = arah siku menonjol
  spine    3 sudut ruas tulang belakang dari vertikal-atas (+ condong ke depan)
"""
import math

from rig import NETRAL

TAU = 2 * math.pi


# ---------- alat bantu waktu & campur ----------
def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def _nilai(a, b, t):
    if isinstance(a, bool) or isinstance(b, bool):
        return b if t >= 0.5 else a
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    if isinstance(a, list) and isinstance(b, list):
        return [x + (y - x) * t for x, y in zip(a, b)]
    if isinstance(a, tuple) and isinstance(b, tuple):
        if len(a) == 2 and isinstance(a[0], str) and a[0] == b[0]:
            return (a[0], tuple(x + (y - x) * t for x, y in zip(a[1], b[1])))
        if all(isinstance(x, (int, float)) for x in a + b) and len(a) == len(b):
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return b if t >= 0.5 else a


def campur(a, b, t):
    out = {}
    for k in set(a) | set(b):
        out[k] = _nilai(a.get(k, NETRAL.get(k)), b.get(k, NETRAL.get(k)), t)
    return out


def kf(t, daftar):
    """daftar = [(waktu, pose), ...], waktu 0..1 naik. Antar-titik dihaluskan (ease)."""
    for (t0, a), (t1, b) in zip(daftar, daftar[1:]):
        if t0 <= t < t1:
            return campur(a, b, ease((t - t0) / (t1 - t0)))
    return dict(daftar[-1][1])


def ulang(*pose, tahan=0.15):
    """A -> B -> A dengan jeda di B dan di A. Pose = (A, B)."""
    a, b = pose
    naik = (1 - 2 * tahan) / 2
    return [(0, a), (naik, b), (naik + tahan, b), (2 * naik + tahan, a), (1, a)]


def gabung(*p):
    out = {}
    for x in p:
        out.update(x)
    return out


def sisi(pose_d, nama_sisi):
    """Cerminkan pose: kunci *_d <-> *_j (offset z ikut dibalik)."""
    if nama_sisi == "d":
        return dict(pose_d)
    out = {}
    for k, v in pose_d.items():
        if k.endswith("_d"):
            k2 = k[:-2] + "_j"
        elif k.endswith("_j"):
            k2 = k[:-2] + "_d"
        else:
            k2 = k
        out[k2] = _cermin(v)
    if "kontak" in out:
        out["kontak"] = tuple(tuple(_tukar(n) for n in grup) for grup in out["kontak"])
    if "twist" in out:
        out["twist"] = -out["twist"]
    if "lateral" in out:
        out["lateral"] = -out["lateral"]
    return out


def _tukar(n):
    return n[:-2] + "_j" if n.endswith("_d") else (n[:-2] + "_d" if n.endswith("_j") else n)


def _cermin(v):
    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], str):
        x, y, z = v[1]
        return (_tukar(v[0]), (x, y, -z))
    if isinstance(v, tuple) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v):
        return (v[0], v[1], -v[2])
    return v


# ---------- pose dasar ----------
BERDIRI = {}
HINGE = dict(spine=[72, 72, 72], leher=66, paha_d=22, kering_d=-4, paha_j=22, kering_j=-4,
             fl_d=0, ab_d=4, fl_j=0, ab_j=4)
SQUAT_KURSI = dict(paha_d=80, kering_d=-10, paha_j=80, kering_j=-10, spine=[36, 36, 36], leher=28,
                   fl_d=90, ab_d=6, fl_j=90, ab_j=6)

KONTAK_MERANGKAK = (("lutut_d", "lutut_j"), ("tangan_d", "tangan_j"))
MERANGKAK = dict(paha_d=0, kering_d=-90, paha_j=0, kering_j=-90, abpaha_d=3, abpaha_j=3,
                 spine=[68, 68, 68], leher=80, fl_d=0, ab_d=3, fl_j=0, ab_j=3, kontak=KONTAK_MERANGKAK)

TELENTANG = dict(orient="telentang", leher=4, fl_d=-8, ab_d=14, fl_j=-8, ab_j=14)
LUTUT_TEKUK = dict(paha_d=50, kering_d=-50, paha_j=50, kering_j=-50)  # telapak menapak, tinggi = panggul
KONTAK_JEMBATAN = (("bahu_d", "bahu_j"), ("kaki_d", "kaki_j"))
JEMBATAN_BAWAH = gabung(TELENTANG, dict(paha_d=35, kering_d=-60, paha_j=35, kering_j=-60, leher=6))
JEMBATAN_ATAS = gabung(TELENTANG, dict(paha_d=4, kering_d=-92, paha_j=4, kering_j=-92, leher=26,
                                       fl_d=-24, fl_j=-24))
PUNGGUNG_DATAR = (("pelvis",), ("tl0b",))
CRUNCH = dict(spine=[0, 14, 28], leher=40)

MIRING = dict(orient="miring", fl_j=172, ab_j=0, siku_j=0, fl_d=70, ab_d=0, siku_d=0, leher=0)


def tangan_pinggang(s, z):
    return {f"tgt_{s}": ("pinggul_" + s, (2, 7, z * 7)), f"kutub_{s}": (-0.4, 0.1, z * 1.0)}


TANGAN_PINGGANG = gabung(tangan_pinggang("d", 1), tangan_pinggang("j", -1))
KB_DADA = {"tgt_d": ("dada", (9, -6, 5)), "tgt_j": ("dada", (9, -6, -5)),
           "kutub_d": (0.1, -1, 0.5), "kutub_j": (0.1, -1, -0.5)}


# ---------- siklus jalan ----------
def langkah(phi, amp=22, lengan=20, tekuk=40):
    p = {}
    for s, off, z in (("d", 0.0, 1), ("j", math.pi, -1)):
        f = phi + off
        hip = amp * math.sin(f)
        bend = 6 + tekuk * max(0.0, math.cos(f)) ** 2
        p[f"paha_{s}"] = hip
        p[f"kering_{s}"] = hip - bend
        p[f"fl_{s}"] = -lengan * math.sin(f)
        p[f"siku_{s}"] = 22
        p[f"ab_{s}"] = 7
    p["spine"] = [4, 4, 4]
    p["leher"] = 4
    return p


# ---------- definisi pose per gerakan ----------
def march(t):
    s = math.sin(TAU * t)
    ud, uj = ease(max(0, s) * 1.0), ease(max(0, -s))
    return dict(paha_d=80 * ud, kering_d=0, paha_j=80 * uj, kering_j=0,
                fl_d=-30 * s, fl_j=30 * s, siku_d=35, siku_j=35)


def arm_circle(t):
    th = 3 * TAU * (1 - abs(1 - 2 * t))
    p = {}
    for s in "dj":
        p[f"ab_{s}"] = 86 + 16 * math.sin(th)
        p[f"fl_{s}"] = 16 * math.cos(th)
    return p


def hip_circle(t):
    th = 2 * TAU * (1 - abs(1 - 2 * t))
    dx, dz = 11 * math.cos(th), 11 * math.sin(th)
    a = -math.degrees(math.asin(dx / 66))
    b = math.degrees(math.asin(dz / 66))
    return gabung(TANGAN_PINGGANG, dict(geser_x=dx, paha_d=a, kering_d=a, paha_j=a, kering_j=a,
                                        abpaha_d=6 - b, abpaha_j=6 + b, spine=[-dx * 0.6] * 3))


def hip_hinge(t):
    return kf(t, ulang(BERDIRI, HINGE))


def cat_cow(t):
    kucing = gabung(MERANGKAK, dict(spine=[42, 68, 98], leher=150))
    sapi = gabung(MERANGKAK, dict(spine=[90, 68, 48], leher=40, tatap=60))
    return kf(t, ulang(sapi, kucing, tahan=0.18))


def band_pull_apart(t):
    a = dict(fl_d=88, ab_d=6, fl_j=88, ab_j=6)
    b = dict(fl_d=88, ab_d=82, fl_j=88, ab_j=82)
    return kf(t, ulang(a, b))


def squat_kursi(t):
    return kf(t, ulang(BERDIRI, SQUAT_KURSI, tahan=0.12))


def pushup(t):
    def pose(jarak):
        return dict(orient="telungkup", paha_d=0, kering_d=-90, paha_j=0, kering_j=-90, leher=10,
                    tatap=10, tgt_d=("bahu_d", (jarak, -6, 7)), tgt_j=("bahu_j", (jarak, -6, -7)),
                    kutub_d=(0, -1, 0.9), kutub_j=(0, -1, -0.9),
                    kontak=(("lutut_d", "lutut_j"), ("tangan_d", "tangan_j")))
    return kf(t, ulang(pose(45), pose(17), tahan=0.12))


def glute_bridge(t):
    return kf(t, ulang(JEMBATAN_BAWAH, JEMBATAN_ATAS))


def backpack_row(t):
    a = gabung(HINGE, dict(spine=[62, 62, 62], leher=58, fl_d=0, fl_j=0, bawah_d=(0, 6), bawah_j=(0, 6)))
    b = gabung(a, dict(fl_d=-58, fl_j=-58, ab_d=12, ab_j=12, bawah_d=(-4, 6), bawah_j=(-4, 6)))
    return kf(t, ulang(a, b))


DB_NETRAL = gabung(TELENTANG, dict(fl_d=90, ab_d=6, fl_j=90, ab_j=6, paha_d=90, kering_d=0,
                                   paha_j=90, kering_j=0, leher=8))
DB_D = gabung(DB_NETRAL, dict(fl_d=168, paha_j=18, kering_j=16))  # lengan kanan & kaki kiri turun
DB_J = gabung(DB_NETRAL, dict(fl_j=168, paha_d=18, kering_d=16))


def dead_bug(t):
    return kf(t, [(0, DB_NETRAL), (0.2, DB_D), (0.3, DB_D), (0.5, DB_NETRAL),
                  (0.7, DB_J), (0.8, DB_J), (1, DB_NETRAL)])


def dead_bug_pause(t):
    return kf(t, [(0, DB_NETRAL), (0.15, DB_D), (0.35, DB_D), (0.5, DB_NETRAL),
                  (0.65, DB_J), (0.85, DB_J), (1, DB_NETRAL)])


def side_leg_raise(t):
    a = gabung(MIRING, dict(abpaha_d=2, abpaha_j=2))
    b = gabung(a, dict(abpaha_d=42))
    return kf(t, ulang(a, b))


def calf_raise(t):
    a = gabung(TANGAN_PINGGANG)
    b = gabung(a, dict(telapak_d=46, telapak_j=46))
    return kf(t, ulang(a, b))


def bridge_march(t):
    up_d = gabung(JEMBATAN_ATAS, dict(paha_d=92, kering_d=6, kontak=(("bahu_d", "bahu_j"), ("kaki_j",))))
    up_j = gabung(JEMBATAN_ATAS, dict(paha_j=92, kering_j=6, kontak=(("bahu_d", "bahu_j"), ("kaki_d",))))
    dasar_d = gabung(JEMBATAN_ATAS, dict(kontak=(("bahu_d", "bahu_j"), ("kaki_j",))))
    dasar_j = gabung(JEMBATAN_ATAS, dict(kontak=(("bahu_d", "bahu_j"), ("kaki_d",))))
    return kf(t, [(0, dasar_d), (0.18, up_d), (0.32, up_d), (0.5, dasar_d),
                  (0.5001, dasar_j), (0.68, up_j), (0.82, up_j), (0.9999, dasar_j), (1, dasar_d)])


PLANK = dict(orient="telungkup", leher=8, tatap=8, fl_d=90, ab_d=10, fl_j=90, ab_j=10,
             bawah_d=(178, 4), bawah_j=(178, 4), telapak_d=0, telapak_j=0,
             kontak=(("siku_d", "siku_j"), ("jari_d", "jari_j")))


def plank(t):
    napas = 0.5 - 0.5 * math.cos(TAU * t)
    return gabung(PLANK, dict(perut=1 - 0.04 * napas))


def bird_dog(t):
    netral_d = gabung(MERANGKAK, dict(kontak=(("lutut_d",), ("tangan_j",))))
    raih_d = gabung(netral_d, dict(fl_d=88, ab_d=2, paha_j=-84, kering_j=-88, leher=76))
    netral_j = gabung(MERANGKAK, dict(kontak=(("lutut_j",), ("tangan_d",))))
    raih_j = gabung(netral_j, dict(fl_j=88, ab_j=2, paha_d=-84, kering_d=-88, leher=76))
    return kf(t, [(0, netral_d), (0.18, raih_d), (0.32, raih_d), (0.5, netral_d),
                  (0.5001, netral_j), (0.68, raih_j), (0.82, raih_j), (0.9999, netral_j), (1, netral_d)])


def standing_knee_lift(t):
    a = dict(fl_d=0, fl_j=0)
    kd = dict(paha_d=100, kering_d=12, spine=[4, 4, 4])
    kj = dict(paha_j=100, kering_j=12, spine=[4, 4, 4])
    return kf(t, [(0, a), (0.18, kd), (0.3, kd), (0.5, a), (0.68, kj), (0.8, kj), (1, a)])


SIDE_PLANK = dict(orient="miring", paha_d=0, kering_d=-88, paha_j=0, kering_j=-88, abpaha_d=2, abpaha_j=2,
                  fl_j=0, ab_j=88, bawah_j=(90, 0), fl_d=0, ab_d=160, siku_d=0, leher=0,
                  kontak=(("siku_j",), ("lutut_j",)))


def side_plank(t):
    napas = 0.5 - 0.5 * math.cos(TAU * t)
    return gabung(SIDE_PLANK, dict(pitch=-2 * napas))


def reverse_crunch(t):
    a = gabung(TELENTANG, dict(paha_d=90, kering_d=10, paha_j=90, kering_j=10, kontak=(("tl2a",), ("tl2b",))))
    b = gabung(a, dict(paha_d=128, kering_d=44, paha_j=128, kering_j=44, spine=[44, 16, 0]))
    return kf(t, ulang(a, b))


HEEL = gabung(TELENTANG, LUTUT_TEKUK, CRUNCH, dict(fl_d=-6, fl_j=-6, ab_d=10, ab_j=10, kontak=PUNGGUNG_DATAR))


def heel_tap(t):
    kd = gabung(HEEL, dict(lateral=-26, fl_d=-2, ab_d=2))
    kj = gabung(HEEL, dict(lateral=26, fl_j=-2, ab_j=2))
    return kf(t, [(0, HEEL), (0.2, kd), (0.3, kd), (0.5, HEEL), (0.7, kj), (0.8, kj), (1, HEEL)])


def hollow_hold(t):
    napas = 0.5 - 0.5 * math.cos(TAU * t)
    base = gabung(TELENTANG, dict(paha_d=70, kering_d=24, paha_j=70, kering_j=24, spine=[0, 14, 26], leher=36,
                                  fl_d=24, fl_j=24, ab_d=8, ab_j=8, kontak=PUNGGUNG_DATAR))
    return gabung(base, dict(perut=1 - 0.04 * napas))


TINGGI = dict(orient="telungkup", leher=8, tatap=8, fl_d=90, ab_d=8, fl_j=90, ab_j=8,
              abpaha_d=8, abpaha_j=8)


def plank_shoulder_tap(t):
    netral = gabung(TINGGI, dict(kontak=(("tangan_d", "tangan_j"), ("jari_d", "jari_j"))))
    tap_d = gabung(TINGGI, dict(tgt_d=("bahu_j", (4, 2, 4)), kutub_d=(0.3, -1, 0.6),
                                kontak=(("tangan_j",), ("kaki_d", "kaki_j"))))
    tap_j = gabung(TINGGI, dict(tgt_j=("bahu_d", (4, 2, -4)), kutub_j=(0.3, -1, -0.6),
                                kontak=(("tangan_d",), ("kaki_d", "kaki_j"))))
    lurus_d = gabung(netral, dict(tgt_d=("bahu_d", (47, 0, 0)), kutub_d=(0, -1, 0.3)))
    lurus_j = gabung(netral, dict(tgt_j=("bahu_j", (47, 0, 0)), kutub_j=(0, -1, -0.3)))
    a_d = gabung(lurus_d, dict(kontak=(("tangan_j",), ("kaki_d", "kaki_j"))))
    a_j = gabung(lurus_j, dict(kontak=(("tangan_d",), ("kaki_d", "kaki_j"))))
    return kf(t, [(0, a_d), (0.2, tap_d), (0.3, tap_d), (0.5, a_d), (0.5001, a_j),
                  (0.7, tap_j), (0.8, tap_j), (0.9999, a_j), (1, a_d)])


SEPEDA = gabung(TELENTANG, CRUNCH, dict(
    tgt_d=("kepala", (2, 2, 17)), tgt_j=("kepala", (2, 2, -17)), kutub_d=(0.3, 0, 1), kutub_j=(0.3, 0, -1),
    kontak=PUNGGUNG_DATAR))


def bicycle_lambat(t):
    kd = gabung(SEPEDA, dict(twist=-26, paha_d=30, kering_d=30, paha_j=105, kering_j=20))
    kj = gabung(SEPEDA, dict(twist=26, paha_j=30, kering_j=30, paha_d=105, kering_d=20))
    return kf(t, [(0, kd), (0.15, kd), (0.5, kj), (0.65, kj), (1, kd)])


def bridge_abduction(t):
    a = gabung(JEMBATAN_ATAS, dict(rotluar_d=0, rotluar_j=0))
    b = gabung(JEMBATAN_ATAS, dict(rotluar_d=32, rotluar_j=32))
    return kf(t, ulang(a, b))


def vacuum(t):
    a = dict(perut=1.0, fl_d=-16, fl_j=-16)
    b = dict(perut=0.68, spine=[2, 2, 0], fl_d=-16, fl_j=-16)
    return kf(t, [(0, a), (0.25, b), (0.8, b), (1, a)])


def goblet_squat(t):
    atas = gabung(KB_DADA)
    bawah = gabung(KB_DADA, dict(paha_d=82, kering_d=-8, paha_j=82, kering_j=-8, abpaha_d=10, abpaha_j=10,
                                 spine=[24, 22, 20], leher=14))
    return kf(t, [(0, atas), (0.45, bawah), (0.55, bawah), (0.85, atas), (1, atas)])


def rdl(t):
    a = dict(fl_d=0, fl_j=0, ab_d=2, ab_j=2)
    b = gabung(HINGE, dict(spine=[74, 74, 74], leher=68, paha_d=24, kering_d=-6, paha_j=24, kering_j=-6,
                           ab_d=2, ab_j=2))
    return kf(t, ulang(a, b))


def reverse_lunge(t):
    def lunge(belakang, depan):
        return {f"paha_{belakang}": -6, f"kering_{belakang}": -92, f"telapak_{belakang}": 55,
                f"paha_{depan}": 76, f"kering_{depan}": -14, "fl_d": 0, "fl_j": 0}

    def mundur(belakang, depan):
        return {f"paha_{belakang}": -26, f"kering_{belakang}": -28, f"telapak_{belakang}": 45,
                f"paha_{depan}": 14, f"kering_{depan}": 12}
    return kf(t, [(0, BERDIRI), (0.12, mundur("d", "j")), (0.25, lunge("d", "j")), (0.32, lunge("d", "j")),
                  (0.42, mundur("d", "j")), (0.5, BERDIRI), (0.62, mundur("j", "d")), (0.75, lunge("j", "d")),
                  (0.82, lunge("j", "d")), (0.92, mundur("j", "d")), (1, BERDIRI)])


SETENGAH_SQUAT = dict(paha_d=36, kering_d=-8, paha_j=36, kering_j=-8, spine=[14, 14, 14], leher=10,
                      **{k: v for k, v in TANGAN_PINGGANG.items()})


def monster_walk(t):
    a = gabung(SETENGAH_SQUAT, dict(abpaha_d=6, abpaha_j=6, geser_x=0))
    lebar = gabung(SETENGAH_SQUAT, dict(abpaha_d=28, abpaha_j=6))
    rapat = gabung(SETENGAH_SQUAT, dict(abpaha_d=6, abpaha_j=6))
    return kf(t, [(0, a), (0.35, lebar), (0.5, lebar), (0.85, rapat), (1, rapat)])


CLAM = gabung(MIRING, dict(paha_d=45, kering_d=-45, paha_j=45, kering_j=-45, abpaha_d=2, abpaha_j=2))


def clamshell(t):
    return kf(t, ulang(CLAM, gabung(CLAM, dict(rotluar_d=42))))


def wall_sit(t):
    duduk = dict(paha_d=86, kering_d=-4, paha_j=86, kering_j=-4, spine=[0, 0, 0],
                 tgt_d=("lutut_d", (-8, 9, 0)), tgt_j=("lutut_j", (-8, 9, 0)),
                 kutub_d=(0, -1, 0.5), kutub_j=(0, -1, -0.5))
    berdiri = gabung(duduk, dict(paha_d=0, kering_d=0, paha_j=0, kering_j=0))
    return kf(t, [(0, berdiri), (0.18, duduk), (0.82, duduk), (1, berdiri)])


def floor_press(t):
    base = gabung(TELENTANG, LUTUT_TEKUK, dict(kontak=(("pelvis",), ("leher_bawah",))))
    bawah = gabung(base, dict(tgt_d=("dada", (10, -2, 6)), tgt_j=("dada", (10, -2, -6)),
                              kutub_d=(-1, -0.2, 0.7), kutub_j=(-1, -0.2, -0.7)))
    atas = gabung(base, dict(tgt_d=("dada", (40, 2, 6)), tgt_j=("dada", (40, 2, -6)),
                             kutub_d=(-1, -0.2, 0.7), kutub_j=(-1, -0.2, -0.7)))
    return kf(t, ulang(bawah, atas))


def single_arm_press(t):
    bawah = gabung(tangan_pinggang("j", -1), dict(fl_d=12, ab_d=40, bawah_d=(176, 12)))
    atas = gabung(tangan_pinggang("j", -1), dict(fl_d=172, ab_d=10, bawah_d=(176, 8)))
    return kf(t, ulang(bawah, atas))


def curl(t):
    a = dict(fl_d=4, fl_j=4, siku_d=0, siku_j=0, ab_d=6, ab_j=6)
    b = dict(fl_d=8, fl_j=8, siku_d=132, siku_j=132, ab_d=6, ab_j=6)
    return kf(t, ulang(a, b))


def triceps_kickback(t):
    base = gabung(HINGE, dict(spine=[58, 58, 58], leher=54, paha_d=22, kering_d=-6, paha_j=22, kering_j=-6))
    a = gabung(base, dict(fl_d=-62, fl_j=-62, ab_d=6, ab_j=6, bawah_d=(0, 6), bawah_j=(0, 6)))
    b = gabung(base, dict(fl_d=-66, fl_j=-66, ab_d=6, ab_j=6, bawah_d=(-66, 6), bawah_j=(-66, 6)))
    return kf(t, ulang(a, b))


def lateral_raise(t):
    a = dict(fl_d=8, fl_j=8, ab_d=8, ab_j=8, siku_d=8, siku_j=8)
    b = dict(fl_d=8, fl_j=8, ab_d=86, ab_j=86, siku_d=8, siku_j=8)
    return kf(t, ulang(a, b))


def band_face_pull(t):
    a = dict(tgt_d=("kepala", (42, -4, 8)), tgt_j=("kepala", (42, -4, -8)),
             kutub_d=(0, 0.2, 1), kutub_j=(0, 0.2, -1))
    b = dict(tgt_d=("kepala", (16, 2, 15)), tgt_j=("kepala", (16, 2, -15)),
             kutub_d=(-0.5, 0.1, 1), kutub_j=(-0.5, 0.1, -1))
    return kf(t, ulang(a, b))


def wall_angel(t):
    a = dict(fl_d=0, ab_d=82, bawah_d=(180, 4), fl_j=0, ab_j=82, bawah_j=(180, 4))
    b = dict(fl_d=0, ab_d=150, bawah_d=(180, 22), fl_j=0, ab_j=150, bawah_j=(180, 22))
    return kf(t, ulang(a, b))


def chin_tuck(t):
    a = dict(leher=18, tatap=18)
    b = dict(leher=-6, tatap=-6)
    return kf(t, [(0, a), (0.3, b), (0.65, b), (0.9, a), (1, a)])


def sumo_goblet(t):
    atas = gabung(KB_DADA, dict(abpaha_d=20, abpaha_j=20))
    bawah = gabung(KB_DADA, dict(paha_d=74, kering_d=-12, paha_j=74, kering_j=-12, abpaha_d=30, abpaha_j=30,
                                 spine=[18, 16, 14], leher=10))
    return kf(t, [(0, atas), (0.45, bawah), (0.55, bawah), (0.85, atas), (1, atas)])


def single_leg_bridge(t):
    k = (("bahu_d", "bahu_j"), ("kaki_j",))
    a = gabung(JEMBATAN_BAWAH, dict(paha_d=35, kering_d=35, kontak=k))
    b = gabung(JEMBATAN_ATAS, dict(paha_d=8, kering_d=8, kontak=k))
    return kf(t, ulang(a, b))


def suitcase_carry(t):
    p = langkah(2 * TAU * t, amp=18, lengan=18)
    p.update(fl_d=0, siku_d=0, ab_d=6)
    return p


def jalan(siklus, amp=20):
    return lambda t: langkah(siklus * TAU * t, amp=amp)


def jalan_interval(t):
    if t < 0.4:
        phi, amp = 2 * TAU * (t / 0.4), 26
    else:
        phi, amp = TAU * (2 + 2 * (t - 0.4) / 0.6), 17
    return langkah(phi, amp=amp, lengan=amp)


# ---------- konfigurasi klip ----------
def G(pose, detik, kamera=(30, 12), **kw):
    return dict(pose=pose, detik=detik, kamera=kamera, **kw)


KAKI = ("kaki_d", "kaki_j")
MATRAS = [{"jenis": "matras"}]

GERAKAN = {
    "march": G(march, 2.4, (35, 12)),
    "arm-circle": G(arm_circle, 6.0, (52, 12)),
    "hip-circle": G(hip_circle, 5.0, (40, 32), x_tetap=KAKI),
    "hip-hinge": G(hip_hinge, 4.0, (28, 10), x_tetap=KAKI),
    "cat-cow": G(cat_cow, 5.0, (24, 14), alat=MATRAS),
    "band-pull-apart": G(band_pull_apart, 3.5, (58, 14), alat=[{"jenis": "band", "dari": "tangan_d", "ke": "tangan_j"}]),
    "squat-kursi": G(squat_kursi, 4.0, (32, 10), x_tetap=KAKI, batas_lutut=95, alat=[{"jenis": "kursi"}]),
    "pushup": G(pushup, 3.5, (22, 12), alat=MATRAS),
    "glute-bridge": G(glute_bridge, 4.0, (14, 4), kontak=KONTAK_JEMBATAN, x_tetap=KAKI, alat=MATRAS),
    "backpack-row": G(backpack_row, 3.5, (30, 20), x_tetap=KAKI, alat=[{"jenis": "tas", "tangan": "dua"}]),
    "dead-bug": G(dead_bug, 6.0, (26, 20), alat=MATRAS),
    "dead-bug-pause": G(dead_bug_pause, 8.0, (26, 20), alat=MATRAS),
    "side-leg-raise": G(side_leg_raise, 4.0, (8, 20), alat=MATRAS),
    "calf-raise": G(calf_raise, 3.0, (16, 6), x_tetap=("jari_d", "jari_j")),
    "bridge-march": G(bridge_march, 5.0, (16, 5), x_tetap=KAKI, alat=MATRAS),
    "plank": G(plank, 3.0, (22, 14), alat=MATRAS),
    "bird-dog": G(bird_dog, 6.0, (24, 14), alat=MATRAS),
    "standing-knee-lift": G(standing_knee_lift, 4.0, (34, 10)),
    "side-plank": G(side_plank, 3.0, (8, 16), alat=MATRAS),
    "reverse-crunch": G(reverse_crunch, 3.5, (24, 18), alat=MATRAS),
    "heel-tap": G(heel_tap, 4.0, (30, 34), alat=MATRAS),
    "hollow-hold": G(hollow_hold, 3.0, (24, 16), alat=MATRAS),
    "plank-shoulder-tap": G(plank_shoulder_tap, 4.0, (40, 36), alat=MATRAS),
    "bicycle-lambat": G(bicycle_lambat, 5.0, (30, 30), alat=MATRAS),
    "bridge-abduction": G(bridge_abduction, 3.5, (34, 12), kontak=KONTAK_JEMBATAN, x_tetap=KAKI,
                          alat=MATRAS + [{"jenis": "band", "dari": "lutut_d", "ke": "lutut_j"}]),
    "vacuum": G(vacuum, 5.0, (12, 6)),
    "goblet-squat": G(goblet_squat, 5.0, (34, 10), x_tetap=KAKI, batas_lutut=95,
                      alat=[{"jenis": "kb", "tangan": "dua"}]),
    "rdl": G(rdl, 4.0, (26, 10), x_tetap=KAKI, alat=[{"jenis": "kb", "tangan": "dua"}]),
    "reverse-lunge": G(reverse_lunge, 7.0, (30, 10), x_tetap="pelvis", batas_lutut=95),
    "monster-walk": G(monster_walk, 3.0, (62, 14), alat=[{"jenis": "band", "dari": "lutut_d", "ke": "lutut_j"}]),
    "clamshell": G(clamshell, 3.5, (8, 24), alat=MATRAS + [{"jenis": "band", "dari": "lutut_d", "ke": "lutut_j"}]),
    "wall-sit": G(wall_sit, 6.0, (30, 10), batas_lutut=95, alat=[{"jenis": "dinding", "posisi": "belakang"}]),
    "floor-press": G(floor_press, 3.5, (26, 18), alat=MATRAS + [{"jenis": "kb", "tangan": "dua"}]),
    "bent-over-row": G(backpack_row, 3.5, (30, 20), x_tetap=KAKI, alat=[{"jenis": "kb", "tangan": "dua"}]),
    "single-arm-press": G(single_arm_press, 3.5, (42, 10), alat=[{"jenis": "kb", "tangan": "d"}]),
    "curl": G(curl, 3.0, (34, 10), alat=[{"jenis": "db", "tangan": "d"}, {"jenis": "db", "tangan": "j"}]),
    "triceps-kickback": G(triceps_kickback, 3.0, (18, 14), x_tetap=KAKI,
                          alat=[{"jenis": "db", "tangan": "d"}, {"jenis": "db", "tangan": "j"}]),
    "lateral-raise": G(lateral_raise, 3.0, (64, 10),
                       alat=[{"jenis": "db", "tangan": "d"}, {"jenis": "db", "tangan": "j"}]),
    "band-face-pull": G(band_face_pull, 3.5, (36, 10),
                        alat=[{"jenis": "band", "dari": "tangan_d", "jangkar": (82, 140, 0)},
                              {"jenis": "band", "dari": "tangan_j", "jangkar": (82, 140, 0)}]),
    "wall-angel": G(wall_angel, 4.0, (68, 8), alat=[{"jenis": "dinding", "posisi": "belakang"}]),
    "chin-tuck": G(chin_tuck, 3.5, (14, 6), fokus=["kepala", "leher_atas", "leher_bawah", "bahu_d", "bahu_j",
                                                    "tl1a", "dada"]),
    "sumo-goblet": G(sumo_goblet, 5.0, (52, 10), x_tetap=KAKI, batas_lutut=95,
                     alat=[{"jenis": "kb", "tangan": "dua"}]),
    "single-leg-bridge": G(single_leg_bridge, 4.0, (14, 4), x_tetap=("kaki_j",), alat=MATRAS),
    "suitcase-carry": G(suitcase_carry, 2.4, (34, 10), alat=[{"jenis": "kb", "tangan": "d"}]),
    "jalan-steady": G(jalan(2), 2.3, (30, 10)),
    "jalan-santai": G(jalan(2, amp=15), 3.0, (30, 10)),
    "jalan-interval": G(jalan_interval, 4.2, (30, 10)),
    "jalan-pagi": G(jalan(2), 2.3, (30, 10)),
    "jalan-panjang": G(jalan(2, amp=17), 2.6, (30, 10)),
}
