"""Erzeugt die STL-Dateien fuer das SMOARD-Balance-Board (nur Standardbibliothek).

Aufruf:  python erzeuge_stl.py
Alle Masse in mm. z = 0 ist die Holzseite (= Druckbett), z zeigt in die Kuppel.
"""
import math
import struct
from collections import Counter
from pathlib import Path

# ---------------------------------------------------------------- Kuppel
R_BASIS = 85.0          # Radius der Auflage am Holz (Druckbett A1 mini: 180 x 180)
H_RAND = 14.0           # zylindrischer Rand
H_KAPPE = 50.0          # Hoehe der Kugelkappe -> Gesamthoehe 64
SEGMENTE = 240
RINGE = 60

KAMMER_TIEFE = 32.0
KANAL_TIEFE = 9.0       # Kabelkanal nach aussen und Durchgang ESP <-> Akku
RIPPE = 6.0             # halbe Dicke der Mittelrippe
KX, KY = 42.0, 46.0     # Kammern: x = +-KX, |y| = RIPPE..KY
USB_X, USB_Y = -56.0, (17.0, 34.0)      # Nische fuer Winkel-USB-Stecker
KANAL_Y = (20.0, 32.0)
DURCHGANG_X = (20.0, 32.0)

SCHRAUBEN_KREIS = 73.5
SCHRAUBEN_N = 6
SCHRAUBEN_R = 2.0       # Kernloch fuer 5-mm-Holzschrauben
SCHRAUBEN_TIEFE = 18.0

# ---------------------------------------------------------------- Traeger
TRAEGER = (-41.5, 41.5, -19.5, 19.5)
T_DICKE = 3.0
ESP_SOCKEL = (-38.0, 10.0, -9.0, 9.0, 24.0)       # x0 x1 y0 y1 Oberkante
IMU_SOCKEL = (24.0, 38.0, -4.5, 4.5, 17.0)
TUNNEL_Z = (5.0, 8.0)                             # Kabelbinder-Tunnel
TUNNEL_X = ((-33.0, -28.0), (0.0, 5.0), (28.5, 33.5))
T_LOECHER = ((-34.0, -15.5), (-34.0, 15.5), (36.0, -15.5), (36.0, 15.5))
T_LOCH_R = 1.75

# ---------------------------------------------------------------- IMU-Halterung
# Buegel fuer die zweite Kammer; Druck mit geschlossener Seite aufs Bett,
# eingebaut wird sie umgedreht (offene Seite ans Holz).
IMU_L, IMU_B, IMU_H = 51.3, 36.0, 10.0   # DFRobot SEN0386 laut Datenblatt
H_SPIEL_L, H_SPIEL_B = 0.7, 0.6          # Gesamtspiel in Laenge / Breite
H_KLEMM = 0.3                            # Tasche flacher als IMU -> wird geklemmt
H_BODEN = 2.4
H_WAND = 1.2
H_BLOCK = 7.5                            # Schraubbloecke an den Enden
H_FENSTER = 20.0                         # Kabeloeffnung an einem Ende
H_SICHT = (24.0, 16.0)                   # Fenster im Boden


# ================================================================ Geometrie
def kreis(cx, cy, r, n=32):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def kreuz(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def flaeche(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def im_dreieck(p, a, b, c):
    return kreuz(a, b, p) >= -1e-9 and kreuz(b, c, p) >= -1e-9 and kreuz(c, a, p) >= -1e-9


def schneidet(a, b, c, d):
    if a in (c, d) or b in (c, d):
        return False
    return kreuz(a, b, c) * kreuz(a, b, d) <= 0 and kreuz(c, d, a) * kreuz(c, d, b) <= 0


def trianguliere(aussen, loecher=()):
    """Ear-Clipping; aussen und loecher gegen den Uhrzeigersinn."""
    poly = list(aussen)
    offen = [list(reversed(l)) for l in loecher]
    while offen:
        kanten = [(q[i - 1], q[i]) for q in [poly] + offen for i in range(len(q))]
        paare = sorted((math.dist(p, h), i, k, j)
                       for i, p in enumerate(poly)
                       for k, l in enumerate(offen) for j, h in enumerate(l))
        for _, i, k, j in paare:
            p, h = poly[i], offen[k][j]
            if not any(schneidet(p, h, a, b) for a, b in kanten):
                l = offen.pop(k)
                poly = poly[:i + 1] + l[j:] + l[:j + 1] + poly[i:]
                break
        else:
            raise RuntimeError("keine Bruecke gefunden")
    dreiecke = []
    while len(poly) > 3:
        n, bestes = len(poly), None
        for i in range(n):
            a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
            f = kreuz(a, b, c)
            if f <= 1e-9:
                continue
            if any(p not in (a, b, c) and im_dreieck(p, a, b, c) for p in poly):
                continue
            umfang = math.dist(a, b) + math.dist(b, c) + math.dist(c, a)
            guete = f / umfang ** 2
            if bestes is None or guete > bestes[0]:
                bestes = (guete, i)
        if bestes is None:
            raise RuntimeError("Triangulierung fehlgeschlagen")
        i = bestes[1]
        dreiecke.append((poly[i - 1], poly[i], poly[(i + 1) % n]))
        poly.pop(i)
    dreiecke.append(tuple(poly))
    return dreiecke


class Netz:
    def __init__(self):
        self.t = []

    def ebene(self, aussen, z, oben, loecher=()):
        for a, b, c in trianguliere(aussen, loecher):
            d = [(*a, z), (*b, z), (*c, z)]
            self.t.append(tuple(d if oben else d[::-1]))

    def wand(self, ring, z0, z1, hohlraum=False):
        """ring gegen den Uhrzeigersinn; hohlraum=True -> Normale nach innen."""
        r = ring[::-1] if hohlraum else ring
        for i in range(len(r)):
            a, b = r[i - 1], r[i]
            self.viereck((*a, z0), (*b, z0), (*b, z1), (*a, z1))

    def viereck(self, a, b, c, d):
        self.t += [(a, b, c), (a, c, d)]

    def pruefe(self, name):
        rund = lambda p: tuple(round(x, 5) for x in p)
        kanten = Counter()
        for d in self.t:
            d = [rund(p) for p in d]
            assert len(set(d)) == 3, "entartetes Dreieck"
            for i in range(3):
                kanten[d[i - 1], d[i]] += 1
        fehler = sum(1 for (a, b), n in kanten.items() if n != 1 or kanten.get((b, a), 0) != 1)
        vol = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in self.t) / 6
        m = [[f(p[i] for d in self.t for p in d) for i in range(3)] for f in (min, max)]
        print(f"{name}: {len(self.t)} Dreiecke, offene/fehlerhafte Kanten: {fehler}, "
              f"Volumen {vol / 1000:.1f} cm3, Groesse "
              + " x ".join(f"{b - a:.1f}" for a, b in zip(*m)) + " mm")
        if fehler or vol <= 0:
            raise RuntimeError(f"{name} ist nicht wasserdicht")
        return vol

    def speichere(self, pfad):
        with open(pfad, "wb") as f:
            f.write(b"SMOARD".ljust(80, b"\0") + struct.pack("<I", len(self.t)))
            for a, b, c in self.t:
                u = [b[i] - a[i] for i in range(3)]
                v = [c[i] - a[i] for i in range(3)]
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                l = math.hypot(*n) or 1
                f.write(struct.pack("<12fH", *(x / l for x in n), *a, *b, *c, 0))


# ================================================================ Kuppel
def kugelradius():
    return (R_BASIS ** 2 + H_KAPPE ** 2) / (2 * H_KAPPE)


def kuppel():
    n = Netz()
    kugel = kugelradius()
    mitte_z = H_RAND + H_KAPPE - kugel
    (kl, kh), (dl, dh), (ul, uh) = KANAL_Y, DURCHGANG_X, USB_Y

    # Randkreis: enthaelt die beiden Kanalecken exakt
    c_hoch = (-math.sqrt(R_BASIS ** 2 - kh ** 2), kh)
    c_tief = (-math.sqrt(R_BASIS ** 2 - kl ** 2), kl)
    w_hoch, w_tief = (math.atan2(p[1], p[0]) for p in (c_hoch, c_tief))
    schritt = 2 * math.pi / SEGMENTE
    winkel = [i * schritt for i in range(SEGMENTE)
              if min(abs(i * schritt - w_hoch), abs(i * schritt - w_tief)) > schritt * 0.4]
    winkel = sorted(winkel + [w_hoch, w_tief])
    rand = [c_hoch if w == w_hoch else c_tief if w == w_tief
            else (R_BASIS * math.cos(w), R_BASIS * math.sin(w)) for w in winkel]
    i_h, i_t = rand.index(c_hoch), rand.index(c_tief)

    # Kammern gegen den Uhrzeigersinn, inkl. der Ecken von Kanal/Durchgang
    f = 0.8  # Eckfase; klein, damit der Traeger mit 0,5 mm Luft hineinpasst
    a = [(-KX + f, RIPPE), (dl, RIPPE), (dh, RIPPE), (KX - f, RIPPE), (KX, RIPPE + f),
         (KX, KY - f), (KX - f, KY), (-KX + f, KY), (-KX, KY - f), (-KX, uh),
         (USB_X, uh), (USB_X, kh), (USB_X, kl), (USB_X, ul), (-KX, ul), (-KX, RIPPE + f)]
    b = [(-KX + f, -KY), (KX - f, -KY), (KX, -KY + f), (KX, -RIPPE - f), (KX - f, -RIPPE),
         (dh, -RIPPE), (dl, -RIPPE), (-KX + f, -RIPPE), (-KX, -RIPPE - f), (-KX, -KY + f)]
    loch = [kreis(SCHRAUBEN_KREIS * math.cos(2 * math.pi * i / SCHRAUBEN_N),
                  SCHRAUBEN_KREIS * math.sin(2 * math.pi * i / SCHRAUBEN_N), SCHRAUBEN_R)
            for i in range(SCHRAUBEN_N)]

    # Querschnitt an der Holzseite: Rand -> Kanal -> Kammer A -> Durchgang -> Kammer B -> zurueck
    def rueck(r, von, bis):            # im Uhrzeigersinn von ... bis
        r = r[::-1]
        i = r.index(von)
        r = r[i:] + r[:i]
        return r[:r.index(bis) + 1]
    unten = (rand[i_t:] + rand[:i_h + 1]
             + rueck(a, (USB_X, kh), (dh, RIPPE))
             + rueck(b, (dh, -RIPPE), (dl, -RIPPE))
             + rueck(a, (dl, RIPPE), (USB_X, kl)))
    n.ebene(unten, 0, False, loch)
    n.wand(unten, 0, KANAL_TIEFE)
    n.ebene([(USB_X, kh)] + rand[i_h:i_t + 1] + [(USB_X, kl)], KANAL_TIEFE, False)
    n.ebene([(dl, -RIPPE), (dh, -RIPPE), (dh, RIPPE), (dl, RIPPE)], KANAL_TIEFE, False)

    n.wand(rand, KANAL_TIEFE, H_RAND)
    for k in (a, b):
        n.wand(k, KANAL_TIEFE, KAMMER_TIEFE, True)
        n.ebene(k, KAMMER_TIEFE, False)
    for l in loch:
        n.wand(l, 0, SCHRAUBEN_TIEFE, True)
        n.ebene(l, SCHRAUBEN_TIEFE, False)

    # Kugelflaeche
    phi0 = math.asin(R_BASIS / kugel)
    vorher = [(*p, H_RAND) for p in rand]
    for j in range(1, RINGE):
        phi = phi0 * (1 - j / RINGE)
        r, z = kugel * math.sin(phi), mitte_z + kugel * math.cos(phi)
        ring = [(r * math.cos(w), r * math.sin(w), z) for w in winkel]
        for i in range(len(ring)):
            n.viereck(vorher[i - 1], vorher[i], ring[i], ring[i - 1])
        vorher = ring
    pol = (0.0, 0.0, H_RAND + H_KAPPE)
    for i in range(len(vorher)):
        n.t.append((vorher[i - 1], vorher[i], pol))

    # kleinste senkrechte Materialdicke ueber Kammern und Schraubloechern
    def rest(p, tiefe):
        return mitte_z + math.sqrt(kugel ** 2 - p[0] ** 2 - p[1] ** 2) - tiefe
    print(f"Kugelradius {kugel:.2f}, Restdicke ueber Kammern min. "
          f"{min(rest(p, KAMMER_TIEFE) for p in a + b):.1f}, ueber Schrauben min. "
          f"{min(rest(p, SCHRAUBEN_TIEFE) for l in loch for p in l):.1f}, "
          f"am Pol {H_RAND + H_KAPPE - KAMMER_TIEFE:.1f} mm")
    return n


def kippwinkel(platten_radius):
    """Neigung, bei der die Unterkante der Platte den Boden beruehrt."""
    kugel = kugelradius()
    d = kugel - H_RAND - H_KAPPE
    lo, hi = 0.0, math.pi / 2
    for _ in range(60):
        m = (lo + hi) / 2
        if kugel - d * math.cos(m) - platten_radius * math.sin(m) > 0:
            lo = m
        else:
            hi = m
    return math.degrees(lo)


# ================================================================ Traeger
def quadernetz(quader, leer, loecher, loch_r, dicke):
    """Quader minus leer auf ungleichmaessigem Raster; runde Loecher von z = 0 bis dicke."""
    n = Netz()
    q = 2.6   # halbe Kantenlaenge des Feldes um ein Schraubloch
    felder = [(x - q, x + q, y - q, y + q) for x, y in loecher]
    alle = quader + leer
    xs = sorted({v for k in alle for v in k[:2]}
                | {v for f in felder for v in f[:2]})
    ys = sorted({v for k in alle for v in k[2:4] if abs(v) < 99} | {v for f in felder for v in f[2:]})
    zs = sorted({v for k in alle for v in k[4:]})

    def drin(k, p):
        return all(k[2 * i] < p[i] < k[2 * i + 1] for i in range(3))

    def voll(i, j, k):
        if not (0 <= i < len(xs) - 1 and 0 <= j < len(ys) - 1 and 0 <= k < len(zs) - 1):
            return False
        p = [(s[m] + s[m + 1]) / 2 for s, m in ((xs, i), (ys, j), (zs, k))]
        return any(drin(w, p) for w in quader) and not any(drin(t, p) for t in leer)

    def im_feld(x, y):
        return any(f[0] < x < f[1] and f[2] < y < f[3] for f in felder)

    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            for k in range(len(zs) - 1):
                if not voll(i, j, k):
                    continue
                x0, x1, y0, y1, z0, z1 = xs[i], xs[i + 1], ys[j], ys[j + 1], zs[k], zs[k + 1]
                ecke = lambda s: [((x0, x1)[s >> 2 & 1], (y0, y1)[s >> 1 & 1], (z0, z1)[s & 1])]
                e = {s: ecke(s)[0] for s in range(8)}
                feld = im_feld((x0 + x1) / 2, (y0 + y1) / 2)
                for (di, dj, dk), v in {(1, 0, 0): (4, 6, 7, 5), (-1, 0, 0): (0, 1, 3, 2),
                                        (0, 1, 0): (2, 3, 7, 6), (0, -1, 0): (0, 4, 5, 1),
                                        (0, 0, 1): (1, 5, 7, 3), (0, 0, -1): (0, 2, 6, 4)}.items():
                    if not voll(i + di, j + dj, k + dk) and not (feld and dk):
                        n.viereck(*(e[s] for s in v))
    for (cx, cy), (x0, x1, y0, y1) in zip(loecher, felder):
        gx = [x for x in xs if x0 <= x <= x1]
        gy = [y for y in ys if y0 <= y <= y1]
        umriss = ([(x, y0) for x in gx[:-1]] + [(x1, y) for y in gy[:-1]]
                  + [(x, y1) for x in gx[:0:-1]] + [(x0, y) for y in gy[:0:-1]])
        l = kreis(cx, cy, loch_r, 24)
        n.ebene(umriss, 0, False, [l])
        n.ebene(umriss, dicke, True, [l])
        n.wand(l, 0, dicke, True)
    return n


def traeger():
    quader = [(*TRAEGER, 0, T_DICKE)] + [(*s[:4], T_DICKE, s[4]) for s in (ESP_SOCKEL, IMU_SOCKEL)]
    tunnel = [(x0, x1, -99, 99, *TUNNEL_Z) for x0, x1 in TUNNEL_X]
    return quadernetz(quader, tunnel, T_LOECHER, T_LOCH_R, T_DICKE)


def imu_halter():
    lx, ly = (IMU_L + H_SPIEL_L) / 2, (IMU_B + H_SPIEL_B) / 2
    ax, ay = lx + H_BLOCK, ly + H_WAND
    h = H_BODEN + IMU_H - H_KLEMM
    fx, fy = H_SICHT[0] / 2, H_SICHT[1] / 2
    leer = [(-lx, lx, -ly, ly, H_BODEN, h),
            (lx, ax, -H_FENSTER / 2, H_FENSTER / 2, 0, h),
            (-fx, fx, -fy, fy, 0, H_BODEN)]
    sx, sy = lx + H_BLOCK / 2, (ay + H_FENSTER / 2) / 2
    return quadernetz([(-ax, ax, -ay, ay, 0, h)], leer,
                      [(x, y) for x in (-sx, sx) for y in (-sy, sy)], T_LOCH_R, h)


if __name__ == "__main__":
    ziel = Path(__file__).resolve().parent
    for name, netz in (("smoard_halbkugel", kuppel()), ("smoard_elektronik_traeger", traeger()),
                       ("smoard_imu_halter", imu_halter())):
        netz.pruefe(name)
        netz.speichere(ziel / f"{name}.stl")
    for d in (350, 400, 450):
        print(f"Platte {d} mm rund: Kante beruehrt den Boden bei {kippwinkel(d / 2):.1f} Grad")
