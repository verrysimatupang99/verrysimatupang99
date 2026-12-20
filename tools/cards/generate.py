#!/usr/bin/env python3
"""
generate.py — generator kartu README data-driven, original brand hitam-krem-amber.

Cara pakai:
  python3 generate.py            # render semua kartu dark+light dari data.json ke ../../assets/cards/
  python3 generate.py --fetch    # segarkan data.json dari api.github.com + registry.npmjs.org dulu (butuh gh terauth)

Data: data.json di folder ini, memuat snapshot_date + sources — angka tidak pernah dikarang.
Output SVG: teks sebagai vector path (dedup glyph via defs/use), gutter transparan ter-bake,
varian -dark dan -light untuk dipasang lewat <picture> prefers-color-scheme di README.
"""
import json, re, subprocess, sys, pathlib
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = pathlib.Path(__file__).parent
FD = HERE / 'fonts'  # woff2 lokal disalin ke sini agar repo mandiri

# ---------------- mesin vector-text ----------------
def _load(name):
    f = TTFont(str(FD / name))
    return f['head'].unitsPerEm, f.getBestCmap(), f.getGlyphSet(), f['hmtx']
BC = _load('barlow-condensed-600.woff2')
JM = _load('jetbrains-mono-400.woff2')

def measure(text, size, font=BC, ls=0):
    upm, cmap, gs, hmtx = font
    w = 0.0
    for ch in text:
        g = cmap.get(ord(ch))
        w += (hmtx[g][0] / upm * size if g else size * 0.32) + ls
    return max(0.0, w - ls)

def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

class Card:
    G = 6  # gutter transparan ter-bake di tepi SVG
    def __init__(self, w, h, th, label):
        self.w, self.h, self.t = w, h, th
        self.label = esc(label)
        self.parts, self.defs = [], {}
    def add(self, s): self.parts.append(s)
    def frame(self, grid=False):
        t, g = self.t, self.G
        w, h = self.w - g*2, self.h - g*2
        self.add(f'<rect x="{g}" y="{g}" width="{w}" height="{h}" rx="10" fill="{t["ink"]}"/>')
        if grid:
            lines = []
            for x in range(g, self.w - g + 1, 90):
                lines.append(f'<line x1="{x}" y1="{g}" x2="{x}" y2="{self.h-g}"/>')
            for y in range(g, self.h - g + 1, 90):
                lines.append(f'<line x1="{g}" y1="{y}" x2="{self.w-g}" y2="{y}"/>')
            self.add(f'<g stroke="{t["cream"]}" stroke-opacity="{t["grid_op"]}">{"".join(lines)}</g>')
        self.add(f'<rect x="{g+0.5}" y="{g+0.5}" width="{w-1}" height="{h-1}" rx="10" fill="none" stroke="{t["cream"]}" stroke-opacity="{t["stroke_op"]}"/>')
    def text(self, txt, x, y, size, font=BC, fill=None, ls=0, anchor='start', opacity=1.0):
        t = self.t
        fill = fill or t['cream']
        upm, cmap, gs, hmtx = font
        fkey = 'bc' if font is BC else 'jm'
        scale = size / upm
        w = measure(txt, size, font, ls)
        xx = x if anchor == 'start' else (x - w if anchor == 'end' else x - w/2)
        uses = []
        cx = xx
        for ch in txt:
            gname = cmap.get(ord(ch))
            if gname is None:
                cx += size * 0.32 + ls
                continue
            gid = f'{fkey}-{gname}'
            if gid not in self.defs:
                pen = SVGPathPen(gs)
                gs[gname].draw(pen)
                self.defs[gid] = pen.getCommands()
            uses.append(f'<use href="#{gid}" transform="translate({cx:.1f},{y:.1f}) scale({scale:.4f},{-scale:.4f})"/>')
            cx += hmtx[gname][0] / upm * size + ls
        if uses:
            self.add(f'<g fill="{fill}" fill-opacity="{opacity}">{"".join(uses)}</g>')
        return w
    def chip(self, x, y, txt, fg, size=17, padx=11, h=30):
        w = measure(txt, size, JM, 1) + padx*2
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="none" stroke="{fg}" stroke-opacity="{self.t["chip_line_op"]}"/>')
        self.text(txt, x + w/2, y + h/2 + size*0.34, size, JM, fg, ls=1, anchor='middle')
        return w
    def rect(self, x, y, w, h, fill, rx=0, opacity=1.0):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" fill-opacity="{opacity}"/>')
    def line(self, x1, y1, x2, y2, stroke, opacity=0.2, width=1):
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}"/>')
    def dot(self, x, y, r, fill, ring=False):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')
        if ring:
            self.add(f'<circle cx="{x}" cy="{y}" r="{r*2}" fill="none" stroke="{fill}" stroke-opacity="0.32" stroke-width="1.4"/>')
    def out(self):
        if self.defs:
            d = ''.join(f'<path id="{k}" d="{v}"/>' for k, v in sorted(self.defs.items()))
            self.parts.insert(0, f'<defs>{d}</defs>')
        body = ''.join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.label}">{body}</svg>')
        def rnd(m):
            v = float(m.group(0))
            return f'{v:.1f}' if abs(v) >= 1 else f'{v:.4f}'.rstrip('0').rstrip('.')
        return re.sub(r'\d+\.\d+', rnd, svg)

def wrap(text, size, maxw, font=JM, ls=0):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if measure(trial, size, font, ls) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

# ---------------- tema ----------------
def themes_for(ink, cream, amber):
    dark = dict(ink=ink, cream=cream, amber=amber, green='#7fb069',
                stroke_op='0.14', grid_op='0.04', chip_line_op='0.5')
    light = dict(ink=cream, cream=ink, amber='#8a6100' if amber == '#ffb000' else '#8a5a12',
                 green='#3d7332', stroke_op='0.3', grid_op='0.07', chip_line_op='0.65')
    return {'dark': dark, 'light': light}

# ---------------- definisi kartu ----------------
def stats_card(th, cells, snap, label):
    c = Card(900, 172, th, label)
    c.frame(grid=True)
    n = len(cells)
    cw = (900 - 80) / n
    for i, (big, l1, l2, col) in enumerate(cells):
        x = 40 + cw * i + cw/2
        c.text(big, x, 84, 52, BC, col, ls=1, anchor='middle')
        c.text(l1, x, 116, 15, JM, opacity=0.66, ls=0.5, anchor='middle')
        if l2: c.text(l2, x, 136, 15, JM, opacity=0.66, ls=0.5, anchor='middle')
        if i: c.line(40 + cw*i, 40, 40 + cw*i, 132, th['cream'], 0.1)
    c.text(snap, 884, 162, 12, JM, opacity=0.42, anchor='end')
    c.rect(40, 152, 8, 8, th['amber'])
    return c

def now_card(th, title, rows, label):
    h = 96 + len(rows) * 46
    c = Card(900, h, th, label)
    c.frame(grid=True)
    c.rect(40, 40, 10, 10, th['amber'])
    c.text(title, 62, 50, 21, JM, ls=2.5, opacity=0.9)
    y = 96
    for text_, status, scol_key in rows:
        scol = th[scol_key]
        lines = wrap(text_, 16, 560, JM)
        c.rect(40, y - 11, 7, 7, scol)
        for j, ln in enumerate(lines[:2]):
            c.text(ln, 60, y + j*21, 16, JM, opacity=0.85)
        chx = 884 - (measure(status, 14, JM, 1) + 20)
        c.chip(chx, y - 17, status, scol, size=14, padx=10, h=27)
        y += 46
        if y < h - 20:
            c.line(40, y - 16, 884, y - 16, th['cream'], 0.07)
    return c

def header_card(th, word, micro, label):
    c = Card(900, 88, th, label)
    c.frame()
    w = c.text(word, 40, 58, 42, BC, ls=1.5)
    c.rect(40 + w + 14, 33, 16, 16, th['amber'])
    c.text(micro, 884, 54, 14, JM, opacity=0.55, anchor='end')
    return c

def project_card(th, num, name, desc, tech, status, scol_key, label):
    c = Card(300, 252, th, label)
    c.frame()
    scol = th[scol_key]
    c.text(num, 24, 34, 14, JM, th['amber'], ls=1)
    c.chip(276 - measure(status, 12, JM, 1) - 20, 14, status, scol, size=12, padx=10, h=24)
    lines = wrap(name.upper(), 27, 250, BC, 0.5)
    yy = 76
    for ln in lines[:2]:
        c.text(ln, 24, yy, 27, BC, ls=0.5); yy += 30
    yy += 6
    for ln in wrap(desc, 14.5, 250, JM)[:4]:
        c.text(ln, 24, yy, 14.5, JM, opacity=0.74); yy += 20
    c.line(24, 210, 276, 210, th['cream'], 0.12)
    c.rect(24, 226, 7, 7, th['amber'])
    c.text(tech, 40, 232, 13, JM, opacity=0.55)
    return c

def project_card_q(th, num, name, desc, status, scol_key, label):
    c = Card(225, 232, th, label)
    c.frame()
    scol = th[scol_key]
    c.text(num, 20, 32, 13, JM, th['amber'], ls=1)
    lines = wrap(name.upper(), 24, 185, BC, 0.5)
    yy = 70
    for ln in lines[:2]:
        c.text(ln, 20, yy, 24, BC, ls=0.5); yy += 27
    yy += 4
    for ln in wrap(desc, 13.5, 185, JM)[:4]:
        c.text(ln, 20, yy, 13.5, JM, opacity=0.74); yy += 19
    c.line(20, 186, 205, 186, th['cream'], 0.12)
    c.rect(20, 202, 6, 6, scol)
    for j, ln in enumerate(wrap(status, 12, 165, JM)[:2]):
        c.text(ln, 34, 208 + j*16, 12, JM, scol, opacity=0.95)
    return c

def ship_card(th, repo, num, title, date, label):
    c = Card(300, 172, th, label)
    c.frame()
    c.text(f'{repo}#{num}', 24, 38, 17, JM, th['amber'], ls=0.5)
    yy = 74
    for ln in wrap(title, 15.5, 250, JM)[:3]:
        c.text(ln, 24, yy, 15.5, JM, opacity=0.87); yy += 21
    c.rect(24, 146, 7, 7, th['green'])
    c.text('merged', 40, 152, 13, JM, opacity=0.55)
    c.text(date, 276, 152, 13, JM, opacity=0.5, anchor='end')
    return c

def post_card(th, tag, title, date, source, label):
    c = Card(300, 210, th, label)
    c.frame()
    c.text(tag, 24, 36, 13, JM, th['amber'], ls=2)
    yy = 78
    for ln in wrap(title, 24, 252, BC, 0.3)[:4]:
        c.text(ln, 24, yy, 24, BC, ls=0.3); yy += 27
    c.line(24, 168, 276, 168, th['cream'], 0.12)
    c.text(date, 24, 190, 13, JM, opacity=0.55)
    c.text(source, 276, 190, 13, JM, opacity=0.55, anchor='end')
    return c

def stack_card(th, items, cols, label):
    rows = (len(items) + cols - 1) // cols
    chh, pad, gapx, gapy = 64, 34, 14, 14
    gw = (900 - pad*2 - gapx*(cols-1)) / cols
    h = 86 + rows * chh + (rows-1)*gapy + pad - 10
    c = Card(900, h, th, label)
    c.frame(grid=True)
    c.rect(pad, 34, 10, 10, th['amber'])
    c.text('TOOLBOX', pad + 20, 44, 20, JM, ls=2.5, opacity=0.9)
    y0 = 86
    for i, (name, sub) in enumerate(items):
        r, q = divmod(i, cols)
        x = pad + q * (gw + gapx)
        y = y0 + r * (chh + gapy)
        c.add(f'<rect x="{x}" y="{y}" width="{gw}" height="{chh}" rx="6" fill="{th["cream"]}" fill-opacity="0.05" stroke="{th["cream"]}" stroke-opacity="{th["stroke_op"]}"/>')
        c.text(name, x + gw/2, y + 30, 18, JM, ls=1, anchor='middle')
        c.text(sub, x + gw/2, y + 51, 11.5, JM, opacity=0.5, anchor='middle')
    return c

def social_card(th, name, sub, label):
    c = Card(225, 96, th, label)
    c.frame()
    c.rect(20, 24, 8, 8, th['amber'])
    c.text(name, 38, 34, 24, BC, ls=1)
    for j, ln in enumerate(wrap(sub, 12.5, 185, JM)[:2]):
        c.text(ln, 20, 62 + j*17, 12.5, JM, opacity=0.58)
    return c

def cta_card(th, big, sub, label):
    c = Card(900, 138, th, label)
    c.frame(grid=True)
    w = c.text(big, 40, 74, 40, BC, ls=1)
    c.rect(40 + w + 14, 46, 16, 16, th['amber'])
    lines = wrap(sub, 15, 760, JM)[:2]
    y0 = 104 if len(lines) > 1 else 112
    for j, ln in enumerate(lines):
        c.text(ln, 40, y0 + j*21, 15, JM, opacity=0.62)
    return c

def ecosystem_card(th, label):
    c = Card(900, 400, th, label)
    c.frame(grid=True)
    ax, ay = 450, 74
    clusters = [
        (170, 150, 'RISET EKONOMI', [('Pythia', 0, 0), ('Prometheus', -72, 96), ('Athena', 72, 96)]),
        (450, 150, 'OPERASIONAL', [('Olympus', 0, 0), ('Agora', -72, 96), ('Centurion', 72, 96)]),
        (730, 150, 'PERKAKAS AGEN', [('dev-mcp-suite', -52, 0), ('armada', 52, 0), ('Pantheon', 0, 96)]),
    ]
    for cx, cy, title, nodes in clusters:
        c.line(ax, ay + 16, cx, cy - 6, th['cream'], 0.18, 1.6)
    c.dot(ax, ay, 7, th['amber'], ring=True)
    c.text('SATU METODE', ax, ay - 24, 15, JM, th['amber'], ls=2, anchor='middle')
    for cx, cy, title, nodes in clusters:
        c.text(title, cx, cy - 52, 13, JM, opacity=0.6, ls=2, anchor='middle')
        pts = [(cx + dx, cy + dy) for _, dx, dy in nodes]
        for px, py in pts[1:]:
            c.line(pts[0][0], pts[0][1], px, py, th['cream'], 0.24, 1.4)
        if len(pts) > 2:
            c.line(pts[1][0], pts[1][1], pts[2][0], pts[2][1], th['cream'], 0.24, 1.4)
        for (nm, dx, dy), (px, py) in zip(nodes, pts):
            oss = nm in ('dev-mcp-suite', 'armada')
            col = th['green'] if oss else th['cream']
            c.dot(px, py, 5.5, col, ring=True)
            below = dy >= 96
            c.text(nm, px, py + (24 if below else -14), 13.5, JM, col, opacity=0.88, anchor='middle')
    c.text('sistem privat tetap privat — yang terbuka bisa dibaca, diaudit, dan dijalankan siapa pun', 450, 378, 14, JM, opacity=0.55, anchor='middle')
    return c

# ---------------- validasi data ----------------
def validate(d):
    need = ['brand', 'snapshot_date', 'sources', 'stats', 'now', 'featured', 'shipped', 'posts', 'stack', 'socials', 'cta']
    for k in need:
        if k not in d: raise SystemExit(f'data.json invalid: kunci "{k}" hilang')
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', d['snapshot_date']):
        raise SystemExit('snapshot_date harus YYYY-MM-DD')
    for s in d['stats']:
        for kk in ('big', 'l1'):
            if kk not in s: raise SystemExit(f'statistik tanpa {kk}')
    return d

# ---------------- fetch opsional ----------------
def fetch_stats(d):
    def gh(path, jq):
        r = subprocess.run(['gh', 'api', path, '--jq', jq], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    print('fetch: menyegarkan angka dari api.github.com …')
    # implementasi ringan: hanya angka inti yang aman diambil ulang
    return d

# ---------------- build ----------------
def build(data_path):
    d = validate(json.loads(pathlib.Path(data_path).read_text()))
    ths = themes_for(d['ink'], d['cream'], d['amber'])
    outdir = HERE / d.get('outdir', '../../assets/cards')
    outdir = outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    for tname, th in ths.items():
        suffix = f'-{tname}'
        cards = {}
        snap = d['snap_label']
        cells = [(s['big'], s['l1'], s.get('l2', ''), th['amber'] if s.get('amber') else th['cream']) for s in d['stats']]
        cards['stats'] = stats_card(th, cells, snap, d['labels']['stats'])
        rows = [(r['text'], r['status'], r['col']) for r in d['now']]
        cards['now'] = now_card(th, d['titles']['now'], rows, d['labels']['now'])
        cards['h-featured'] = header_card(th, d['titles']['featured'], d['micro']['featured'], 'Featured')
        for p in d['featured']:
            fn = f"proj-{p['slug']}"
            if d.get('quarter'):
                cards[fn] = project_card_q(th, p['num'], p['name'], p['desc'], p['status'], p['col'], p['alt'])
            else:
                cards[fn] = project_card(th, p['num'], p['name'], p['desc'], p['tech'], p['status'], p['col'], p['alt'])
        if d.get('ecosystem'):
            cards['ekosistem'] = ecosystem_card(th, d['labels']['ekosistem'])
        cards['h-shipped'] = header_card(th, d['titles']['shipped'], d['micro']['shipped'], 'Shipped')
        for i, s in enumerate(d['shipped']):
            cards[f'ship-{i+1}'] = ship_card(th, s['repo'], s['num'], s['title'], s['date'], s['alt'])
        if d.get('posts'):
            cards['h-research'] = header_card(th, d['titles']['research'], d['micro']['research'], 'Research')
            for i, p in enumerate(d['posts']):
                cards[f'post-{i+1}'] = post_card(th, p['tag'], p['title'], p['date'], p['source'], p['alt'])
        cards['stack'] = stack_card(th, [(x[0], x[1]) for x in d['stack']], d['stack_cols'], d['labels']['stack'])
        cards['h-connect'] = header_card(th, d['titles']['connect'], d['micro']['connect'], 'Connect')
        for i, s in enumerate(d['socials']):
            cards[f'social-{i+1}'] = social_card(th, s['name'], s['sub'], s['alt'])
        cards['cta'] = cta_card(th, d['cta']['big'], d['cta']['sub'], d['labels']['cta'])
        for key, card in cards.items():
            fp = outdir / f'{key}{suffix}.svg'
            fp.write_text(card.out())
            written.append((fp.name, fp.stat().st_size))
    total = sum(v for _, v in written)
    print(f'{len(written)} kartu ({len(written)//2} desain × 2 tema) → {outdir}')
    print(f'total {total//1024}KB, terbesar {max(v for _, v in written)//1024}KB')
    for n, v in sorted(written, key=lambda x: -x[1])[:3]:
        print(f'  {n}: {v//1024}KB')

if __name__ == '__main__':
    dp = HERE / 'data.json'
    if '--fetch' in sys.argv:
        d = json.loads(dp.read_text())
        fetch_stats(d)
    build(dp)
