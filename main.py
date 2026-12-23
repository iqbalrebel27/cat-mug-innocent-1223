#!/usr/bin/env python3
"""Never Been Near It - original procedural illustration, stdlib only.

A prim orange tabby sits beside a freshly toppled coffee mug, chin up,
eyes slid as far from the mug as anatomy allows. The crossed paws are
very neat. One of them is dipped in coffee. So is the chest. So is
the floor, in a neat trail of pawprints leading straight to him.
"""
import math, os, random, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)
rng = random.Random(1223)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, c, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H: return
    if a > 1: a = 1
    i = (y * W + x) * 3
    buf[i]   = clamp(buf[i]   + (c[0] - buf[i])   * a)
    buf[i+1] = clamp(buf[i+1] + (c[1] - buf[i+1]) * a)
    buf[i+2] = clamp(buf[i+2] + (c[2] - buf[i+2]) * a)

def smooth(d, soft=2.0):
    t = 0.5 - d / (2 * soft)
    return 0.0 if t <= 0 else 1.0 if t >= 1 else t * t * (3 - 2 * t)

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    R = max(rx, ry) + 3
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy-R)), min(H, int(cy+R)+1)):
        for x in range(max(0, int(cx-R)), min(W, int(cx+R)+1)):
            dx, dy = x - cx, y - cy
            u = (dx*ca + dy*sa) / rx; v = (-dx*sa + dy*ca) / ry
            d = (math.sqrt(u*u + v*v) - 1.0) * min(rx, ry)
            blend(x, y, c, a * smooth(d))

def circle(cx, cy, r, c, a=1.0): ellipse(cx, cy, r, r, c, a)

def polygon(pts, c, a=1.0):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(max(0, int(min(ys))-2), min(H, int(max(ys))+3)):
        for x in range(max(0, int(min(xs))-2), min(W, int(max(xs))+3)):
            inside = False; dmin = 1e9
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
                if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1) + x1:
                    inside = not inside
                vx, vy = x2-x1, y2-y1
                t = max(0.0, min(1.0, ((x-x1)*vx + (y-y1)*vy) / (vx*vx + vy*vy + 1e-9)))
                dmin = min(dmin, math.hypot(x-(x1+t*vx), y-(y1+t*vy)))
            blend(x, y, c, a * smooth(-dmin if inside else dmin))

def segment(x1, y1, x2, y2, w, c, a=1.0):
    R = w/2 + 3
    vx, vy = x2-x1, y2-y1; L2 = vx*vx + vy*vy + 1e-9
    for y in range(max(0, int(min(y1,y2)-R)), min(H, int(max(y1,y2)+R)+1)):
        for x in range(max(0, int(min(x1,x2)-R)), min(W, int(max(x1,x2)+R)+1)):
            t = max(0.0, min(1.0, ((x-x1)*vx + (y-y1)*vy) / L2))
            d = math.hypot(x-(x1+t*vx), y-(y1+t*vy)) - w/2
            blend(x, y, c, a * smooth(d))

def curve(pts, w, c, a=1.0):
    for i in range(len(pts)-1):
        segment(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, c, a)

def bez(p0, p1, p2, n=24):
    return [((1-t)**2*p0[0] + 2*(1-t)*t*p1[0] + t*t*p2[0],
             (1-t)**2*p0[1] + 2*(1-t)*t*p1[1] + t*t*p2[1])
            for t in (i/n for i in range(n+1))]

def rrect(cx, cy, w, h, r, c, a=1.0, rot=0.0):
    R = math.hypot(w, h)/2 + 3
    ca, sa = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy-R)), min(H, int(cy+R)+1)):
        for x in range(max(0, int(cx-R)), min(W, int(cx+R)+1)):
            dx, dy = x-cx, y-cy
            u = dx*ca + dy*sa; v = -dx*sa + dy*ca
            qx = abs(u) - (w/2 - r); qy = abs(v) - (h/2 - r)
            d = math.hypot(max(qx,0), max(qy,0)) + min(max(qx,qy), 0) - r
            blend(x, y, c, a * smooth(d))

def fur(cx, cy, rx, ry, c_dark, c_light, count, avoid=None):
    """Short directional fur strokes clipped to an ellipse."""
    placed = 0; tries = 0
    while placed < count and tries < count * 30:
        tries += 1
        ang = rng.uniform(0, 2*math.pi); rr = math.sqrt(rng.uniform(0, 0.92))
        x = cx + math.cos(ang)*rx*rr; y = cy + math.sin(ang)*ry*rr
        if avoid and avoid(x, y): continue
        ln = rng.uniform(14, 30); tilt = rng.uniform(-0.35, 0.35) + (x-cx)/rx*0.55
        col = c_dark if rng.random() < 0.62 else c_light
        segment(x, y, x + math.sin(tilt)*ln, y + math.cos(tilt)*ln,
                rng.uniform(3.5, 5.5), col, rng.uniform(0.16, 0.34))
        placed += 1

# ---------- palette ----------
WALL_T=(196,205,176); WALL_B=(120,150,132)          # warm sage kitchen wall
WOOD=(176,118,70); WOOD_D=(128,78,42); WOOD_L=(208,152,96)
ORANGE=(240,150,54); ORANGE_D=(198,100,30); ORANGE_DD=(164,76,24)
ORANGE_L=(253,186,102); CREAM=(255,242,220); PINK=(242,148,146)
INK=(58,38,26); COFFEE=(78,42,20); COFFEE_D=(54,28,14); COFFEE_L=(140,84,40)
RED=(214,58,48); RED_D=(164,36,34); RED_L=(242,110,90)
SKY=(255,236,190); SKY2=(188,224,228)

# ---------- wall ----------
for y in range(H):
    t = y / H
    c = tuple(clamp(WALL_T[i]*(1-t) + WALL_B[i]*t) for i in range(3))
    buf[y*W*3:(y+1)*W*3] = bytes(c) * W
# subtle wall panels / wainscot line
segment(0, 648, W, 648, 5, (104,132,112), 0.55)
for px in (90, 300, 510):
    rrect(px+70, 560, 150, 130, 10, (150,172,146), 0.35)

# ---------- window, top right: morning, the light he is ignoring ----------
rrect(812, 252, 356, 412, 18, (250,244,226))                 # frame
rrect(812, 252, 322, 378, 12, SKY2)
for y in range(70, 440):                                      # dawn gradient in glass
    t = (y-70)/370
    c = tuple(clamp(SKY[i]*(1-t) + SKY2[i]*t) for i in range(3))
    for x in range(655, 970):
        blend(x, y, c, 0.85)
circle(898, 158, 52, (255,214,110))                           # sun
circle(898, 158, 70, (255,226,150), 0.35)
ellipse(730, 392, 150, 62, (140,182,140), 0.9)                # hills
ellipse(920, 408, 140, 56, (112,164,124), 0.9)
ellipse(726, 150, 62, 22, (255,255,255), 0.85)                # cloud
ellipse(770, 138, 44, 18, (255,255,255), 0.85)
segment(812, 64, 812, 442, 16, (250,244,226))                 # mullions
segment(640, 252, 984, 252, 16, (250,244,226))
rrect(812, 252, 356, 412, 18, INK, 0.0)
# curtains
polygon([(632,44),(700,44),(684,300),(700,470),(648,470),(636,280)], (196,84,72))
polygon([(992,44),(924,44),(940,300),(924,470),(976,470),(988,280)], (196,84,72))
for cx0 in (656, 676, 948, 968):
    curve([(cx0,60),(cx0-6,260),(cx0,450)], 7, (164,60,52), 0.7)
segment(618, 44, 1006, 44, 12, (120,84,52))                   # rod
circle(614, 44, 14, (120,84,52)); circle(1010, 44, 14, (120,84,52))
# plant on the sill
rrect(700, 462, 64, 52, 8, (184,96,62))
for (lx, ly, lr) in [(678,414,-0.6),(700,398,0.0),(724,414,0.6),(688,428,-0.3),(714,428,0.3)]:
    ellipse(lx, ly, 15, 30, (72,146,92), 1.0, lr)
# light beam slanting down-left onto the table
polygon([(660,120),(950,430),(760,900),(330,760)], (255,240,190), 0.05)
polygon([(700,90),(880,360),(640,860),(420,720)], (255,244,200), 0.04)

# ---------- shelf, top left: jars he also knows nothing about ----------
segment(30, 196, 196, 196, 14, (128,84,50))
segment(30, 204, 196, 204, 6, (96,60,36), 0.7)
for (jx, jw, jh, jc) in [(76,56,84,(232,220,196)), (142,48,66,(214,120,88))]:
    rrect(jx, 196-jh/2, jw, jh, 10, jc)
    rrect(jx, 196-jh-6, jw*0.72, 16, 6, (128,84,50))
    ellipse(jx-jw*0.22, 196-jh*0.62, 7, jh*0.26, (255,255,255), 0.45)
segment(46, 196, 46, 232, 10, (96,60,36)); segment(180, 196, 180, 232, 10, (96,60,36))

# ---------- table: perspective planks ----------
HOR = 684
for y in range(HOR, H):
    t = (y-HOR)/(H-HOR)
    c = tuple(clamp(WOOD_L[i]*(1-t) + WOOD_D[i]*t) for i in range(3))
    buf[y*W*3:(y+1)*W*3] = bytes(c) * W
segment(0, HOR, W, HOR, 7, WOOD_D, 0.85)
for fx in (-420, -60, 300, 660, 1020, 1380):                  # plank seams converge
    segment(512 + (fx-512)*0.32, HOR, fx, H, 5, WOOD_D, 0.42)
for (gy, ga) in [(742,0.30),(816,0.34),(902,0.38)]:           # cross grain
    curve([(0,gy),(340,gy+8),(680,gy-4),(1024,gy+6)], 4, WOOD_D, ga)
for _ in range(46):                                           # wood grain strokes
    gx, gy = rng.uniform(0, 980), rng.uniform(HOR+18, 1000)
    gl = rng.uniform(40, 130)
    curve([(gx,gy),(gx+gl*0.5,gy+rng.uniform(-4,4)),(gx+gl,gy)], 3, WOOD_D, 0.20)
ellipse(700, 830, 330, 120, (255,226,170), 0.13)              # pooled window light

# ---------- contact shadows ----------
ellipse(368, 918, 292, 56, (70,40,20), 0.38)
ellipse(800, 902, 238, 48, (70,40,20), 0.40)

# ---------- tail: curled tight on the FAR side from the mug ----------
tail = bez((196,760),(66,860),(150,946)) + bez((150,946),(216,984),(306,968))[1:]
curve(tail, 74, INK, 0.9)
curve(tail, 62, ORANGE)
curve(tail, 30, ORANGE_L, 0.35)
for (tx, ty, ta) in [(118,884,0.9),(188,950,0.3)]:
    segment(tx-8, ty-28, tx+10, ty+28, 17, ORANGE_D, 0.9)
ellipse(318, 964, 44, 29, CREAM, 1.0, -0.15)                  # tail tip, tucked away

# ---------- body: seated prim, chest out, chin up ----------
ellipse(368, 742, 248, 226, INK, 0.9)                         # outline mass
ellipse(368, 738, 238, 218, ORANGE)
ellipse(368, 660, 196, 210, ORANGE)
ellipse(368, 652, 186, 202, ORANGE_L, 0.28)
ellipse(196, 786, 84, 140, ORANGE_D, 0.50, 0.22)              # haunch shade
ellipse(540, 786, 84, 140, ORANGE_D, 0.42, -0.22)
ellipse(560, 700, 60, 150, (255,214,150), 0.35, -0.2)         # rim light, window side
fur(368, 742, 228, 208, ORANGE_D, ORANGE_L, 260,
    avoid=lambda x, y: ((x-368)/112)**2 + ((y-712)/158)**2 < 1.0)
for (sx, sy, rot) in [(222,700,0.55),(208,778,0.4),(514,700,-0.55),(528,778,-0.4)]:
    segment(sx-36*math.cos(rot), sy-36*math.sin(rot),
            sx+36*math.cos(rot), sy+36*math.sin(rot), 16, ORANGE_D, 0.85)
# cream chest bib
ellipse(368, 712, 112, 160, CREAM)
ellipse(368, 640, 88, 92, CREAM)
fur(368, 712, 104, 150, (232,206,170), (255,250,238), 90)

def pawprint(cx, cy, s, rot, c=COFFEE, a=0.95):
    ellipse(cx, cy, 20*s, 15*s, c, a, rot)
    ca, sa = math.cos(rot), math.sin(rot)
    for (ox, oy) in [(-24,-16),(-8,-23),(8,-23),(24,-16)]:
        ellipse(cx+ox*s*ca-oy*s*sa, cy+ox*s*sa+oy*s*ca, 7.5*s, 10*s, c, a, rot)

# evidence stamped right on the bib
pawprint(404, 700, 1.05, 0.35, COFFEE, 0.88)
ellipse(438, 748, 7, 12, COFFEE, 0.8)                         # a drip escaping down the bib

# ---------- crossed front legs: VERY neat. Too neat. ----------
# left leg crosses over to the right, right leg under to the left
curve(bez((448,688),(428,792),(350,892)), 74, INK, 0.9)       # under-leg outline
curve(bez((448,688),(428,792),(350,892)), 62, ORANGE)
curve(bez((292,688),(330,800),(474,876)), 74, INK, 0.9)       # over-leg outline
curve(bez((292,688),(330,800),(474,876)), 62, ORANGE)
curve(bez((292,688),(330,800),(474,876)), 24, ORANGE_L, 0.4)
for (sx, sy) in [(322,770),(392,842),(438,758)]:
    segment(sx-24, sy-12, sx+24, sy+12, 13, ORANGE_D, 0.75)
# clean paw, tucked left, immaculate
ellipse(338, 904, 58, 36, INK, 0.9)
ellipse(338, 900, 52, 31, CREAM)
for tx in (316, 338, 360):
    segment(tx, 880, tx, 904, 5, ORANGE_D, 0.7)
# THE paw, crossed on top at right: dipped to the wrist in coffee
ellipse(488, 886, 70, 42, INK, 0.9)
ellipse(488, 882, 64, 37, COFFEE)
ellipse(472, 868, 44, 22, COFFEE_L, 0.8)
ellipse(454, 860, 17, 9, (220,170,110), 0.9)                  # wet shine
for tx in (460, 488, 516):
    segment(tx, 856, tx, 886, 6, COFFEE_D, 0.85)
curve([(540,896),(550,930)], 11, COFFEE)                      # drip off the guilty paw
ellipse(551, 946, 10, 14, COFFEE)
# hind paws peeking out, both spotless, naturally
ellipse(178, 900, 66, 38, ORANGE); ellipse(168, 906, 44, 26, CREAM)
ellipse(558, 900, 62, 36, ORANGE); ellipse(568, 906, 42, 24, CREAM)

# ---------- head: big, turned AWAY, deadpan ----------
# left ear: tall, unbothered. right ear: rotated flat toward the mug. listening.
polygon([(168,330),(196,92),(372,196)], INK)
polygon([(178,322),(204,110),(362,202)], ORANGE)
polygon([(212,300),(226,150),(330,214)], PINK)
polygon([(520,196),(700,150),(612,344)], INK)                # swivelled ear, outline
polygon([(528,204),(682,162),(606,330)], ORANGE)
polygon([(556,222),(648,190),(600,306)], PINK)
ellipse(368, 398, 278, 244, INK, 0.92)                        # head outline mass
ellipse(368, 392, 268, 236, ORANGE)
ellipse(368, 330, 230, 170, ORANGE_L, 0.30)                   # crown light
ellipse(150, 470, 80, 130, ORANGE_D, 0.38, 0.25)              # cheek shade, away side
ellipse(590, 440, 66, 140, (255,214,150), 0.38, -0.2)         # rim light, mug side
# cheek fluff spikes
polygon([(118,440),(168,540),(106,556),(188,624),(268,576)], ORANGE)
polygon([(618,440),(568,540),(630,556),(548,624),(468,576)], ORANGE)
fur(368, 392, 258, 226, ORANGE_D, ORANGE_L, 300,
    avoid=lambda x, y: (250 < x < 500 and 430 < y < 620) or
                       ((x-258)/78)**2 + ((y-384)/66)**2 < 1.15 or
                       ((x-478)/78)**2 + ((y-384)/66)**2 < 1.15)
for (sx, sl) in [(286,66),(368,88),(450,66)]:                 # forehead stripes
    segment(sx, 172, sx-6, 172+sl, 18, ORANGE_D, 0.85)
# muzzle pushed up-left: chin high, nose in the air
ellipse(338, 512, 150, 98, CREAM)
ellipse(262, 492, 86, 68, CREAM)
ellipse(420, 496, 82, 64, CREAM)
ellipse(214, 500, 42, 24, PINK, 0.35)                         # faint blush, one side only

# eyes: half-lidded, pupils slid HARD left, away from the scene of the crime
for ex in (258, 478):
    ellipse(ex, 388, 80, 68, INK)                             # liner mass
    ellipse(ex, 390, 74, 62, (255,255,255))
    ellipse(ex-30, 396, 42, 52, (58,148,90))                  # iris, parked at far left
    ellipse(ex-30, 396, 42, 52, (28,104,60), 0.35)
    ellipse(ex-38, 398, 17, 34, (16,14,12))                   # pupil at the very edge
    circle(ex-48, 372, 11, (255,255,255))
    circle(ex-18, 420, 6, (255,255,255), 0.9)
    # heavy unimpressed lid across the top third
    polygon([(ex-78,372),(ex-40,330),(ex+30,326),(ex+78,366),
             (ex+40,352),(ex-20,350),(ex-60,360)], ORANGE)
    curve([(ex-76,368),(ex-30,350),(ex+34,348),(ex+76,364)], 9, INK, 0.95)
    # flat brow: not raised, not worried, never worried
    curve([(ex-58,306),(ex-10,296),(ex+44,300)], 9, ORANGE_DD, 0.9)
# one brow fractionally higher. the only tell.
curve([(420,290),(468,280),(522,286)], 9, ORANGE_DD, 0.0)

# nose in the air + flat deadpan mouth, shifted away from the mug
polygon([(316,478),(368,478),(342,506)], (224,102,114))
curve([(342,506),(342,520)], 6, INK, 0.85)
curve([(292,532),(342,526),(392,532)], 8, INK, 0.95)         # a ruler-straight denial
# whiskers: swept forward, alert despite everything
for (x1,y1,x2,y2) in [(252,492,64,438),(248,520,58,518),(254,546,84,590),
                      (430,492,612,446),(434,520,622,522),(428,546,600,592)]:
    segment(x1,y1,x2,y2,5,(255,252,244),0.95)

ellipse(246, 622, 62, 26, ORANGE, 1.0, 0.35)
ellipse(492, 622, 62, 26, ORANGE, 1.0, -0.35)
# bib top redrawn over the head-outline arc; evidence print fully visible
ellipse(368, 692, 100, 118, CREAM)
fur(368, 692, 92, 108, (232,206,170), (255,250,238), 50)
pawprint(368, 678, 1.25, 0.3, COFFEE, 0.9)
ellipse(398, 726, 7, 13, COFFEE, 0.8)
# crossed legs redrawn over the bib so the prim X reads cleanly
curve(bez((448,688),(428,792),(350,892)), 74, INK, 0.9)
curve(bez((448,688),(428,792),(350,892)), 62, ORANGE)
curve(bez((292,688),(330,800),(474,876)), 74, INK, 0.9)
curve(bez((292,688),(330,800),(474,876)), 62, ORANGE)
curve(bez((292,688),(330,800),(474,876)), 24, ORANGE_L, 0.4)
for (sx, sy) in [(322,770),(392,842),(438,758)]:
    segment(sx-24, sy-12, sx+24, sy+12, 13, ORANGE_D, 0.75)
ellipse(338, 904, 58, 36, INK, 0.9)
ellipse(338, 900, 52, 31, CREAM)
for tx in (316, 338, 360):
    segment(tx, 880, tx, 904, 5, ORANGE_D, 0.7)
ellipse(488, 886, 70, 42, INK, 0.9)
ellipse(488, 882, 64, 37, COFFEE)
ellipse(472, 868, 44, 22, COFFEE_L, 0.8)
ellipse(454, 860, 17, 9, (220,170,110), 0.9)
for tx in (460, 488, 516):
    segment(tx, 856, tx, 886, 6, COFFEE_D, 0.85)
curve([(540,896),(550,930)], 11, COFFEE)
ellipse(551, 946, 10, 14, COFFEE)

# ---------- THE MUG: foreground right, unmistakably a mug, on its side ----------
# big C handle silhouetted up against the window light
handle = bez((838,706),(1032,492),(958,790), 40)
curve(handle, 62, INK, 0.92)
curve(handle, 50, RED)
curve(bez((856,680),(1002,540),(950,752), 32), 16, RED_L, 0.85)
# body: fat horizontal cylinder, tilted, rim toward viewer-left
rrect(796, 792, 348, 238, 56, INK, 0.92, -0.10)
rrect(796, 788, 336, 228, 52, RED, 1.0, -0.10)
rrect(796, 736, 336, 128, 52, RED_L, 0.55, -0.10)            # top light
rrect(796, 866, 336, 82, 40, RED_D, 0.70, -0.10)             # underside shade
rrect(872, 788, 62, 216, 24, CREAM, 0.96, -0.10)             # cream band (no emblem)
curve([(700,706),(800,692),(900,700)], 13, (255,214,200), 0.6)  # gloss streak
# rim: wide ellipse, coffee surface visible inside, tilting out
ellipse(644, 800, 70, 112, INK, 0.92, -0.10)
ellipse(644, 800, 64, 106, CREAM, 1.0, -0.10)
ellipse(644, 800, 52, 92, COFFEE_D, 1.0, -0.10)
ellipse(632, 764, 34, 56, COFFEE, 0.95, -0.10)
ellipse(620, 736, 16, 26, COFFEE_L, 0.9, -0.10)
ellipse(614, 722, 8, 13, (214,164,110), 0.9, -0.10)
# ---------- spill: glossy, lobed, with a splash — not a flat blob ----------
for (px, py, prx, pry) in [(800,942,232,58),(668,926,118,40),(928,922,116,40),
                           (730,968,176,42),(884,964,138,38)]:
    ellipse(px, py, prx, pry, COFFEE)
ellipse(752, 928, 160, 32, COFFEE_L, 0.55)                   # glossy sheen
ellipse(688, 918, 86, 15, (226,178,122), 0.6)
ellipse(862, 948, 72, 13, (226,178,122), 0.42)
ellipse(640, 940, 46, 11, (255,234,196), 0.55)               # window reflection
curve(bez((600,958),(760,992),(952,956)), 7, COFFEE_L, 0.65)  # lit front rim of puddle
for (dx, dy, dr) in [(992,966,15),(1010,922,10),(596,990,12)]:
    ellipse(dx, dy, dr, dr*0.55, COFFEE)
# coffee still pouring from the rim lip down to the puddle (over the spill)
curve(bez((632,880),(640,916),(652,948)), 26, COFFEE)
curve(bez((626,886),(634,916),(646,942)), 9, COFFEE_L, 0.85)
# splash crown where the stream lands
for (sx, sy) in [(612,916),(652,904),(688,918)]:
    ellipse(sx, sy, 6, 11, COFFEE)
    circle(sx, sy-22, 5, COFFEE)
# steam: fat wavy ribbons rising from rim + puddle, bright against sage/red
for (sx, ph, y0, hh) in [(624,0.0,800,250),(788,2.2,906,220),(906,4.0,900,180)]:
    pts = [(sx + 42*math.sin(ph + t*3.4), y0 - t*hh) for t in (i/24 for i in range(25))]
    ribbon = [(x-14, y) for x, y in pts] + [(x+14, y) for x, y in reversed(pts)]
    polygon(ribbon, (255,255,255), 0.26)
    ribbon2 = [(x-5, y) for x, y in pts] + [(x+5, y) for x, y in reversed(pts)]
    polygon(ribbon2, (255,255,255), 0.34)

# ---------- pawprint trail: BIG, marching from puddle to the guilty paw ----------
pawprint(516, 978, 1.55, -0.55)
pawprint(398, 986, 1.6, -0.95)

# ---------- vignette + warm grade ----------
for y in range(H):
    for x in range(0, W, 4):
        d = math.hypot(x-500, y-500) / 724
        if d > 0.74:
            a = min(0.26, (d-0.74)*0.7)
            for xx in range(x, min(W, x+4)):
                blend(xx, y, (34,30,22), a)

def write_png(path):
    raw = b''.join(b'\x00' + bytes(buf[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'wb') as f: f.write(png)
    return len(png)

if __name__ == '__main__':
    outs = []
    d = os.environ.get('MAKEFUN_OUTPUT_DIR')
    if d: outs.append(os.path.join(d, 'entry.png'))
    outs += ['/output/entry.png', 'output/entry.png', 'entry.png']
    done = []
    for p in outs:
        try:
            n = write_png(p); done.append((p, n))
            if p == 'entry.png' or d: break
        except OSError:
            continue
    print('wrote', done)
