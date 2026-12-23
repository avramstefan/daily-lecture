"""Make the printed paper look handled: torn edges, stains, foxing and fold creases.

Everything is drawn as SVG on top of each A4 page. The same seed gives the same wear, so
each day's paper gets its own. Tears stay inside the page margin and stains stay faint,
so the text remains readable.
"""
import math
import random

W, H = 210, 297  # A4 in millimetres
PAPER_EDGE, GONE = "#8a6a3f", "#fdfcf9"  # browned fibres, and the hole where paper is missing


def points(pts):
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def jagged(rng, length, depth, step=1.6):
    """A ragged line: (distance along the edge, depth into the page)."""
    out, x, d = [(0, 0)], 0, depth * 0.3
    while x < length:
        x = min(length, x + rng.uniform(0.3, step))
        d = min(depth, max(0.15, d + rng.uniform(-0.5, 0.5) * depth * 0.45))
        out.append((x, d + rng.uniform(-0.25, 0.25)))
    return out + [(length, 0)]


def tear(rng, side, start, length, depth):
    """A bite out of one edge of the page."""
    place = {"top": lambda a, d: (start + a, d), "bottom": lambda a, d: (start + a, H - d),
             "left": lambda a, d: (d, start + a), "right": lambda a, d: (W - d, start + a)}[side]
    line = jagged(rng, length, depth)
    # taper the ends so the tear starts and finishes at the edge
    pts = [place(a, d * min(1, 3 * math.sin(math.pi * a / length) + 0.05)) for a, d in line]
    return (f'<polyline points="{points(pts)}" fill="none" stroke="{PAPER_EDGE}" '
            f'stroke-width="1.5" opacity=".35"/><polygon points="{points(pts)}" fill="{GONE}"/>'
            f'<polyline points="{points(pts)}" fill="none" stroke="{PAPER_EDGE}" stroke-width=".25"/>')


def blob(rng, cx, cy, r, rough=0.12, n=70):
    """An uneven closed outline around a centre."""
    waves = [(k, rng.uniform(0, 6.3), rng.uniform(0, rough / k ** 0.5)) for k in (2, 3, 5, 9)]
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (1 + sum(s * math.sin(k * a + p) for k, p, s in waves) + rng.uniform(-0.015, 0.015))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return points(pts)


def coffee_ring(rng, cx, cy, r):
    start = rng.uniform(0, 360)
    outline = blob(rng, cx, cy, r, 0.035)
    around = 2 * math.pi * r
    return (f'<polygon points="{outline}" fill="#8b5a2b" opacity=".055"/>'
            f'<polygon points="{outline}" fill="none" stroke="#7a4a1e" stroke-width="{rng.uniform(.9, 1.5):.2f}" '
            f'opacity=".22" stroke-dasharray="{around * .62:.0f} {around * .07:.0f} {around * .2:.0f} {around * .11:.0f}" '
            f'transform="rotate({start:.0f} {cx:.1f} {cy:.1f})"/>'
            f'<polygon points="{blob(rng, cx + .7, cy + .5, r * .96, .04)}" fill="none" stroke="#7a4a1e" '
            f'stroke-width=".3" opacity=".2"/>')


def splash(rng, cx, cy, r):
    drops = "".join(
        f'<circle cx="{cx + math.cos(a) * d:.1f}" cy="{cy + math.sin(a) * d:.1f}" r="{rng.uniform(.3, 1.3):.2f}"/>'
        for a, d in ((rng.uniform(0, 6.3), rng.uniform(r * 1.2, r * 2.4)) for _ in range(9)))
    return f'<g fill="#80501f" opacity=".13"><polygon points="{blob(rng, cx, cy, r, .22)}"/>{drops}</g>'


def foxing(rng, count):
    """The small brown freckles of old paper, gathered in a few patches."""
    patches = [(rng.uniform(0, W), rng.uniform(0, H)) for _ in range(6)]
    dots = []
    for _ in range(count):
        cx, cy = rng.choice(patches)
        dots.append(f'<circle cx="{rng.gauss(cx, 14):.1f}" cy="{rng.gauss(cy, 14):.1f}" '
                    f'r="{rng.choice([.15, .2, .3, .3, .45, .8]):.2f}" opacity="{rng.uniform(.15, .45):.2f}"/>')
    return f'<g fill="#7b4b1c">{"".join(dots)}</g>'


def crease(y, rng):
    tilt = rng.uniform(-1.2, 1.2)
    return (f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y + tilt:.1f}" stroke="#6b5330" stroke-width=".5" opacity=".2"/>'
            f'<line x1="0" y1="{y + .7:.1f}" x2="{W}" y2="{y + tilt + .7:.1f}" stroke="#fffaf0" stroke-width=".8" opacity=".55"/>'
            f'<rect x="0" y="{y - 5:.1f}" width="{W}" height="10" fill="url(#fold)"/>')


DEFS = ('<defs><linearGradient id="fold" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#6b5330" stop-opacity="0"/><stop offset=".5" stop-color="#6b5330" stop-opacity=".1"/>'
        '<stop offset="1" stop-color="#6b5330" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="age" cx=".5" cy=".5" r=".72"><stop offset=".6" stop-color="#8a5a20" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#8a5a20" stop-opacity=".22"/></radialGradient></defs>')


def sheet(rng, number):
    """The wear of one page."""
    art = [f'<rect width="{W}" height="{H}" fill="url(#age)"/>', foxing(rng, rng.randint(90, 160)),
           crease(H / 2 + rng.uniform(-4, 4), rng)]
    if number == 0 or rng.random() < .45:  # the cup stood near an edge, not mid-column
        art.append(coffee_ring(rng, rng.choice([rng.uniform(8, 40), rng.uniform(170, 202)]),
                               rng.uniform(30, 270), rng.uniform(14, 21)))
    for _ in range(rng.randint(1, 2)):
        art.append(splash(rng, rng.uniform(15, 195), rng.uniform(20, 280), rng.uniform(1.5, 4.5)))
    for side in rng.sample(["top", "bottom", "left", "right"], rng.randint(2, 3)):
        edge = W if side in ("top", "bottom") else H
        length = rng.uniform(18, 70)
        art.append(tear(rng, side, rng.uniform(4, edge - length - 4), length, rng.uniform(2.5, 6.5)))
    if rng.random() < .7:  # a corner torn away
        x, y = rng.choice([(0, 0), (W, 0), (0, H), (W, H)])
        a, b = rng.uniform(7, 13), rng.uniform(7, 13)
        sx, sy = (1 if x == 0 else -1), (1 if y == 0 else -1)
        cut = [(x + sx * a * (1 - t) + rng.uniform(-.6, .6), y + sy * b * t + rng.uniform(-.6, .6))
               for t in (i / 14 for i in range(15))]
        art.append(f'<polygon points="{points([(x, y)] + cut)}" fill="{GONE}"/>'
                   f'<polyline points="{points(cut)}" fill="none" stroke="{PAPER_EDGE}" stroke-width=".35"/>')
    return "".join(art)


def wear_html(pages, seed):
    sheets = []
    for n in range(pages):
        rng = random.Random(f"{seed}-{n}")
        sheets.append(f'<svg class="wear" style="top:{n * H}mm" viewBox="0 0 {W} {H}" aria-hidden="true">'
                      f'{DEFS if n == 0 else ""}{sheet(rng, n)}</svg>')
    return "".join(sheets)
