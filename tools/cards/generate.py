#!/usr/bin/env python3
"""
generate.py — kartu README data-driven untuk verrysimatupang99/verrysimatupang99.

Token diambil dari CSS asli https://verrysimatupang.dev:
  bg #0d0d10 · card #141418 · border #26262b · text #f6f2e9 · muted #d8d6cf
  aksen lime #cdf564 · display Barlow Condensed 700 · body Inter
  sudut tajam untuk tombol, radius 10px untuk kartu

Kanvas 820px: di desktop tampil 1:1 (tanpa upscale), di ponsel ~350px menyusut
ke 0.43 sehingga teks utama (>=22px) tetap terbaca.

Cara pakai:
  python3 generate.py            # render semua kartu dark+light ke ../../assets/cards/
Data: data.json — angka tidak pernah dikarang; snapshot_date + sources wajib.
Output SVG: teks sebagai vector path (dedup glyph via defs/use), gutter transparan ter-bake.
"""
import json, re, sys, pathlib
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = pathlib.Path(__file__).parent
FD = HERE / 'fonts'
W = 820  # lebar kanvas

def _load(name):
    f = TTFont(str(FD / name))
    return f['head'].unitsPerEm, f.getBestCmap(), f.getGlyphSet(), f['hmtx']

FONTS = {
    'bc': _load('barlow-condensed-700.woff2'),
    'i5': _load('inter-500.woff2'),
    'i7': _load('inter-700.woff2'),
    'jm': _load('jetbrains-mono-400.woff2'),
}

def measure(text, size, font, ls=0):
    upm, cmap, gs, hmtx = font
    w = 0.0
    for ch in text:
        g = cmap.get(ord(ch))
        w += (hmtx[g][0] / upm * size if g else size * 0.34) + ls
    return max(0.0, w - ls)

def fit_size(text, size, maxw, font, ls=0, min_size=11):
    while size > min_size and measure(text, size, font, ls) > maxw:
        size -= 0.5
    return size

def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

def wrap(text, size, maxw, font, ls=0):
    words, lines, cur = text.split(), [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if measure(trial, size, font, ls) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def hexmix(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#')
    ca = [int(a[i:i+2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i+2], 16) for i in (0, 2, 4)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(ca, cb))

class Card:
    G = 8
    def __init__(self, w, h, th, label, radius=10):
        self.w, self.h, self.t, self.radius = w, h, th, radius
        self.label = esc(label)
        self.parts, self.defs = [], {}
        self.seq = 0
    def add(self, s): self.parts.append(s)
    def uid(self, p):
        self.seq += 1
        return f'{p}{self.seq}'
    def frame(self, fill=None, border=True, bg=None):
        t, g, r = self.t, self.G, self.radius
        w, h = self.w - g * 2, self.h - g * 2
        if bg:
            self.add(f'<rect x="{g}" y="{g}" width="{w}" height="{h}" rx="{r}" fill="{bg}"/>')
        if fill:
            self.add(f'<rect x="{g}" y="{g}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
        if border:
            self.add(f'<rect x="{g+0.5}" y="{g+0.5}" width="{w-1}" height="{h-1}" rx="{r}" fill="none" stroke="{t["border"]}" stroke-width="1"/>')
    def open_clip(self, x, y, w, h, rx=0):
        cid = self.uid('clip')
        self.defs[cid] = f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/></clipPath>'
        self.add(f'<g clip-path="url(#{cid})">')
    def close_clip(self): self.add('</g>')
    def text(self, txt, x, y, size, font='i5', fill=None, ls=0, anchor='start', opacity=1.0):
        fill = fill or self.t['text']
        f = FONTS[font]
        upm, cmap, gs, hmtx = f
        scale = size / upm
        w = measure(txt, size, f, ls)
        xx = x if anchor == 'start' else (x - w if anchor == 'end' else x - w / 2)
        uses, cx, missing = [], xx, []
        for ch in txt:
            gname = cmap.get(ord(ch))
            if gname is None:
                missing.append(ch); cx += size * 0.34 + ls
                continue
            gid = f'{font}-{gname}'
            if gid not in self.defs:
                pen = SVGPathPen(gs)
                gs[gname].draw(pen)
                self.defs[gid] = pen.getCommands()
            uses.append(f'<use href="#{gid}" transform="translate({cx:.1f},{y:.1f}) scale({scale:.4f},{-scale:.4f})"/>')
            cx += hmtx[gname][0] / upm * size + ls
        if missing:
            raise SystemExit(f'glyph hilang di font {font}: {"".join(missing)!r} pada {txt!r}')
        if uses:
            self.add(f'<g fill="{fill}" fill-opacity="{opacity}">{"".join(uses)}</g>')
        return w
    def rect(self, x, y, w, h, fill, rx=0, opacity=1.0, stroke=None, sop=1.0):
        extra = f' stroke="{stroke}" stroke-opacity="{sop}" stroke-width="1"' if stroke else ''
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" fill-opacity="{opacity}"{extra}/>')
    def line(self, x1, y1, x2, y2, stroke, opacity=0.2, width=1):
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}"/>')
    def circle(self, cx, cy, r, stroke=None, opacity=1.0, width=1, fill='none'):
        if stroke:
            self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{stroke}" stroke-opacity="{opacity}" stroke-width="{width}"/>')
        else:
            self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" fill-opacity="{opacity}"/>')
    def arcs(self, cx, cy, radii, color, opacity=0.3, width=1.4):
        for r in radii:
            self.circle(cx, cy, r, stroke=color, opacity=opacity, width=width)
    def arrow(self, x, y, s, color, opacity=1.0):
        self.add(f'<path d="M{x} {y}h{s}M{x+s*0.58} {y-s*0.36}L{x+s} {y}L{x+s*0.58} {y+s*0.36}" fill="none" stroke="{color}" stroke-opacity="{opacity}" stroke-width="{max(1.6,s*0.11)}" stroke-linecap="square"/>')
    def out(self):
        if self.defs:
            d = ''.join(v if k.startswith(('clip', 'grad')) else f'<path id="{k}" d="{v}"/>' for k, v in self.defs.items())
            self.parts.insert(0, f'<defs>{d}</defs>')
        body = ''.join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.label}">{body}</svg>')
        def rnd(m):
            v = float(m.group(0))
            return f'{v:.1f}' if abs(v) >= 1 else f'{v:.4f}'.rstrip('0').rstrip('.')
        return re.sub(r'\d+\.\d+', rnd, svg)

# ---------------- tema: gelap = CSS situs, terang = turunan kertas krem ----------------
DARK = dict(
    bg='#0d0d10', card='#141418', cell='#191920', border='#26262b', divider='#404044',
    text='#f6f2e9', muted='#d8d6cf', faint='#9a9aa2', accent='#cdf564',
)
def light_theme():
    return dict(
        bg='#f7f4ec', card='#fffdf7', cell='#f4f0e4', border='#e0dac9', divider='#c9c2ae',
        text='#141418', muted='#33333a', faint='#6a6a72', accent='#48670b',
    )

def proj_accent(hex_accent, dark):
    return hex_accent if dark else hexmix(hex_accent, '#000000', 0.45)

# ---------------- kartu ----------------
def hero_card(th, dark, d):
    lede = wrap(d['lede'], 22, 500, FONTS['i5'])[:3]
    h = 300 + len(lede) * 27 + 46
    c = Card(W, h, th, d['labels']['hero'])
    c.frame(fill=th['card'])
    pad = 44
    c.open_clip(8, 8, W - 16, h - 16, 10)
    c.arcs(716, 152, [62, 108, 154, 200], th['accent'], 0.26, 1.6)
    c.arcs(716, 152, [26], th['accent'], 0.65, 2.6)
    c.close_clip()
    c.text(d['kicker'], pad, 66, 23, 'i5', th['accent'], ls=0.2)
    c.text('VERRY', pad, 166, 100, 'bc', th['text'], ls=1)
    c.text('SIMATUPANG', pad, 256, 100, 'bc', th['accent'], ls=1)
    for j, ln in enumerate(lede):
        c.text(ln, pad, 294 + j * 27, 22, 'i5', th['muted'], opacity=0.95)
    base = 294 + len(lede) * 27
    c.line(pad, base + 8, 420, base + 8, th['divider'], 0.8)
    c.text('verrysimatupang.dev', pad, base + 32, 17, 'jm', th['faint'], ls=0.3)
    c.text(d['snap_label'], W - pad, base + 32, 17, 'jm', th['faint'], ls=0.3, anchor='end')
    return c

def stats_card(th, cells, snap, label):
    c = Card(W, 210, th, label)
    c.frame(fill=th['card'])
    n = len(cells)
    cw = (W - 2 * 36) / n
    for i, (big, l1, l2, is_acc) in enumerate(cells):
        x = 36 + cw * i + cw / 2
        col = th['accent'] if is_acc else th['text']
        c.text(big, x, 100, 62, 'bc', col, ls=1, anchor='middle')
        s1 = fit_size(l1, 18, cw - 12, FONTS['i5'])
        c.text(l1, x, 134, s1, 'i5', th['muted'], anchor='middle', opacity=0.95)
        if l2:
            s2 = fit_size(l2, 15, cw - 10, FONTS['jm'])
            c.text(l2, x, 156, s2, 'jm', th['faint'], anchor='middle')
        if i: c.line(36 + cw * i, 42, 36 + cw * i, 126, th['divider'], 0.55)
    c.line(36, 172, W - 36, 172, th['divider'], 0.5)
    c.rect(36, 182, 8, 8, th['accent'])
    c.text(snap, W - 36, 192, 15, 'jm', th['faint'], ls=0.2, anchor='end')
    return c

def section_head(th, title, micro, label):
    tw = measure(title, 40, FONTS['i7'], -0.6)
    mw = measure(micro, 17, FONTS['i5']) if micro else 0
    stacked = bool(micro) and (36 + tw + 24 + mw > W - 36)
    h = 120 if stacked else 96
    c = Card(W, h, th, label, radius=0)
    c.line(8, 22, W - 8, 22, th['divider'], 0.75)
    c.text(title, 36, 70, 40, 'i7', th['text'], ls=-0.6)
    if micro:
        if stacked:
            c.text(micro, 36, 99, 17, 'i5', th['faint'])
        else:
            c.text(micro, W - 36, 66, 17, 'i5', th['faint'], anchor='end')
    return c

def now_card(th, title, tag, rows, label):
    laid = []
    for item in rows:
        laid.append((item, wrap(item['text'], 21, 520, FONTS['i5'])[:3]))
    body = sum(max(46, len(ls) * 25 + 14) + 16 for _, ls in laid)
    h = 112 + body
    c = Card(W, h, th, label)
    c.frame(fill=th['card'])
    c.text(title, 36, 62, 34, 'i7', th['text'], ls=-0.4)
    c.text(tag, W - 36, 58, 16, 'jm', th['faint'], ls=0.3, anchor='end')
    c.line(36, 86, W - 36, 86, th['divider'], 0.6)
    y = 122
    for i, (item, lines) in enumerate(laid):
        scol = th['accent'] if item['col'] == 'green' else th['text']
        c.rect(36, y - 12, 8, 8, scol)
        for j, ln in enumerate(lines):
            c.text(ln, 56, y + j * 25, 21, 'i5', th['text'], opacity=0.94)
        c.text(item['status'], W - 36, y, 16, 'jm', scol, ls=0.5, anchor='end', opacity=0.92)
        y += len(lines) * 25 + 20
        if i < len(laid) - 1:
            c.line(36, y - 14, W - 36, y - 14, th['divider'], 0.3)
            y += 14
    return c

def ledger_row(th, dark, p, label):
    """Baris ledger proyek: satu proyek satu baris, mengikuti pola kartu .work-card situs."""
    x = 150
    desc_lines = wrap(p['desc'], 19, W - x - 40, FONTS['i5'])[:2]
    tech_y = 88 + (len(desc_lines) - 1) * 26 + 32
    h = tech_y + 30
    c = Card(W, h, th, label)
    c.frame(fill=th['card'])
    acc = proj_accent(p['accent'], dark)
    inner_w = W - 16
    # banner tipis di kiri: gradien gelap -> aksen seperti .work-banner
    gid = c.uid('grad')
    top = hexmix(th['card'], acc, 0.20 if dark else 0.26)
    bot = hexmix(th['card'], acc, 0.46 if dark else 0.58)
    c.defs[gid] = (f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">'
                   f'<stop offset="0" stop-color="{th["card"]}"/><stop offset="1" stop-color="{top}"/></linearGradient>')
    c.open_clip(8, 8, 118, h - 16, 10)
    c.rect(8, 8, 118, h - 16, f'url(#{gid})')
    c.arcs(46, 108, [22, 38, 54], acc, 0.45, 1.4)
    c.close_clip()
    c.rect(8.5, 8.5, inner_w - 1, h - 17, 'none', rx=10, stroke=th['border'])
    c.text(p['num'], 26, 68, 46, 'bc', acc, ls=0.5)
    name_size = fit_size(p['name'].upper(), 26, W - x - 150, FONTS['i7'], 0.4)
    c.text(p['name'].upper(), x, 56, name_size, 'i7', th['text'], ls=0.4)
    for j, ln in enumerate(desc_lines):
        c.text(ln, x, 88 + j * 26, 19, 'i5', th['muted'], opacity=0.94)
    c.text(p['tech'], x, tech_y, 16, 'jm', th['faint'], ls=0.1)
    # status di kanan
    st = status_line(p['status'])
    is_oss = p['status'].startswith(('OPEN', 'LIVE'))
    c.text(st, W - 36, 56, 17, 'i5', acc, ls=0.1, anchor='end')
    if is_oss:
        tw = measure(st, 17, FONTS['i5'], 0.1)
        c.arrow(W - 36 - tw - 30, 50, 15, acc, 0.95)
    return c

def status_line(status):
    s = status.upper()
    if s.startswith('OPEN'): return 'Open source'
    if s.startswith('LIVE'): return 'Live'
    if s.startswith('LOCKDOWN'): return 'Teaser only'
    if s.startswith('PRIVATE'): return 'Private project'
    return status.title()

def ship_card(th, repo, num, title, date, label):
    c = Card(402, 190, th, label)
    c.frame(fill=th['card'])
    c.text(f'{repo} #{num}', 24, 44, 19, 'jm', th['accent'], ls=0.2)
    yy = 82
    for ln in wrap(title, 21, 354, FONTS['i5'])[:3]:
        c.text(ln, 24, yy, 21, 'i5', th['text'], opacity=0.95); yy += 26
    c.line(24, 150, 378, 150, th['divider'], 0.5)
    c.rect(24, 164, 7, 7, th['accent'])
    c.text('merged', 38, 171, 17, 'i5', th['faint'])
    c.text(date, 378, 171, 16, 'jm', th['faint'], anchor='end')
    return c

def stack_card(th, title, items, cols, label):
    rows = (len(items) + cols - 1) // cols
    chh, pad, gap, top = 78, 36, 10, 100
    gw = (W - pad * 2 - gap * (cols - 1)) / cols
    h = top + rows * chh + (rows - 1) * gap + 30
    c = Card(W, h, th, label)
    c.frame(fill=th['card'])
    c.text(title, pad, 60, 34, 'i7', th['text'], ls=-0.4)
    c.line(pad, 80, W - pad, 80, th['divider'], 0.6)
    for i, (name, sub) in enumerate(items):
        r, q = divmod(i, cols)
        x = pad + q * (gw + gap)
        y = top + r * (chh + gap)
        c.rect(x, y, gw, chh, th['cell'], rx=10, stroke=th['border'])
        ns = fit_size(name, 21, gw - 16, FONTS['i7'])
        c.text(name, x + gw / 2, y + 34, ns, 'i7', th['text'], anchor='middle')
        c.text(sub, x + gw / 2, y + 58, 15, 'jm', th['faint'], anchor='middle')
    return c

def social_card(th, name, sub, label):
    c = Card(402, 120, th, label)
    c.frame(fill=th['card'])
    c.rect(24, 30, 9, 9, th['accent'])
    c.text(name, 44, 42, 24, 'i7', th['text'], ls=0.6)
    ssize = fit_size(sub, 19, 354, FONTS['i5'])
    for j, ln in enumerate(wrap(sub, ssize, 354, FONTS['i5'])[:2]):
        c.text(ln, 24, 78 + j * 23, ssize, 'i5', th['muted'], opacity=0.92)
    return c

def cta_card(th, big, sub, label, link):
    lines = wrap(sub, 21, 740, FONTS['i5'])[:3]
    h = 96 + len(lines) * 27 + 82
    c = Card(W, h, th, label)
    c.frame(fill=th['card'])
    c.text(big, 40, 78, 46, 'bc', th['accent'], ls=1)
    y0 = 118
    for j, ln in enumerate(lines):
        c.text(ln, 40, y0 + j * 27, 21, 'i5', th['muted'], opacity=0.93)
    dy = y0 + len(lines) * 27 + 8
    c.line(40, dy, W - 40, dy, th['divider'], 0.45)
    c.text(link, W - 40, dy + 34, 18, 'i5', th['accent'], ls=0.1, anchor='end')
    tw = measure(link, 18, FONTS['i5'], 0.1)
    c.arrow(W - 40 - tw - 30, dy + 28, 15, th['accent'], 0.95)
    return c

# ---------------- validasi + build ----------------
def validate(d):
    need = ['snapshot_date', 'sources', 'stats', 'now', 'featured', 'shipped', 'stack', 'socials', 'cta', 'labels', 'titles']
    for k in need:
        if k not in d: raise SystemExit(f'data.json invalid: kunci "{k}" hilang')
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', d['snapshot_date']):
        raise SystemExit('snapshot_date harus YYYY-MM-DD')
    return d

def build(data_path):
    d = validate(json.loads(pathlib.Path(data_path).read_text()))
    outdir = (HERE / d.get('outdir', '../../assets/cards')).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    written = []
    for tname, th, dark in (('dark', DARK, True), ('light', light_theme(), False)):
        cards = {}
        cards['hero'] = hero_card(th, dark, d)
        cells = [(s['big'], s['l1'], s.get('l2', ''), s.get('accent', False)) for s in d['stats']]
        cards['stats'] = stats_card(th, cells, d['snap_label'], d['labels']['stats'])
        cards['now'] = now_card(th, d['titles']['now'], d['micro']['now'], d['now'], d['labels']['now'])
        cards['h-featured'] = section_head(th, d['titles']['featured'], d['micro']['featured'], d['labels']['featured'])
        for p in d['featured']:
            cards[f"proj-{p['slug']}"] = ledger_row(th, dark, p, p['alt'])
        cards['h-shipped'] = section_head(th, d['titles']['shipped'], d['micro']['shipped'], d['labels']['shipped'])
        for i, s in enumerate(d['shipped']):
            cards[f'ship-{i+1}'] = ship_card(th, s['repo'], s['num'], s['title'], s['date'], s['alt'])
        cards['stack'] = stack_card(th, d['titles']['stack'], [(x[0], x[1]) for x in d['stack']], d['stack_cols'], d['labels']['stack'])
        cards['h-connect'] = section_head(th, d['titles']['connect'], d['micro']['connect'], d['labels']['connect'])
        for i, s in enumerate(d['socials']):
            cards[f'social-{i+1}'] = social_card(th, s['name'], s['sub'], s['alt'])
        cards['cta'] = cta_card(th, d['cta']['big'], d['cta']['sub'], d['labels']['cta'], d['cta']['link'])
        for key, card in cards.items():
            fp = outdir / f'{key}-{tname}.svg'
            fp.write_text(card.out())
            written.append((fp.name, fp.stat().st_size))
    total = sum(v for _, v in written)
    print(f'{len(written)} kartu ({len(written)//2} desain × 2 tema) → {outdir}')
    print(f'total {total//1024}KB, terbesar {max(v for _, v in written)//1024}KB')

if __name__ == '__main__':
    build(HERE / 'data.json')
