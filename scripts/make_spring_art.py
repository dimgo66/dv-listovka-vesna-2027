# -*- coding: utf-8 -*-
"""Draw the spring decorations used by the Dolche Vita Spring 2027 site.

Everything here is vector artwork generated locally, so the site has no
external image dependencies and the decoration can be recoloured or resized.
Run from the project root with the bundled Python (only stdlib is required).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "public" / "images"
OUT.mkdir(parents=True, exist_ok=True)


PALETTES = {
    "blush": {
        "outer": "url(#petal-blush)",
        "inner": "url(#petal-blush-light)",
        "edge": "#dc9198",
        "centre": "#c69237",
        "centre_hi": "#f7d88e",
        "dots": "#8d5b3f",
    },
    "ivory": {
        "outer": "url(#petal-ivory)",
        "inner": "url(#petal-ivory-light)",
        "edge": "#d9b8a2",
        "centre": "#c79a40",
        "centre_hi": "#ffe5a0",
        "dots": "#9a6f45",
    },
    "peach": {
        "outer": "url(#petal-peach)",
        "inner": "url(#petal-peach-light)",
        "edge": "#e1a18c",
        "centre": "#bf8732",
        "centre_hi": "#f9d98b",
        "dots": "#8f5a37",
    },
}

LEAVES = {
    "leaf-1": ("url(#leaf-sage)", "#819877"),
    "leaf-2": ("url(#leaf-olive)", "#718968"),
    "leaf-3": ("url(#leaf-mint)", "#93a58a"),
    "leaf-gold": ("url(#leaf-gold)", "#a89e68"),
}


def defs(prefix: str = "") -> str:
    return f"""
<defs>
  <radialGradient id="{prefix}petal-blush" cx="50%" cy="38%" r="72%">
    <stop offset="0" stop-color="#fff1ec"/>
    <stop offset=".48" stop-color="#f7c5c4"/>
    <stop offset="1" stop-color="#e89aa3"/>
  </radialGradient>
  <radialGradient id="{prefix}petal-blush-light" cx="50%" cy="42%" r="70%">
    <stop offset="0" stop-color="#fffaf7"/>
    <stop offset=".62" stop-color="#fbdad7"/>
    <stop offset="1" stop-color="#f0b4b9"/>
  </radialGradient>
  <radialGradient id="{prefix}petal-ivory" cx="50%" cy="38%" r="72%">
    <stop offset="0" stop-color="#ffffff"/>
    <stop offset=".56" stop-color="#fff6e9"/>
    <stop offset="1" stop-color="#efd8c5"/>
  </radialGradient>
  <radialGradient id="{prefix}petal-ivory-light" cx="50%" cy="42%" r="72%">
    <stop offset="0" stop-color="#ffffff"/>
    <stop offset=".7" stop-color="#fffaf2"/>
    <stop offset="1" stop-color="#f7e7d8"/>
  </radialGradient>
  <radialGradient id="{prefix}petal-peach" cx="50%" cy="38%" r="72%">
    <stop offset="0" stop-color="#fff5e8"/>
    <stop offset=".5" stop-color="#f8d1b8"/>
    <stop offset="1" stop-color="#eba98d"/>
  </radialGradient>
  <radialGradient id="{prefix}petal-peach-light" cx="50%" cy="42%" r="70%">
    <stop offset="0" stop-color="#fffdf9"/>
    <stop offset=".66" stop-color="#fde1ce"/>
    <stop offset="1" stop-color="#f5c1a8"/>
  </radialGradient>
  <linearGradient id="{prefix}leaf-sage" x1="0" y1="0" x2="1" y2=".2">
    <stop offset="0" stop-color="#b5c7a6"/>
    <stop offset=".6" stop-color="#8eaa84"/>
    <stop offset="1" stop-color="#6f8d6d"/>
  </linearGradient>
  <linearGradient id="{prefix}leaf-olive" x1="0" y1="0" x2="1" y2=".2">
    <stop offset="0" stop-color="#aebc98"/>
    <stop offset=".62" stop-color="#829b77"/>
    <stop offset="1" stop-color="#667f63"/>
  </linearGradient>
  <linearGradient id="{prefix}leaf-mint" x1="0" y1="0" x2="1" y2=".2">
    <stop offset="0" stop-color="#c3d1b2"/>
    <stop offset=".6" stop-color="#9db190"/>
    <stop offset="1" stop-color="#7e9878"/>
  </linearGradient>
  <linearGradient id="{prefix}leaf-gold" x1="0" y1="0" x2="1" y2=".2">
    <stop offset="0" stop-color="#d5d2a6"/>
    <stop offset=".62" stop-color="#b8b17b"/>
    <stop offset="1" stop-color="#9b9666"/>
  </linearGradient>
  <radialGradient id="{prefix}wing" cx="30%" cy="22%" r="86%">
    <stop offset="0" stop-color="#fff3d2"/>
    <stop offset=".48" stop-color="#f6c6a5"/>
    <stop offset="1" stop-color="#de958b"/>
  </radialGradient>
  <linearGradient id="{prefix}vine" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#98aa8a"/>
    <stop offset=".5" stop-color="#738b6d"/>
    <stop offset="1" stop-color="#8f9d7a"/>
  </linearGradient>
</defs>"""


def blossom(cx: float, cy: float, radius: float, palette: str, rotation: float = 0) -> str:
    p = PALETTES[palette]
    petals = []
    outer_path = "M0,0 C-.62,-.22 -.82,-.84 0,-1.18 C.82,-.84 .62,-.22 0,0 Z"
    inner_path = "M0,0 C-.54,-.20 -.70,-.70 0,-.97 C.70,-.70 .54,-.20 0,0 Z"
    for n in range(5):
        angle = n * 72
        petals.append(
            f'<path d="{outer_path}" transform="rotate({angle}) scale({radius:.2f})" '
            f'fill="{p["outer"]}" stroke="{p["edge"]}" stroke-width="{0.38 / radius * 12:.2f}" '
            f'stroke-opacity=".5"/>'
        )
    for n in range(5):
        angle = n * 72 + 36
        petals.append(
            f'<path d="{inner_path}" transform="rotate({angle}) scale({radius * .86:.2f})" '
            f'fill="{p["inner"]}" opacity=".93"/>'
        )
    center = [
        f'<circle r="{radius * .23:.2f}" fill="{p["centre"]}" opacity=".95"/>',
        f'<circle r="{radius * .16:.2f}" fill="{p["centre_hi"]}" opacity=".95"/>',
    ]
    for n in range(7):
        a = n * 360 / 7 + 10
        rr = radius * (.095 + .012 * (n % 2))
        x, y = math.cos(math.radians(a)) * rr, math.sin(math.radians(a)) * rr
        center.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius * .035:.2f}" fill="{p["dots"]}"/>')
    return (
        f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({rotation:.1f})">'
        + "".join(petals)
        + "".join(center)
        + "</g>"
    )


def leaf(x: float, y: float, angle: float, length: float, width: float, kind: str = "leaf-1") -> str:
    fill, vein = LEAVES[kind]
    l, w = length, width
    path = (
        f"M0,0 C{l * .17:.1f},{-w * .94:.1f} {l * .63:.1f},{-w:.1f} {l:.1f},0 "
        f"C{l * .63:.1f},{w:.1f} {l * .22:.1f},{w * .84:.1f} 0,0 Z"
    )
    vein_path = f"M{l * .08:.1f},0 Q{l * .48:.1f},{-w * .16:.1f} {l * .9:.1f},0"
    vein2 = f"M{l * .28:.1f},0 Q{l * .45:.1f},{-w * .42:.1f} {l * .62:.1f},{-w * .45:.1f}"
    vein3 = f"M{l * .3:.1f},0 Q{l * .46:.1f},{w * .42:.1f} {l * .64:.1f},{w * .44:.1f}"
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
        f'<path d="{path}" fill="{fill}" stroke="#6d8766" stroke-width=".55" stroke-opacity=".38"/>'
        f'<path d="{vein_path}" fill="none" stroke="{vein}" stroke-width=".8" stroke-linecap="round" opacity=".85"/>'
        f'<path d="{vein2}" fill="none" stroke="{vein}" stroke-width=".45" stroke-linecap="round" opacity=".5"/>'
        f'<path d="{vein3}" fill="none" stroke="{vein}" stroke-width=".45" stroke-linecap="round" opacity=".5"/>'
        "</g>"
    )


def bud(x: float, y: float, angle: float, length: float = 18) -> str:
    l = length
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f})">'
        f'<path d="M0,0 C{-l * .28:.1f},{-l * .28:.1f} {l * .55:.1f},{-l * .36:.1f} {l:.1f},0 '
        f'C{l * .55:.1f},{l * .36:.1f} {-l * .28:.1f},{l * .28:.1f} 0,0 Z" '
        f'fill="url(#petal-blush)" stroke="#dc9198" stroke-width=".55"/>'
        f'<path d="M1,0 Q{l * .5:.1f},{-l * .1:.1f} {l * .82:.1f},0" fill="none" stroke="#fff8ef" '
        f'stroke-width="1" opacity=".6"/>'
        f'<path d="M{-l * .12:.1f},{-l * .12:.1f} Q{l * .07:.1f},{-l * .43:.1f} {l * .45:.1f},{-l * .28:.1f}" '
        f'fill="#8ba47c" opacity=".95"/>'
        "</g>"
    )


def butterfly(x: float, y: float, angle: float, scale: float = 1) -> str:
    return f"""
<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f}) scale({scale:.2f})" opacity=".93">
  <path d="M-1,0 C-13,-24 -34,-30 -35,-13 C-36,-1 -22,6 -5,8 C-19,15 -26,26 -15,29 C-5,31 0,16 1,7"
        fill="url(#wing)" stroke="#bd7e72" stroke-width=".75" stroke-linejoin="round"/>
  <path d="M1,0 C13,-24 34,-30 35,-13 C36,-1 22,6 5,8 C19,15 26,26 15,29 C5,31 0,16 -1,7"
        fill="url(#wing)" stroke="#bd7e72" stroke-width=".75" stroke-linejoin="round"/>
  <path d="M0,-1 Q0,11 0,19" stroke="#866247" stroke-width="1.9" stroke-linecap="round" fill="none"/>
  <path d="M-1,-4 Q-5,-12 -10,-13 M1,-4 Q5,-12 10,-13" stroke="#866247" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="-22" cy="-12" r="4.8" fill="#fff0d1" opacity=".78"/>
  <circle cx="22" cy="-12" r="4.8" fill="#fff0d1" opacity=".78"/>
  <circle cx="-21" cy="-12" r="1.7" fill="#b3675a" opacity=".7"/>
  <circle cx="21" cy="-12" r="1.7" fill="#b3675a" opacity=".7"/>
  <circle cx="-15" cy="18" r="2.7" fill="#f4c083" opacity=".72"/>
  <circle cx="15" cy="18" r="2.7" fill="#f4c083" opacity=".72"/>
</g>"""


def mimosa(x: float, y: float, angle: float = 0, scale: float = 1) -> str:
    rng = random.Random(72)
    dots = []
    for i in range(22):
        dx = rng.uniform(-9, 9)
        dy = rng.uniform(-25, 25)
        r = rng.uniform(2.1, 4.1)
        dots.append(
            f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{r:.1f}" fill="url(#mimosa-gold)" '
            f'stroke="#cfaa57" stroke-width=".35" opacity="{rng.uniform(.8, 1):.2f}"/>'
        )
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) rotate({angle:.1f}) scale({scale:.2f})">'
        '<path d="M0,25 Q-7,0 1,-30" fill="none" stroke="#879d7c" stroke-width="1.1" stroke-linecap="round"/>'
        + "".join(dots)
        + "</g>"
    )


def smooth_closed(points: list[tuple[float, float]]) -> str:
    """Cardinal spline through a closed list of points."""
    n = len(points)
    out = [f"M{points[0][0]:.1f},{points[0][1]:.1f}"]
    for i in range(n):
        p0, p1, p2, p3 = points[(i - 1) % n], points[i], points[(i + 1) % n], points[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(
            f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
        )
    out.append("Z")
    return " ".join(out)


def wreath() -> str:
    W, H = 760, 360
    cx, cy, rx, ry = 380, 180, 306, 132
    rng = random.Random(4127)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Весенний венок из цветущих ветвей">',
        "<title>Весенний венок из цветущих ветвей</title>",
        defs(),
        """
<defs>
  <radialGradient id="mimosa-gold" cx="35%" cy="30%" r="75%">
    <stop offset="0" stop-color="#ffe7a0"/>
    <stop offset=".58" stop-color="#f3c764"/>
    <stop offset="1" stop-color="#dba644"/>
  </radialGradient>
  <filter id="wreath-shadow" x="-20%" y="-30%" width="140%" height="170%">
    <feDropShadow dx="0" dy="5" stdDeviation="5" flood-color="#603e39" flood-opacity=".16"/>
  </filter>
</defs>
<g filter="url(#wreath-shadow)">
""",
    ]

    # Soft gold ring ties the botanical wreath to the crest.
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 10}" ry="{ry - 8}" fill="none" '
        'stroke="#c9ad6d" stroke-width="1.2" opacity=".52"/>'
    )
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 22}" ry="{ry - 18}" fill="none" '
        'stroke="#c9ad6d" stroke-width=".7" opacity=".34" stroke-dasharray="1.5 9" stroke-linecap="round"/>'
    )

    # The wreath is built from three slender, slightly irregular closed vines.
    for level, (drx, dry, phase, width, opacity) in enumerate(
        [(0, 0, -0.05, 2.1, .82), (8, 5, -0.16, 1.15, .62), (-5, -4, -0.11, 1.0, .5)]
    ):
        pts = []
        for i in range(26):
            t = 2 * math.pi * i / 26 + phase
            wobble = 1 + .015 * math.sin(i * 2.6 + level * 1.3)
            pts.append((cx + (rx - drx) * wobble * math.cos(t), cy + (ry - dry) * wobble * math.sin(t)))
        parts.append(
            f'<path d="{smooth_closed(pts)}" fill="none" stroke="url(#vine)" '
            f'stroke-width="{width}" opacity="{opacity}" stroke-linecap="round"/>'
        )

    # Back layer of sage leaves.
    for i in range(52):
        t = 2 * math.pi * i / 52 + rng.uniform(-.035, .035)
        px = cx + (rx - rng.uniform(0, 15)) * math.cos(t)
        py = cy + (ry - rng.uniform(0, 9)) * math.sin(t)
        radial = math.degrees(math.atan2(py - cy, px - cx))
        tangent = radial + 90
        sign = -1 if i % 2 else 1
        ang = tangent + sign * rng.uniform(23, 63) + rng.uniform(-9, 9)
        length = rng.uniform(22, 43) * (1.0 if i % 3 else 1.12)
        width = length * rng.uniform(.23, .35)
        kind = rng.choice(["leaf-1", "leaf-2", "leaf-3", "leaf-1", "leaf-gold"])
        parts.append(leaf(px, py, ang, length, width, kind))

    # Blooms are not placed on a rigid grid: big blossoms alternate with small
    # ones, buds and soft gold mimosa.
    blooms = [
        (164, 31, "ivory", -24),
        (190, 24, "blush", 8),
        (212, 34, "peach", -8),
        (238, 23, "ivory", 16),
        (260, 31, "blush", -12),
        (284, 23, "peach", 12),
        (305, 33, "ivory", -5),
        (327, 24, "blush", 14),
        (349, 32, "peach", 3),
        (13, 23, "ivory", -18),
        (31, 31, "blush", -5),
        (53, 25, "peach", 22),
        (76, 33, "ivory", -12),
        (101, 24, "blush", 7),
        (124, 32, "peach", -10),
        (146, 23, "ivory", 12),
    ]
    for n, (deg, size, pal, rot) in enumerate(blooms):
        t = math.radians(deg)
        push = 2 if n % 3 else -2
        x = cx + (rx + push) * math.cos(t)
        y = cy + (ry + push * .45) * math.sin(t)
        parts.append(blossom(x, y, size, pal, rot))

    # Buds peek between the open flowers.
    for n, (deg, length) in enumerate([(176, 18), (200, 15), (224, 16), (250, 18), (273, 15), (317, 16),
                                         (338, 15), (3, 17), (22, 14), (43, 15), (65, 15), (89, 17),
                                         (113, 14), (136, 15), (152, 14)]):
        t = math.radians(deg)
        x = cx + (rx + 8) * math.cos(t)
        y = cy + (ry + 6) * math.sin(t)
        radial = math.degrees(math.atan2(y - cy, x - cx))
        parts.append(bud(x, y, radial + 10, length))

    # Foreground leaves partially cover the stems and petals for depth.
    for i in range(17):
        t = math.radians(i * 360 / 17 + 7)
        px = cx + (rx - 14) * math.cos(t)
        py = cy + (ry - 8) * math.sin(t)
        radial = math.degrees(math.atan2(py - cy, px - cx))
        sign = -1 if i % 2 else 1
        ang = radial + 90 + sign * rng.uniform(36, 68)
        parts.append(leaf(px, py, ang, rng.uniform(25, 39), rng.uniform(6, 10), rng.choice(["leaf-1", "leaf-2", "leaf-3"])))

    # Golden mimosa sprays on the right and left.
    parts.append(mimosa(676, 233, -58, .93))
    parts.append(mimosa(89, 124, 128, .84))
    parts.append(mimosa(633, 84, -115, .74))

    # Tiny dew drops and pollen dots add little points of light.
    for _ in range(36):
        t = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(-3, 13)
        x = cx + (rx + rr) * math.cos(t)
        y = cy + (ry + rr * .55) * math.sin(t)
        rad = rng.choice([1.0, 1.2, 1.6, 2.1])
        fill = rng.choice(["#f8db97", "#fff7e8", "#e9b55b"])
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{fill}" opacity="{rng.uniform(.55, .95):.2f}"/>')

    parts.append(butterfly(651, 91, 18, .9))
    parts.append(butterfly(128, 258, -24, .64))
    parts.append("</g></svg>")
    return "\n".join(parts)


def sprig() -> str:
    W, H = 600, 300
    cx, cy, rx, ry = 300, 150, 226, 83
    rng = random.Random(810)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Весенний цветочный орнамент">',
        "<title>Весенний цветочный орнамент</title>",
        defs(),
        """
<defs>
  <radialGradient id="mimosa-gold" cx="35%" cy="30%" r="75%">
    <stop offset="0" stop-color="#ffe7a0"/>
    <stop offset=".58" stop-color="#f3c764"/>
    <stop offset="1" stop-color="#dba644"/>
  </radialGradient>
  <filter id="sprig-shadow" x="-20%" y="-40%" width="140%" height="180%">
    <feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#5e3e37" flood-opacity=".18"/>
  </filter>
</defs>
<g filter="url(#sprig-shadow)">
"""
    ]
    parts.append(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 7}" ry="{ry - 5}" fill="none" '
        'stroke="#c9ad6d" stroke-width="1" opacity=".45"/>'
    )
    for level, (drx, dry, phase, op) in enumerate([(0, 0, -.08, .82), (7, 5, -.18, .52)]):
        pts = []
        for i in range(22):
            t = 2 * math.pi * i / 22 + phase
            pts.append((cx + (rx - drx) * math.cos(t), cy + (ry - dry) * math.sin(t)))
        parts.append(
            f'<path d="{smooth_closed(pts)}" fill="none" stroke="url(#vine)" '
            f'stroke-width="{1.7 if level == 0 else 1:.1f}" opacity="{op}" stroke-linecap="round"/>'
        )
    for i in range(38):
        t = 2 * math.pi * i / 38 + rng.uniform(-.04, .04)
        px, py = cx + (rx - rng.uniform(0, 13)) * math.cos(t), cy + (ry - rng.uniform(0, 10)) * math.sin(t)
        radial = math.degrees(math.atan2(py - cy, px - cx))
        ang = radial + 90 + (-1 if i % 2 else 1) * rng.uniform(26, 62)
        l = rng.uniform(17, 32)
        parts.append(leaf(px, py, ang, l, l * rng.uniform(.25, .36), rng.choice(["leaf-1", "leaf-2", "leaf-3", "leaf-gold"])))
    for deg, size, pal, rot in [
        (160, 23, "ivory", -12), (190, 27, "blush", 8), (221, 21, "peach", -4),
        (250, 25, "ivory", 12), (281, 22, "blush", -8), (309, 27, "peach", 5),
        (339, 21, "ivory", -12), (9, 25, "blush", 2), (39, 22, "peach", 12),
        (68, 26, "ivory", -8), (100, 21, "blush", 6), (131, 24, "peach", -10),
    ]:
        t = math.radians(deg)
        parts.append(blossom(cx + (rx - 1) * math.cos(t), cy + (ry - 1) * math.sin(t), size, pal, rot))
    for deg, l in [(174, 13), (207, 14), (237, 12), (265, 13), (296, 12), (324, 13), (353, 12), (24, 13), (53, 12), (85, 13), (116, 12), (146, 12)]:
        t = math.radians(deg)
        x, y = cx + (rx + 6) * math.cos(t), cy + (ry + 4) * math.sin(t)
        radial = math.degrees(math.atan2(y - cy, x - cx))
        parts.append(bud(x, y, radial + 12, l))
    parts.append(mimosa(518, 191, -58, .55))
    parts.append(mimosa(83, 107, 124, .55))
    for _ in range(25):
        t = rng.uniform(0, 2 * math.pi)
        x = cx + (rx + rng.uniform(-5, 9)) * math.cos(t)
        y = cy + (ry + rng.uniform(-4, 6)) * math.sin(t)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.choice([.9, 1.1, 1.4, 1.8])}" '
            f'fill="{rng.choice(["#f8db97", "#fff7e8", "#e9b55b"])}" opacity="{rng.uniform(.55, .95):.2f}"/>'
        )
    parts.append(butterfly(487, 84, 15, .58))
    parts.append("</g></svg>")
    return "\n".join(parts)


def background() -> str:
    """Light, mostly transparent tile with drifting petals and pale blossoms."""
    W = H = 900
    rng = random.Random(2027)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        defs("bg-"),
        """
<defs>
  <radialGradient id="bg-mimosa" cx="35%" cy="30%" r="75%">
    <stop offset="0" stop-color="#ffebae"/>
    <stop offset="1" stop-color="#ecc166"/>
  </radialGradient>
</defs>
""",
    ]

    def local_blossom(cx, cy, r, pal, rot, op):
        # Simple 5-petal silhouette: cleaner and calmer at low opacity than the
        # detailed foreground flowers.
        colors = {
            "blush": ("#f4c4c2", "#fff7f0", "#deb3a2"),
            "ivory": ("#fff8ee", "#e9d8c4", "#dfcaba"),
            "peach": ("#f8d6be", "#fff9f0", "#dcb394"),
        }[pal]
        s = [f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({rot:.1f})" opacity="{op:.2f}">']
        for n in range(5):
            s.append(
                f'<path d="M0,0 C{-r * .62:.1f},{-r * .2:.1f} {-r * .82:.1f},{-r * .86:.1f} 0,{-r * 1.12:.1f} '
                f'C{r * .82:.1f},{-r * .86:.1f} {r * .62:.1f},{-r * .2:.1f} 0,0 Z" '
                f'transform="rotate({n * 72})" fill="{colors[0]}" stroke="{colors[2]}" stroke-width=".8" stroke-opacity=".5"/>'
            )
        s.append(f'<circle r="{r * .19:.1f}" fill="{colors[1]}"/><circle r="{r * .08:.1f}" fill="{colors[2]}" opacity=".7"/>')
        s.append("</g>")
        return "".join(s)

    def bg_leaf(x, y, ang, l, op, col):
        w = l * rng.uniform(.23, .33)
        return (
            f'<path transform="translate({x:.1f} {y:.1f}) rotate({ang:.1f})" '
            f'd="M0,0 C{l * .2:.1f},{-w:.1f} {l * .64:.1f},{-w * .85:.1f} {l:.1f},0 '
            f'C{l * .63:.1f},{w:.1f} {l * .2:.1f},{w * .8:.1f} 0,0 Z" '
            f'fill="{col}" opacity="{op:.2f}"/>'
        )

    # Large, barely-there blossoms anchor the tile at four different heights.
    for cx, cy, r, pal, rot, op in [
        (102, 152, 58, "ivory", 12, .38),
        (722, 108, 42, "blush", -12, .30),
        (672, 710, 66, "ivory", 22, .30),
        (172, 742, 40, "peach", -8, .36),
        (454, 436, 32, "blush", 18, .18),
    ]:
        parts.append(local_blossom(cx, cy, r, pal, rot, op))

    # Faint curving sprigs.
    for pts, op in [
        ([(42, 252), (125, 270), (190, 215), (238, 190)], .28),
        ([(644, 202), (690, 252), (780, 264), (845, 202)], .25),
        ([(586, 788), (630, 722), (694, 654), (710, 592)], .22),
        ([(70, 608), (125, 630), (164, 680), (186, 738)], .22),
    ]:
        d = f"M{pts[0][0]},{pts[0][1]} "
        for i in range(1, len(pts)):
            px, py = pts[i - 1]
            qx, qy = pts[i]
            d += f"Q{px + (qx - px) * .52:.1f},{py - 28:.1f} {qx},{qy} "
        parts.append(f'<path d="{d}" fill="none" stroke="#9aad8f" stroke-width="1.6" opacity="{op}" stroke-linecap="round"/>')
        for i in range(1, len(pts) - 1):
            px, py = pts[i]
            for s in (-1, 1):
                parts.append(bg_leaf(px, py, s * 55 + rng.uniform(-20, 20), rng.uniform(22, 34), .25 if op > .23 else .19, rng.choice(["#a9ba9e", "#bbc9ae", "#a7b99b"])))

    # Sage leaves and slender gold mimosa twigs.
    for _ in range(30):
        x, y = rng.uniform(48, W - 48), rng.uniform(48, H - 48)
        parts.append(bg_leaf(x, y, rng.uniform(-80, 80), rng.uniform(18, 34), rng.uniform(.12, .24), rng.choice(["#a7b99e", "#b9c7ad", "#a2b499", "#c5c99f"])))
    for cx, cy, ang, sc in [(798, 330, -34, 1.05), (340, 80, 38, .8), (292, 810, -52, .8)]:
        tx, ty = -10, 0
        for j in range(13):
            a = math.radians(ang)
            x = cx + math.cos(a) * (j * 6 - 30) * sc + rng.uniform(-7, 7)
            y = cy + math.sin(a) * (j * 6 - 30) * sc + rng.uniform(-9, 9)
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(2.4, 4.8) * sc:.1f}" fill="#efc76a" opacity="{rng.uniform(.22, .42):.2f}"/>')

    # Drifting petals of different shapes and orientations.
    for _ in range(110):
        x, y = rng.uniform(30, W - 30), rng.uniform(30, H - 30)
        ang = rng.uniform(-80, 100)
        l = rng.uniform(7, 18)
        w = l * rng.uniform(.34, .55)
        col = rng.choice(["#edb6b7", "#f5d0c9", "#f4d8bb", "#e7c1cd", "#f3e0ce", "#dfaeaa"])
        op = rng.uniform(.20, .46)
        parts.append(
            f'<path transform="translate({x:.1f} {y:.1f}) rotate({ang:.1f})" '
            f'd="M{-l:.1f},0 C{-l * .45:.1f},{-w:.1f} {l * .55:.1f},{-w * .85:.1f} {l:.1f},0 '
            f'C{l * .4:.1f},{w * .72:.1f} {-l * .55:.1f},{w * .9:.1f} {-l:.1f},0 Z" '
            f'fill="{col}" opacity="{op:.2f}"/>'
        )
    for _ in range(42):
        x, y = rng.uniform(20, W - 20), rng.uniform(20, H - 20)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(1.6, 4.2):.1f}" '
            f'fill="{rng.choice(["#e3bd68", "#e8c7b6", "#d1c49b"])}" opacity="{rng.uniform(.22, .48):.2f}"/>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    (OUT / "spring-wreath.svg").write_text(wreath(), encoding="utf-8", newline="\n")
    (OUT / "spring-sprig.svg").write_text(sprig(), encoding="utf-8", newline="\n")
    (OUT / "spring-background.svg").write_text(background(), encoding="utf-8", newline="\n")
    print("Spring artwork:")
    for name in ("spring-wreath.svg", "spring-sprig.svg", "spring-background.svg"):
        path = OUT / name
        print(f"  {name}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
