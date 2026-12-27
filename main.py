#!/usr/bin/env python3
"""One image: an innocent cat beside a sofa that tells on it. Stdlib only."""
import math, os, struct, zlib

S = 2                 # supersample factor
W = H = 1024
w = h = W * S
buf = bytearray(w * h * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (0, 2, 4))

INK    = C("26323b"); WALL = C("f3e3c2"); WALL2 = C("e9d3ac")
FLOOR  = C("b5794a"); FLOOR2 = C("9c6238"); RUG = C("c94f43"); RUG2 = C("e8b04b")
TEAL   = C("177e7a"); TEALD = C("0f5f5e"); TEALL = C("2a9d97"); TEALX = C("0a4446")
CREAM  = C("fff3d6"); WHITE = C("ffffff"); STUFF = C("fdf6e3")
ORANGE = C("f28c28"); ORANGED = C("c96a12"); ORANGEL = C("ffb347")
PINK   = C("f49ac1"); RED = C("d64545"); MUSTARD = C("e8a317")
GREEN  = C("4e9b47"); GREEND = C("35703a"); GOLD = C("f2c230")
BROWN  = C("6b4226"); GREY = C("8a8f94")

def px(x, y, col, a=255):
    if 0 <= x < w and 0 <= y < h:
        i = (y * w + x) * 3
        if a >= 255:
            buf[i], buf[i+1], buf[i+2] = col
        else:
            t = a / 255.0
            buf[i]   = int(buf[i]   * (1-t) + col[0] * t)
            buf[i+1] = int(buf[i+1] * (1-t) + col[1] * t)
            buf[i+2] = int(buf[i+2] * (1-t) + col[2] * t)

def rect(x0, y0, x1, y1, col, a=255):
    x0, y0, x1, y1 = int(x0*S), int(y0*S), int(x1*S), int(y1*S)
    for y in range(max(0, y0), min(h, y1)):
        base = y * w * 3
        for x in range(max(0, x0), min(w, x1)):
            i = base + x * 3
            if a >= 255:
                buf[i], buf[i+1], buf[i+2] = col
            else:
                t = a / 255.0
                buf[i] = int(buf[i]*(1-t)+col[0]*t)
                buf[i+1] = int(buf[i+1]*(1-t)+col[1]*t)
                buf[i+2] = int(buf[i+2]*(1-t)+col[2]*t)

def ellipse(cx, cy, rx, ry, col, a=255, rot=0.0):
    cx, cy, rx, ry = cx*S, cy*S, rx*S, ry*S
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx*cr)**2 + (ry*sr)**2) + 2
    exty = math.sqrt((rx*sr)**2 + (ry*cr)**2) + 2
    for y in range(int(cy-exty), int(cy+exty)+1):
        if y < 0 or y >= h: continue
        for x in range(int(cx-ext), int(cx+ext)+1):
            if x < 0 or x >= w: continue
            dx, dy = x-cx, y-cy
            u = (dx*cr + dy*sr) / rx; v = (-dx*sr + dy*cr) / ry
            if u*u + v*v <= 1.0:
                px(x, y, col, a)

def poly(pts, col, a=255):
    P = [(x*S, y*S) for x, y in pts]
    ys = [p[1] for p in P]
    for y in range(max(0, int(min(ys))), min(h, int(max(ys))+1)):
        nodes = []
        n = len(P)
        for i in range(n):
            x1, y1 = P[i]; x2, y2 = P[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1) * (x2-x1) / (y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            for x in range(max(0, int(nodes[i])), min(w, int(nodes[i+1])+1)):
                px(x, y, col, a)

def capsule(x1, y1, x2, y2, r, col, a=255):
    x1, y1, x2, y2, r = x1*S, y1*S, x2*S, y2*S, r*S
    dx, dy = x2-x1, y2-y1
    L2 = dx*dx + dy*dy or 1.0
    for y in range(int(min(y1, y2)-r-1), int(max(y1, y2)+r+2)):
        if y < 0 or y >= h: continue
        for x in range(int(min(x1, x2)-r-1), int(max(x1, x2)+r+2)):
            if x < 0 or x >= w: continue
            t = max(0.0, min(1.0, ((x-x1)*dx + (y-y1)*dy) / L2))
            ex, ey = x-(x1+t*dx), y-(y1+t*dy)
            if ex*ex + ey*ey <= r*r:
                px(x, y, col, a)

def line(pts, r, col, a=255):
    for i in range(len(pts)-1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], r, col, a)
    for p in pts:
        ellipse(p[0], p[1], r, r, col, a)

def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n+1):
        t = i / n; u = 1-t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out

def rrect(x0, y0, x1, y1, r, col, a=255):
    rect(x0+r, y0, x1-r, y1, col, a); rect(x0, y0+r, x1, y1-r, col, a)
    for cx, cy in ((x0+r, y0+r), (x1-r, y0+r), (x0+r, y1-r), (x1-r, y1-r)):
        ellipse(cx, cy, r, r, col, a)

def rrect_pts(x0, y0, x1, y1, r):
    pts = []
    for cx, cy, a0 in ((x1-r, y0+r, -90), (x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180)):
        for k in range(9):
            a = math.radians(a0 + k*11.25)
            pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    return pts

def ell_pts(cx, cy, rx, ry, rot=0.0, n=64):
    cr, sr = math.cos(rot), math.sin(rot)
    return [(cx + rx*math.cos(t)*cr - ry*math.sin(t)*sr,
             cy + rx*math.cos(t)*sr + ry*math.sin(t)*cr)
            for t in (2*math.pi*i/n for i in range(n+1))]

def outline_rrect(x0, y0, x1, y1, r, col=INK, lw=4):
    line(rrect_pts(x0, y0, x1, y1, r) + [rrect_pts(x0, y0, x1, y1, r)[0]], lw, col)

def fur_clump(cx, cy, s, col=ORANGE, rot=0.0):
    # wispy tuft: three tapered spikes fanning from a small base
    cr, sr = math.cos(rot), math.sin(rot)
    for k, spread in enumerate((-0.55, 0.0, 0.55)):
        a = rot + spread
        tip = (cx + 1.7*s*math.cos(a), cy + 0.62*s*math.sin(a) - 0.35*s)
        b1 = (cx + 0.55*s*math.cos(a+1.35), cy + 0.4*s*math.sin(a+1.35))
        b2 = (cx + 0.55*s*math.cos(a-1.35), cy + 0.4*s*math.sin(a-1.35))
        poly([b1, tip, b2], col)
    ellipse(cx, cy, s*0.62, s*0.34, col, 255, rot)

def paw(cx, cy, s, col, a=255, rot=0.0):
    ellipse(cx, cy, s, s*0.82, col, a, rot)
    for dx, dy in ((-1.15, -0.95), (-0.4, -1.25), (0.4, -1.25), (1.15, -0.95)):
        cr, sr = math.cos(rot), math.sin(rot)
        ellipse(cx + (dx*cr-dy*sr)*s, cy + (dx*sr+dy*cr)*s, s*0.42, s*0.52, col, a, rot)

def stuffing(cx, cy, s):
    puffs = ((0, 0, 0.85), (-0.75, 0.3, 0.6), (0.75, 0.25, 0.62),
             (-0.4, -0.5, 0.55), (0.42, -0.45, 0.52), (0.05, 0.55, 0.58))
    for dx, dy, r in puffs:
        ellipse(cx+dx*s, cy+dy*s, r*s, r*s*0.82, C("e6d7b4"))
    for dx, dy, r in puffs:
        ellipse(cx+dx*s, cy+dy*s-2, r*s*0.86, r*s*0.7, STUFF)
    for dx, dy in ((-0.4, -0.2), (0.3, 0.15), (-0.05, 0.4)):
        line(bez((cx+dx*s-8, cy+dy*s), (cx+dx*s, cy+dy*s-6),
                 (cx+dx*s+8, cy+dy*s-6), (cx+dx*s+14, cy+dy*s)), 2, C("d8c9a3"))

def claw_slash(x, y, length, lean=26):
    # tapered torn slash: wide at top, point at bottom, pale inner fabric
    poly([(x-11, y), (x+11, y+6), (x-lean+3, y+length), (x-lean-5, y+length-20)], CREAM)
    line([(x-2, y+8), (x-lean-1, y+length-14)], 3, TEALX)
    poly([(x-11, y), (x-2, y+2), (x-lean-5, y+length-20)], C("e8dcc0"))

# ---------------- room ----------------
rect(0, 0, W, 712, WALL)
for i in range(9):  # faint wallpaper stripes
    rect(60 + i*118, 0, 92 + i*118, 712, WALL2, 90)
rect(0, 688, W, 716, C("d9c096"))                    # skirting
rect(0, 716, W, H, FLOOR)
for i in range(6):                                   # floorboards
    y = 752 + i*48
    line([(0, y), (W, y)], 2.5, FLOOR2)
for i in range(8):
    line([(90+i*135, 716), (30+i*150, H)], 2, FLOOR2, 140)

# tilted picture (knocked crooked) top-left
pic = [(52, 66), (292, 44), (306, 232), (66, 256)]
poly(pic, BROWN); poly([(70, 84), (276, 64), (288, 216), (82, 238)], C("a8d8ea"))
ellipse(228, 108, 30, 30, GOLD)
poly([(82, 238), (150, 150), (214, 238)], GREEN)
poly([(160, 238), (232, 168), (288, 216), (288, 238)], GREEND)
line(pic + [pic[0]], 5, INK)

# wall clock top-right, also crooked hands
ellipse(918, 112, 62, 62, WHITE); line(ell_pts(918, 112, 62, 62), 6, INK)
for k in range(12):
    a = k * math.pi / 6
    capsule(918+48*math.cos(a), 112+48*math.sin(a), 918+56*math.cos(a), 112+56*math.sin(a), 3, INK)
line([(918, 112), (918, 74)], 5, INK); line([(918, 112), (950, 128)], 5, INK)
ellipse(918, 112, 7, 7, RED)

# rug
ellipse(545, 892, 462, 118, RUG)
ellipse(545, 892, 408, 96, RUG2)
ellipse(545, 892, 356, 78, RUG)
line(ell_pts(545, 892, 462, 118), 4, C("8f322b"))

# ---------------- sofa ----------------
ellipse(660, 792, 345, 42, C("000000"), 55)          # shadow
rrect(338, 292, 976, 646, 52, TEAL)                  # back
outline_rrect(338, 292, 976, 646, 52, INK, 5)
# back cushions
for x0, x1 in ((432, 668), (684, 900)):
    rrect(x0, 322, x1, 566, 40, TEALL)
    outline_rrect(x0, 322, x1, 566, 40, TEALX, 4)
    for bx in (x0+58, (x0+x1)//2, x1-58):
        for by in (392, 486):
            ellipse(bx, by, 9, 9, TEALD)
            line([(bx-16, by), (bx+16, by)], 2, TEALD, 160)
# claw slashes on back cushion (right)
for i, ln in enumerate((104, 128, 116, 92)):
    claw_slash(748+i*32, 352, ln, 30)
# seat base + cushions
rrect(356, 612, 962, 776, 34, TEALD)
outline_rrect(356, 612, 962, 776, 34, INK, 5)
rrect(438, 548, 672, 668, 30, TEAL)                  # left seat cushion
outline_rrect(438, 548, 672, 668, 30, TEALX, 4)
rrect(684, 548, 912, 668, 30, TEAL)                  # right seat cushion
outline_rrect(684, 548, 912, 668, 30, TEALX, 4)
# cat-shaped dent pressed into right seat cushion: a curled-cat silhouette
ellipse(812, 620, 88, 38, TEALX)                     # curled body dent
ellipse(738, 602, 38, 34, TEALX)                     # head dent resting on paws
poly([(708, 584), (706, 548), (732, 570)], TEALX)    # ear dents, tall and clear
poly([(738, 572), (760, 544), (766, 580)], TEALX)
ellipse(738, 626, 44, 16, TEALX)                     # tucked front paws
line(bez((888, 612), (922, 584), (916, 548), (886, 542)), 12, TEALX)  # tail dent
line(bez((770, 600), (812, 584), (856, 596), (884, 618)), 4, TEALL)   # spine crease
line(bez((716, 612), (732, 620), (748, 620), (760, 612)), 3.5, TEALL) # closed-eye crease
for fx, fy in ((792, 618), (842, 606), (738, 596), (820, 636)):
    fur_clump(fx, fy, 14, ORANGEL, fx)
# torn hole + stuffing + spring on left seat cushion
poly([(500, 586), (548, 566), (596, 584), (612, 622), (566, 648), (512, 640), (486, 614)], TEALX)
for flap in ([(500, 586), (522, 560), (540, 588)], [(596, 584), (622, 566), (612, 600)],
             [(512, 640), (500, 662), (540, 650)]):
    poly(flap, TEALL); line(flap + [flap[0]], 3, TEALX)
stuffing(548, 600, 26); stuffing(602, 630, 16); stuffing(502, 632, 14)
line([(556, 592), (574, 556), (592, 586), (610, 548), (628, 578)], 4.5, GREY)  # spring
line([(628, 578), (646, 566)], 4.5, GREY)
# arms
rrect(312, 428, 452, 756, 48, TEAL)                  # left arm (cat side)
outline_rrect(312, 428, 452, 756, 48, INK, 5)
ellipse(382, 470, 66, 40, TEALL)
rrect(892, 428, 994, 756, 48, TEAL)                  # right arm
outline_rrect(892, 428, 994, 756, 48, INK, 5)
ellipse(943, 470, 48, 40, TEALL)
# BIG claw slashes down the left armrest, stuffing escaping
for i, ln in enumerate((150, 176, 162, 132)):
    claw_slash(352+i*30, 496, ln, 26)
stuffing(368, 576, 19); stuffing(424, 626, 15)
# throw blanket dragged half off right arm, fringe trailing
poly([(888, 446), (990, 446), (984, 676), (952, 706), (922, 664), (896, 690), (884, 560)], MUSTARD)
for i, yy in enumerate(range(492, 664, 36)):
    line([(892, yy), (986, yy+4)], 7, RED if i % 2 else CREAM)
for fx in range(900, 982, 16):
    line([(fx, 682), (fx-4, 712)], 4, MUSTARD)
line([(888, 446), (990, 446), (984, 676), (952, 706), (922, 664), (896, 690), (884, 560), (888, 446)], 4, INK)
ellipse(939, 448, 54, 22, MUSTARD); line(ell_pts(939, 448, 54, 22), 4, INK)  # fold over arm top
line([(892, 448), (986, 448)], 6, RED)
# sofa legs
for lx in (392, 920):
    poly([(lx-16, 770), (lx+16, 770), (lx+10, 816), (lx-10, 816)], BROWN)
    line([(lx-16, 770), (lx+16, 770), (lx+10, 816), (lx-10, 816), (lx-16, 770)], 3.5, INK)

# toppled cushion on the floor, paw print + fur on it
cush = [(598, 800), (660, 772), (776, 764), (812, 800), (826, 852), (760, 882), (646, 892), (606, 852)]
poly(cush, RED); line(cush + [cush[0]], 5, INK)
inner = [(630, 806), (676, 788), (764, 782), (792, 806), (800, 844), (752, 866), (660, 872), (634, 844)]
line(inner + [inner[0]], 4, C("a83232"))
for tx, ty in ((598, 800), (776, 764), (826, 852), (646, 892)):  # corner tassels
    ellipse(tx, ty, 10, 10, MUSTARD); line(ell_pts(tx, ty, 10, 10), 3, INK)
paw(716, 824, 20, C("8f2b2b"), 200, 0.4)
fur_clump(656, 824, 16, ORANGEL, 1.0); fur_clump(776, 856, 14, ORANGE, 2.0)
stuffing(820, 790, 16)

# paw-print trail: sofa -> cat
for (pxx, pyy, rr) in ((470, 806, 0.5), (404, 844, -0.4), (468, 884, 0.4), (392, 922, -0.3)):
    paw(pxx, pyy, 15, C("7a4a28"), 190, rr)
# fur everywhere
for fx, fy, fs in ((500, 760, 19), (880, 736, 18), (610, 916, 20), (900, 900, 19),
                   (452, 700, 15), (700, 716, 16), (840, 690, 15), (330, 860, 17)):
    fur_clump(fx, fy, fs, ORANGEL if fx % 2 else ORANGE, fx * 0.7)

# plant pot, right foreground, one leaf bent
poly([(930, 902), (1010, 902), (996, 992), (944, 992)], C("b85c38"))
line([(930, 902), (1010, 902), (996, 992), (944, 992), (930, 902)], 4, INK)
rect(924, 878, 1016, 906, C("9c4a2c")); outline_rrect(924, 878, 1016, 906, 6, INK, 3.5)
for ang, ln in ((-2.5, 92), (-1.9, 118), (-1.35, 104), (-0.8, 84)):
    ex, ey = 970 + ln*math.cos(ang), 884 + ln*math.sin(ang)
    line(bez((970, 884), (970+ln*0.4*math.cos(ang), 884+ln*0.7*math.sin(ang)),
             (ex, ey+26), (ex, ey)), 9, GREEN)
    ellipse(ex, ey, 26, 13, GREEND, 255, ang+0.6)

# ---------------- the cat (innocent, foreground left) ----------------
ellipse(196, 908, 168, 34, C("000000"), 60)          # shadow
# tail curling round, tip pointing at sofa with stuffing stuck on it
line(bez((300, 856), (392, 884), (428, 824), (398, 772)), 30, ORANGE)
line(bez((300, 856), (392, 884), (428, 824), (398, 772)), 30, ORANGE)
for t in (0.25, 0.5, 0.75):
    bx = (1-t)**3*300 + 3*(1-t)**2*t*392 + 3*(1-t)*t*t*428 + t**3*398
    by = (1-t)**3*856 + 3*(1-t)**2*t*884 + 3*(1-t)*t*t*824 + t**3*772
    capsule(bx-16, by-8, bx+16, by+8, 7, ORANGED)
stuffing(402, 764, 17)
# body: sitting pear
ellipse(196, 742, 132, 168, ORANGE)
line(ell_pts(196, 742, 132, 168), 5, INK)
ellipse(196, 776, 76, 112, CREAM)                    # chest/belly
for sx, sy in ((96, 676), (90, 736), (300, 676), (304, 740)):  # flank stripes
    capsule(sx-22, sy, sx+22, sy+10, 8, ORANGED)
# haunches + hind paws splayed
ellipse(92, 856, 58, 44, ORANGE); line(ell_pts(92, 856, 58, 44), 4.5, INK)
ellipse(302, 856, 58, 44, ORANGE); line(ell_pts(302, 856, 58, 44), 4.5, INK)
for hx in (92, 302):
    for dx in (-20, 0, 20):
        line([(hx+dx, 872), (hx+dx, 892)], 4, ORANGED)
# front legs straight down, paws primly together
for lx in (162, 230):
    rrect(lx-27, 742, lx+27, 898, 26, ORANGE)
    outline_rrect(lx-27, 742, lx+27, 898, 26, INK, 4.5)
    ellipse(lx, 892, 30, 20, CREAM)
    line(ell_pts(lx, 892, 30, 20), 4, INK)
    for dx in (-11, 11):
        line([(lx+dx, 884), (lx+dx, 900)], 3.5, ORANGED)
# ears
poly([(104, 452), (92, 316), (196, 388)], ORANGE)
poly([(288, 452), (300, 316), (196, 388)], ORANGE)
line([(104, 452), (92, 316), (196, 388)], 5, INK)
line([(288, 452), (300, 316), (196, 388)], 5, INK)
poly([(116, 430), (110, 352), (172, 398)], PINK)
poly([(276, 430), (282, 352), (220, 398)], PINK)
# head
ellipse(196, 512, 142, 126, ORANGE)
line(ell_pts(196, 512, 142, 126), 5.5, INK)
ellipse(196, 576, 84, 58, CREAM)                     # muzzle
for sx in (158, 196, 234):                           # forehead stripes
    capsule(sx, 398, sx, 440, 8, ORANGED)
for sx, sy, d in ((70, 520, 1), (322, 520, -1)):     # cheek stripes
    capsule(sx, sy, sx + 34*d, sy+8, 7, ORANGED)
    capsule(sx, sy+34, sx + 30*d, sy+40, 7, ORANGED)
# halo of innocence, slightly crooked
line(ell_pts(196, 318, 74, 20, -0.10), 9, GOLD)
line(ell_pts(196, 318, 74, 20, -0.10), 3, C("c9930a"))
# stuffing puff stuck on one ear — the giveaway on the cat itself
stuffing(292, 330, 19)
# huge innocent eyes, looking up and AWAY from the sofa
for ex in (138, 254):
    ellipse(ex, 506, 37, 44, WHITE)
    line(ell_pts(ex, 506, 37, 44), 4.5, INK)
    ellipse(ex-10, 484, 17, 21, INK)                 # pupils up-left
    ellipse(ex-16, 476, 6, 8, WHITE)                 # sparkle
    ellipse(ex-4, 494, 3.5, 4.5, WHITE)
# raised brows
line(bez((100, 446), (132, 428), (164, 428), (178, 444)), 6, ORANGED)
line(bez((214, 444), (228, 428), (260, 428), (292, 446)), 6, ORANGED)
# nose + tiny 'who, me?' mouth
poly([(182, 556), (210, 556), (196, 572)], PINK)
line([(182, 556), (210, 556), (196, 572), (182, 556)], 3.5, INK)
line(bez((196, 572), (196, 586), (182, 594), (168, 586)), 4.5, INK)
line(bez((196, 572), (196, 586), (210, 594), (224, 586)), 4.5, INK)
ellipse(104, 566, 24, 13, PINK, 150); ellipse(288, 566, 24, 13, PINK, 150)  # blush
# whiskers
for sgn in (-1, 1):
    for dy, tilt in ((-16, -14), (0, 0), (16, 14)):
        line([(196+sgn*52, 562+dy), (196+sgn*158, 562+dy+tilt)], 3.5, C("7a5a3a"))

# ---------------- encode PNG (downsample 2x) ----------------
raw = bytearray()
for y in range(H):
    raw.append(0)
    r0 = (2*y) * w * 3; r1 = (2*y+1) * w * 3
    for x in range(W):
        i0 = r0 + 2*x*3; i1 = r1 + 2*x*3
        raw.append((buf[i0]+buf[i0+3]+buf[i1]+buf[i1+3]) // 4)
        raw.append((buf[i0+1]+buf[i0+4]+buf[i1+1]+buf[i1+4]) // 4)
        raw.append((buf[i0+2]+buf[i0+5]+buf[i1+2]+buf[i1+5]) // 4)

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))

if os.path.isdir("/output"):
    target = "/output/entry.png"
else:
    os.makedirs("output", exist_ok=True)
    target = os.path.join("output", "entry.png")
with open(target, "wb") as f:
    f.write(png)
print(target, len(png))
