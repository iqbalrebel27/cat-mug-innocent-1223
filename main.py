#!/usr/bin/env python3
"""Exhibit A: One Wet Paw - original procedural illustration, stdlib only."""
import math, os, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)

def blend(x, y, c, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H: return
    if a > 1: a = 1
    i = (y * W + x) * 3
    buf[i]   = clamp(buf[i]   + (c[0] - buf[i])   * a)
    buf[i+1] = clamp(buf[i+1] + (c[1] - buf[i+1]) * a)
    buf[i+2] = clamp(buf[i+2] + (c[2] - buf[i+2]) * a)

def smooth(d, soft=2.0):
    # d<0 inside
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
            # signed distance approx: min edge dist, sign by ray cast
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

# ---------- palette ----------
TEAL_D=(38,92,96); TEAL=(74,138,138); TEAL_L=(122,178,168)
WOOD=(150,96,58); WOOD_D=(116,70,40); WOOD_L=(182,124,78)
ORANGE=(238,145,52); ORANGE_D=(205,106,32); ORANGE_L=(252,178,92)
CREAM=(255,240,214); PINK=(244,150,150); DARK=(52,36,28)
COFFEE=(74,40,20); COFFEE_L=(122,72,34); RED=(216,64,54); RED_D=(172,42,40)

# ---------- background: wall gradient ----------
for y in range(H):
    t = y / H
    c = tuple(clamp(TEAL_L[i]*(1-t) + TEAL_D[i]*t) for i in range(3))
    row = bytes(c) * W
    buf[y*W*3:(y+1)*W*3] = row
# soft window light, upper right
for rr,aa in [(380,0.025),(340,0.025),(300,0.03),(260,0.03),(220,0.035),(180,0.035),(140,0.04)]:
    ellipse(820, 190, rr, rr*0.76, (255,246,205), aa)
# framed picture (tiny, far left) - a fish, cat's alibi decor
rrect(118, 168, 168, 136, 12, (96,64,42))
rrect(118, 168, 148, 116, 8, (250,243,225))
polygon([(78,168),(128,138),(128,198)], (96,160,180))
ellipse(140,168,34,24,(96,160,180)); circle(152,162,5,DARK)
# hanging plant top-left corner
curve([(60,0),(58,60),(66,110)], 5, (52,110,74))
for (lx,ly,lr) in [(44,70,-0.7),(80,86,0.7),(50,118,-0.5),(84,128,0.5),(64,150,0.1)]:
    ellipse(lx,ly,16,30,(66,140,88),1.0,lr)

# ---------- table ----------
for y in range(712, H):
    t = (y-712)/(H-712)
    c = tuple(clamp(WOOD_L[i]*(1-t) + WOOD_D[i]*t) for i in range(3))
    buf[y*W*3:(y+1)*W*3] = bytes(c) * W
segment(0,712,W,712,6,WOOD_D,0.8)
for yy in (800, 892, 968):
    segment(0,yy,W,yy,4,WOOD_D,0.35)
for (gx,gy,gl) in [(120,760,180),(700,845,220),(240,930,260),(820,950,150)]:
    curve([(gx,gy),(gx+gl*0.5,gy+6),(gx+gl,gy)], 3, WOOD_D, 0.30)

# ---------- coffee spill (evidence, foreground right) ----------
ellipse(742, 884, 262, 86, COFFEE)
ellipse(620, 856, 150, 58, COFFEE)
ellipse(880, 850, 150, 54, COFFEE)
ellipse(742, 884, 262, 86, COFFEE_L, 0.0)
ellipse(700, 862, 170, 42, COFFEE_L, 0.55)
ellipse(640, 848, 80, 20, (170,110,60), 0.5)
for (dx,dy,dr) in [(468,902,16),(500,940,11),(950,930,18),(985,884,10),(560,968,12)]:
    ellipse(dx,dy,dr,dr*0.55,COFFEE)
# pawprint trail: from spill toward the cat (the prosecution rests)
def pawprint(cx, cy, s, rot, a=0.92):
    ellipse(cx, cy, 17*s, 13*s, COFFEE, a, rot)
    for (ox,oy) in [(-20,-14),(-7,-20),(7,-20),(20,-14)]:
        ca,sa = math.cos(rot), math.sin(rot)
        ellipse(cx+ox*s*ca-oy*s*sa, cy+ox*s*sa+oy*s*ca, 6.5*s, 8.5*s, COFFEE, a, rot)
pawprint(560, 884, 0.95, -0.5)
pawprint(492, 916, 0.9, -0.9)
pawprint(428, 892, 0.85, -0.4)

# ---------- cat shadow ----------
ellipse(408, 896, 270, 52, (60,34,18), 0.35)

# ---------- tail curled around front ----------
curve([(640,830),(700,884),(620,930),(470,936),(330,918)], 62, ORANGE)
curve([(640,830),(700,884),(620,930),(470,936),(330,918)], 62, ORANGE_D, 0.0)
for (tx,ty) in [(668,866),(600,916),(500,934)]:
    segment(tx,ty-26,tx-8,ty+26,16,ORANGE_D,0.85)
ellipse(318,914,44,30,CREAM)  # tail tip

# ---------- body: seated, prim, upright ----------
ellipse(408, 730, 238, 210, ORANGE)            # haunches
ellipse(408, 648, 188, 216, ORANGE)            # torso
ellipse(408, 690, 118, 168, CREAM)             # chest bib
# side haunch shading + stripes
ellipse(232, 760, 74, 130, ORANGE_D, 0.45, 0.25)
ellipse(584, 760, 74, 130, ORANGE_D, 0.45, -0.25)
for (sx,sy,rot) in [(238,690,0.5),(228,756,0.4),(578,690,-0.5),(588,756,-0.4)]:
    segment(sx-34*math.cos(rot), sy-34*math.sin(rot), sx+34*math.cos(rot), sy+34*math.sin(rot), 15, ORANGE_D, 0.8)
ellipse(306, 622, 34, 44, ORANGE)
ellipse(510, 622, 34, 44, ORANGE)
# front legs straight down, paws together (too neat)
segment(356, 700, 352, 868, 66, ORANGE)
segment(460, 700, 464, 868, 66, ORANGE)
segment(356, 700, 352, 868, 66, ORANGE_L, 0.25)
ellipse(350, 884, 52, 34, CREAM)               # left paw, clean
ellipse(466, 884, 52, 34, COFFEE)              # right paw: DIPPED. Exhibit A.
ellipse(466, 876, 40, 24, COFFEE_L, 0.7)
for tx in (332, 350, 368):
    segment(tx, 862, tx, 884, 5, ORANGE_D, 0.7)
for tx in (448, 466, 484):
    segment(tx, 862, tx, 884, 5, DARK, 0.6)
curve([(512,896),(518,922)], 9, COFFEE)
ellipse(519,934,8,11,COFFEE)
# hind paws peeking at sides
ellipse(206, 884, 62, 36, ORANGE); ellipse(610, 884, 62, 36, ORANGE)
ellipse(196, 890, 40, 24, CREAM);  ellipse(620, 890, 40, 24, CREAM)

# ---------- head: HUGE, innocent ----------
# ears first
polygon([(196,318),(226,96),(392,196)], ORANGE)
polygon([(620,318),(590,96),(424,196)], ORANGE)
polygon([(228,300),(246,140),(364,212)], PINK)
polygon([(588,300),(570,140),(452,212)], PINK)
ellipse(408, 392, 272, 240, ORANGE)            # skull/cheeks
ellipse(408, 452, 210, 168, ORANGE_L, 0.35)
# cheek fluff
polygon([(150,430),(196,520),(140,540),(212,596),(300,560)], ORANGE)
polygon([(666,430),(620,520),(676,540),(604,596),(516,560)], ORANGE)
# forehead tabby stripes
for (sx,sl) in [(330,64),(408,84),(486,64)]:
    segment(sx, 176, sx, 176+sl, 17, ORANGE_D, 0.85)
# cream muzzle
ellipse(408, 516, 148, 96, CREAM)
ellipse(330, 496, 84, 66, CREAM)
ellipse(486, 496, 84, 66, CREAM)
# blush of innocence
ellipse(252, 500, 44, 26, PINK, 0.45)
ellipse(564, 500, 44, 26, PINK, 0.45)

# eyes: enormous, round, pleading - staring straight at viewer
for ex in (296, 520):
    ellipse(ex, 392, 74, 86, (255,255,255))            # sclera
    ellipse(ex, 398, 56, 68, (64,150,92))              # iris green
    ellipse(ex, 398, 56, 68, (30,110,64), 0.35)
    ellipse(ex, 402, 27, 40, (18,16,14))               # pupil
    circle(ex-20, 366, 17, (255,255,255))              # big highlight
    circle(ex+18, 430, 8, (255,255,255), 0.9)          # small highlight
    # upper eyelid line
    curve([(ex-72,368),(ex-40,318),(ex+6,306),(ex+52,322),(ex+74,366)], 10, DARK, 0.9)
    # raised innocent brows
    curve([(ex-56,290),(ex-36,272),(ex-8,264),(ex+22,266),(ex+46,282)], 8, ORANGE_D, 0.85)

# nose + tiny "who, me?" mouth
polygon([(382,492),(434,492),(408,522)], (226,104,116))
curve([(408,522),(408,538)], 6, DARK, 0.85)
curve([(408,538),(382,554),(356,546)], 7, DARK, 0.9)
curve([(408,538),(434,554),(460,546)], 7, DARK, 0.9)
# chin dot
circle(408, 578, 5, ORANGE_D, 0.6)
# whiskers
for (x1,y1,x2,y2) in [(300,500,120,462),(296,528,116,528),(302,554,140,592),
                      (516,500,696,462),(520,528,700,528),(514,554,676,592)]:
    segment(x1,y1,x2,y2,5,(255,252,244),0.95)

# ---------- tipped mug (foreground right, on its side) ----------
# handle: big loop sticking UP so it reads "mug" at thumbnail size
hp=[(838,716),(862,668),(896,640),(934,638),(958,664),(962,708),(940,744),(914,760)]
curve(hp, 40, RED_D)
curve(hp, 26, RED)
curve([(856,696),(884,656),(922,650)], 9, (255,190,175), 0.7)
# body: horizontal cylinder tilted slightly, shorter & fatter
rrect(796, 790, 282, 208, 48, RED, 1.0, -0.08)
rrect(796, 758, 282, 128, 48, (236,96,82), 0.55, -0.08)   # top light
rrect(796, 852, 282, 76, 38, RED_D, 0.65, -0.08)          # bottom shade
# white band + paw emblem on mug
rrect(846, 790, 56, 198, 22, CREAM, 0.95, -0.08)
ellipse(846, 804, 21, 17, RED, 1.0, -0.08)
for (ox,oy) in [(-25,-25),(-8,-31),(8,-31),(25,-25)]:
    ellipse(846+ox, 804+oy, 7, 9, RED)
# opening facing left toward spill: wide rim + dark coffee inside
ellipse(662, 798, 64, 102, CREAM, 1.0, -0.08)
ellipse(662, 798, 50, 88, COFFEE, 1.0, -0.08)
ellipse(652, 770, 28, 50, COFFEE_L, 0.85, -0.08)
ellipse(640, 742, 12, 20, (190,130,80), 0.8, -0.08)
# coffee dribble from rim to puddle
curve([(640,872),(626,902),(612,924)], 20, COFFEE)
ellipse(608, 932, 30, 13, COFFEE)
# mug highlight streak
curve([(726,722),(796,710),(862,714)], 12, (255,210,200), 0.55)

# ---------- FRONT spill layer: coffee floods toward viewer, over table edge ----------
ellipse(760, 946, 300, 74, COFFEE)
ellipse(600, 924, 150, 52, COFFEE)
ellipse(916, 918, 140, 48, COFFEE)
ellipse(720, 924, 150, 30, COFFEE_L, 0.38)
ellipse(650, 912, 70, 15, (170,110,60), 0.42)
ellipse(856, 938, 56, 13, (170,110,60), 0.30)
for (dx,dy,dr) in [(440,958,15),(398,930,10),(990,968,14)]:
    ellipse(dx,dy,dr,dr*0.55,COFFEE)
# pawprints ON the table walking from puddle to the wet paw (visible now)
pawprint(392, 972, 0.9, -1.2)
pawprint(308, 946, 0.85, -0.7)
pawprint(238, 978, 0.8, -1.1)
# drips over table front edge
curve([(880,978),(878,1010)], 18, COFFEE)
curve([(700,990),(700,1018)], 14, COFFEE)

# ---------- steam wisps from the spill (it JUST happened) ----------
for (sx, ph) in [(716,0),(812,2.1)]:
    pts = [(sx + 24*math.sin(ph + t*2.6), 806 - t*140) for t in [i/20 for i in range(21)]]
    ribbon = [(x-8, y) for x, y in pts] + [(x+8, y) for x, y in reversed(pts)]
    polygon(ribbon, (255,255,255), 0.22)
    ribbon2 = [(x-3.5, y) for x, y in pts] + [(x+3.5, y) for x, y in reversed(pts)]
    polygon(ribbon2, (255,255,255), 0.25)

# ---------- vignette ----------
for y in range(H):
    for x in range(0, W, 4):
        d = math.hypot(x-512, y-512) / 724
        if d > 0.72:
            a = min(0.30, (d-0.72)*0.75)
            for xx in range(x, min(W, x+4)):
                blend(xx, y, (20,30,34), a)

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
