#!/usr/bin/env python3
"""The case study doc, designed. Not one word of it is changed.

Source of truth is the Google Doc's own HTML export, committed alongside its
images in shots/case-doc/. The generator parses that export, so every string
on the page comes straight out of the doc: nothing is retyped here, nothing is
added, nothing is dropped. What this file decides is only *how* each block of
the doc is drawn.

The highlight system, five roles, each a very light tint with a rule down its
left edge:

    blue     the method: how something works, the frameworks, the mechanics
    green    results and the numbers that prove them
    red      what is broken: the old way, what they struggled with
    amber    the warnings and the caveats
    violet   verbatim sample copy: the example ads and lines

Everything else is plain text, a white card, or a figure. Headings, lists and
both tables keep their place in the document.

    ./build-case-doc.py            writes pages/case-study-79400.html
    ./build-case-doc.py --list     prints the parsed blocks with their index
"""
import base64
import html
import json
import os
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from io import BytesIO

import numpy as np
from PIL import Image
from collections import Counter

os.chdir(os.path.dirname(os.path.abspath(__file__)))

SRC = 'shots/case-doc/source.html'
IMGDIR = 'shots/case-doc'
OUT = 'pages/case-study-79400.html'

COL = 720            # the text column
WIDE = 1040          # what a figure or a grid may break out to


# ---------------------------------------------------------------------------
# the export, parsed back into blocks with their inline runs
# ---------------------------------------------------------------------------
class Export(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.stack = []
        self.cur = None
        self.inbody = False
        self.feed(raw)

    def _open(self, kind, **kw):
        self.cur = dict(kind=kind, runs=[], **kw)
        self.blocks.append(self.cur)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'body':
            self.inbody = True
            return
        if not self.inbody:
            return
        if tag == 'a':
            self.stack.append(a.get('href'))
        elif tag in ('ul', 'ol'):
            self.blocks.append(dict(kind='list-open', tag=tag))
            self.cur = None
        elif tag == 'li':
            self._open('li')
        elif tag in ('h1', 'h2', 'h3', 'h4', 'p'):
            self._open(tag)
        elif tag == 'table':
            self.blocks.append(dict(kind='table-open'))
        elif tag == 'tr':
            self.blocks.append(dict(kind='tr-open'))
        elif tag in ('td', 'th'):
            self.blocks.append(dict(kind='td-open'))
        elif tag == 'img':
            run = {'img': a.get('src')}
            if self.cur is not None:
                self.cur['runs'].append(run)
            else:
                self.blocks.append(dict(kind='p', runs=[run]))
        elif tag == 'br' and self.cur is not None:
            self.cur['runs'].append({'br': True})

    def handle_endtag(self, tag):
        if tag == 'body':
            self.inbody = False
            return
        if not self.inbody:
            return
        if tag == 'a' and self.stack:
            self.stack.pop()
        elif tag in ('ul', 'ol'):
            self.blocks.append(dict(kind='list-close'))
            self.cur = None
        elif tag in ('li', 'h1', 'h2', 'h3', 'h4', 'p'):
            self.cur = None
        elif tag == 'table':
            self.blocks.append(dict(kind='table-close'))
        elif tag == 'tr':
            self.blocks.append(dict(kind='tr-close'))
        elif tag in ('td', 'th'):
            self.blocks.append(dict(kind='td-close'))
            self.cur = None

    def handle_data(self, data):
        if self.inbody and self.cur is not None and data:
            self.cur['runs'].append({'t': data,
                                     'href': self.stack[-1] if self.stack else None})


def text_of(block):
    return ''.join(r.get('t', '') for r in block.get('runs', [])).replace('\xa0', ' ').strip()


def is_image(block):
    return any('img' in r for r in block.get('runs', []))


raw = open(SRC, encoding='utf-8').read()
blocks = Export(raw).blocks

# the export is padded with empty paragraphs for spacing; the design sets its
# own rhythm, so they go
items = [b for b in blocks
         if b['kind'] in ('list-open', 'list-close', 'table-open', 'table-close',
                          'tr-open', 'tr-close', 'td-open', 'td-close')
         or text_of(b) or is_image(b)]

if '--list' in sys.argv:
    for i, b in enumerate(items):
        print('%3d %-11s %s' % (i, b['kind'],
                                ('[img] ' if is_image(b) else '') + text_of(b)[:96]))
    raise SystemExit


# ---------------------------------------------------------------------------
# inline runs -> html
# ---------------------------------------------------------------------------
def clean_href(href):
    """Google wraps every link in a redirect; the real one is in q=."""
    if not href:
        return href
    m = re.match(r'https://www\.google\.com/url\?(.*)', href)
    if m:
        q = urllib.parse.parse_qs(m.group(1)).get('q')
        if q:
            return q[0]
    return href


def inline(block, link_class=''):
    out = []
    for r in block.get('runs', []):
        if 'br' in r:
            out.append('<br>')
            continue
        if 'img' in r:
            continue
        t = html.escape(r['t']).replace('\xa0', '&nbsp;')
        if r.get('href'):
            cls = ' class="%s"' % link_class if link_class else ''
            t = '<a%s href="%s" target="_blank" rel="noopener">%s</a>' % (
                cls, html.escape(clean_href(r['href'])), t)
        out.append(t)
    return ''.join(out).strip()


def src_of(block):
    for r in block.get('runs', []):
        if 'img' in r:
            return r['img']
    return None


# ---------------------------------------------------------------------------
# figures: resized once here, so the browser never resamples
# ---------------------------------------------------------------------------
def trim(im, tol=12):
    """The captures come out of the doc with half a frame of empty board
    around them. Nothing in a capture is cropped away: the background colour
    is taken from the border, and only rows and columns that hold nothing but
    that colour are dropped, with a margin of it left behind."""
    a = np.asarray(im).astype(int)
    h, w, _ = a.shape
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = Counter(map(tuple, edge)).most_common(1)[0][0]
    m = 3                                   # a hairline at the very edge is
    d = np.abs(a - np.array(bg)).max(axis=2)[m:h - m, m:w - m]
    rows = np.where((d > tol).mean(axis=1) > 0.002)[0]
    cols = np.where((d > tol).mean(axis=0) > 0.002)[0]
    if not len(rows) or not len(cols):
        return im
    pad = round(min(w, h) * 0.022)
    box = (max(0, cols[0] + m - pad), max(0, rows[0] + m - pad),
           min(w, cols[-1] + m + pad), min(h, rows[-1] + m + pad))
    if (box[2] - box[0]) * (box[3] - box[1]) > 0.94 * w * h:
        return im
    return im.crop(box)


def bitmap(src, display_w, keep_edges=False):
    im = Image.open(os.path.join(IMGDIR, os.path.basename(src))).convert('RGB')
    if not keep_edges:
        im = trim(im)
    want = min(im.width, round(display_w * 2))
    if want != im.width:
        im = im.resize((want, round(im.height * want / im.width)), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, 'PNG', optimize=True)
    return display_w, round(display_w * im.height / im.width), \
        base64.b64encode(buf.getvalue()).decode()


def logo(src, display_w):
    """The mark is black on white in the doc; the white is turned into
    transparency so it sits on the page's ground instead of in a box."""
    im = trim(Image.open(os.path.join(IMGDIR, os.path.basename(src))).convert('RGB'))
    want = min(im.width, display_w * 3)
    im = im.resize((want, round(im.height * want / im.width)), Image.LANCZOS)
    alpha = im.convert('L').point(lambda v: 255 - v)
    out = Image.new('RGBA', im.size, (27, 29, 32, 255))
    out.putalpha(alpha)
    buf = BytesIO()
    out.save(buf, 'PNG', optimize=True)
    return display_w, round(display_w * im.height / im.width), \
        base64.b64encode(buf.getvalue()).decode()


def figure(block, display_w, cls=''):
    w, h, b64 = bitmap(src_of(block), display_w)
    return ('<figure class="cs__fig%s"><img alt="" width="%d" height="%d" '
            'src="data:image/png;base64,%s"></figure>' % (cls, w, h, b64))


# ---------------------------------------------------------------------------
# the plan: a distinctive fragment of a block, and how that block is drawn.
# Each key must match exactly one block, which is checked below.
# ---------------------------------------------------------------------------
PLAN = [
    ('So we launched a newly designed',      ('lead', 'green', 1)),
    ('course + community',                   ('note', 'red', 1)),
    ('Funnels they tried',                   ('triple', None, 6)),
    ('Meta Ads Creative Strategy for high',  ('video', None, 2)),
    ('Market Research Extraction Prompt',    ('prompts', None, 2)),
    ('Andromeda 2.0 understands',            ('note', 'blue', 1)),
    ("Meta's own example",                   ('steps-plain', None, 5)),
    ('your angles have to work together',    ('note', 'blue', 1)),
    ('Messaging = Targeting',                ('statement', None, 2)),
    ('Meta knows everything about everybody', ('note-list', 'blue', 2)),
    ('60 to 70% of people',                  ('note', 'green', 1)),
    ('you need to be careful because',       ('note', 'amber', 5)),
    ('let the copy disqualify people',       ('note', 'blue', 3)),
    ('The SRPA framework',                   ('display', None, 1)),
    ('close to launching your app',          ('note', 'violet', 2)),
    ('Their belief:',                        ('pair', None, 2)),
    ('the devs who are actually making',     ('note', 'violet', 2)),
    ('Look, my latest SaaS',                 ('note', 'violet', 1)),
    ('On the webinar, I',                    ('note', 'violet', 1)),
    ('VSL Script Structure',                 ('note', 'blue', 2)),
    ('structure.1. Offer',                   ('vsl-steps', None, 0)),
    ('SDR Calls + Texts',                    ('precall', None, 0)),
    ('1) VSL funnels are extremely',         ('closing', None, 3)),
    ('Work with us',                         ('cta', None, 1)),
]


def plan_for(i):
    t = text_of(items[i])
    if not t:
        return None
    for key, directive in PLAN:
        if key in t:
            return key, directive
    return None


# every key lands on exactly one block outside the tables (whose cells are
# drawn as a unit), or the doc moved under us
_hits = {}
_intable = False
for i, b in enumerate(items):
    if b['kind'] == 'table-open':
        _intable = True
    elif b['kind'] == 'table-close':
        _intable = False
    elif b['kind'] in ('p', 'h2', 'h3') and not _intable:
        t = text_of(b)
        for key, _ in PLAN:
            if key in t:
                _hits.setdefault(key, []).append(i)
for key, _ in PLAN:
    got = _hits.get(key, [])
    if len(got) != 1:
        raise SystemExit('plan key %r matched %d blocks: %s' % (key, len(got), got))


# ---------------------------------------------------------------------------
# the pieces
# ---------------------------------------------------------------------------
def collect_list(i):
    """One or more lists in a row, flattened into one; returns (items, next)."""
    out = []
    while i < len(items) and items[i]['kind'] == 'list-open':
        i += 1
        while items[i]['kind'] != 'list-close':
            if items[i]['kind'] == 'li':
                out.append(inline(items[i]))
            i += 1
        i += 1
    return out, i


def ul(entries, cls=''):
    return ('<ul class="cs__ul%s">' % cls
            + ''.join('<li>%s</li>' % e for e in entries) + '</ul>')


def note(kind, bodies, extra=''):
    return ('<aside class="cs__note cs__note--%s">%s%s</aside>'
            % (kind, ''.join('<p>%s</p>' % b for b in bodies), extra))


def read_table(i):
    """Returns (rows, next) where a row is a list of cells, each a list of
    paragraph html."""
    rows, i = [], i + 1
    while items[i]['kind'] != 'table-close':
        if items[i]['kind'] == 'tr-open':
            row = []
            i += 1
            while items[i]['kind'] != 'tr-close':
                if items[i]['kind'] == 'td-open':
                    cell = []
                    i += 1
                    while items[i]['kind'] != 'td-close':
                        if items[i]['kind'] == 'p' and text_of(items[i]):
                            cell.append(inline(items[i]))
                        i += 1
                    row.append(cell)
                i += 1
            rows.append(row)
        i += 1
    return rows, i + 1


SRPA = re.compile(r'^([SRPA]):\s')


def srpa_cell(txt_html):
    """"S: Situation" drawn as a letter chip and the rest of the words."""
    plain = re.sub('<[^>]+>', '', txt_html)
    m = SRPA.match(plain)
    if not m:
        return txt_html
    letter, rest = plain[:2], plain[2:]
    return ('<span class="cs__chip">%s</span><span class="cs__chipt">%s</span>'
            % (letter, html.escape(rest)))


# ---------------------------------------------------------------------------
# the walk
# ---------------------------------------------------------------------------
out = []
i = 0

# --- the masthead: the logo, the title, the two dashboards ------------------
logo_w, logo_h, logo_b64 = logo(src_of(items[0]), 168)
title = items[1]
runs = [r.get('t', '') for r in title['runs']]
head = (html.escape(runs[0])
        + '<em>' + html.escape(runs[1]) + '</em>'
        + html.escape(runs[2]).replace('\xa0', '&nbsp;')
        + '<em>' + html.escape(runs[3]) + '</em>')
out.append('''<header class="cs__hero cs__wide">
  <img class="cs__logo" alt="" width="%d" height="%d" src="data:image/png;base64,%s">
  <h1 class="cs__h1">%s</h1>
  <div class="cs__proof">%s%s</div>
</header>''' % (logo_w, logo_h, logo_b64, head,
                figure(items[2], 1000, ' cs__fig--flush'),
                figure(items[3], 1000, ' cs__fig--flush')))
i = 4

while i < len(items):
    b = items[i]
    kind = b['kind']

    # ---- structure ---------------------------------------------------------
    if kind == 'list-open':
        entries, i = collect_list(i)
        out.append(ul(entries))
        continue

    if kind == 'table-open':
        rows, i = read_table(i)
        if len(rows) == 1 and len(rows[0]) == 1:          # the full ad
            body = []
            for p in rows[0][0]:
                plain = re.sub('<[^>]+>', '', p)
                if SRPA.match(plain):
                    body.append('<p class="cs__adk">%s</p>' % srpa_cell(p))
                else:
                    body.append('<p>%s</p>' % p)
            out.append('<div class="cs__ad">%s</div>' % ''.join(body))
        else:
            head_row, rest = rows[0], rows[1:]
            thead = ''.join('<th>%s</th>' % ' '.join(c) for c in head_row)
            trs = []
            for r in rest:
                tds = ['<td class="cs__td1">%s</td>' % srpa_cell(' '.join(r[0]))]
                tds += ['<td>%s</td>' % ' '.join(c) for c in r[1:]]
                trs.append('<tr>%s</tr>' % ''.join(tds))
            out.append('<div class="cs__tablewrap cs__wide"><table class="cs__table">'
                       '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
                       % (thead, ''.join(trs)))
        continue

    if kind in ('h2', 'h3'):
        t = text_of(b)
        if not t:
            i += 1
            continue
        hit = plan_for(i)
        if hit and hit[1][0] in ('prompts', 'precall'):
            pass                                            # handled below
        elif kind == 'h2' and SRPA.match(t):
            out.append('<h2 class="cs__h2 cs__h2--srpa">%s</h2>' % srpa_cell(inline(b)))
            i += 1
            continue
        elif kind == 'h2':
            out.append('<h2 class="cs__h2">%s</h2>' % inline(b))
            i += 1
            # "What you'll learn:" is followed by three lists that are one list
            if 'learn' in t:
                entries, i = collect_list(i)
                out.append(ul(entries, ' cs__ul--tick cs__wide'))
            continue
        elif kind == 'h3':
            out.append('<h3 class="cs__h3">%s</h3>' % inline(b))
            i += 1
            continue

    if kind == 'p' and is_image(b):
        src = src_of(b)
        portrait = src.endswith(('image11.png', 'image12.png'))
        out.append(figure(b, 380 if portrait else WIDE,
                          ' cs__fig--portrait' if portrait else ' cs__wide'))
        i += 1
        continue

    # ---- the planned pieces -------------------------------------------------
    hit = plan_for(i)
    if hit:
        key, (what, hue, n) = hit

        if what in ('note', 'lead'):
            bodies = [inline(items[i + k]) for k in range(n)]
            cls = hue if what == 'note' else hue + ' cs__note--lead'
            out.append(note(cls, bodies))
            i += n
            continue

        if what == 'note-list':
            lead = inline(b)
            entries, j = collect_list(i + 1)
            out.append(note(hue, [lead], ul(entries, ' cs__ul--tight')))
            i = j
            continue

        if what == 'display':
            out.append('<p class="cs__display">%s</p>' % inline(b))
            i += 1
            continue

        if what == 'statement':
            out.append('<div class="cs__statement"><p class="cs__statement__t">%s</p>'
                       '<p class="cs__statement__s">%s</p></div>'
                       % (inline(b), inline(items[i + 1])))
            i += 2
            continue

        if what == 'pair':
            out.append('<div class="cs__pair cs__wide">'
                       '<div class="cs__pair__a">%s</div>'
                       '<div class="cs__pair__b">%s</div></div>'
                       % (inline(b), inline(items[i + 1])))
            i += 2
            continue

        if what == 'steps-plain':                            # Meta's ski example
            lead = inline(b)
            lines = ''.join('<li>%s</li>' % inline(items[i + k]) for k in range(1, n))
            out.append('<div class="cs__seq"><p class="cs__seq__k">%s</p>'
                       '<ol class="cs__seq__l">%s</ol></div>' % (lead, lines))
            i += n
            continue

        if what == 'triple':                                 # the three TLDR lists
            cards = []
            j = i
            for n_card in range(3):
                label = inline(items[j])
                entries, j = collect_list(j + 1)
                cards.append('<div class="cs__mini%s"><p class="cs__mini__k">%s</p>%s</div>'
                             % (' cs__mini--red' if n_card == 2 else '',
                                label, ul(entries, ' cs__ul--tight')))
            out.append('<div class="cs__three cs__wide">%s</div>' % ''.join(cards))
            i = j
            continue

        if what == 'video':
            out.append('<a class="cs__video cs__wide" href="%s" target="_blank" '
                       'rel="noopener">%s<span class="cs__video__t">%s</span></a>'
                       % (html.escape(clean_href(b['runs'][0]['href'])),
                          figure(items[i + 1], 600, ' cs__fig--flush'),
                          html.escape(text_of(b))))
            i += 2
            continue

        if what == 'prompts':
            cards = []
            for k in range(2):
                r = items[i + k]['runs'][0]
                cards.append('<a class="cs__doc" href="%s" target="_blank" rel="noopener">'
                             '<span class="cs__doc__i"></span><span>%s</span></a>'
                             % (html.escape(clean_href(r['href'])), html.escape(r['t'])))
            out.append('<div class="cs__docs cs__wide">%s</div>' % ''.join(cards))
            i += 2
            continue

        if what == 'closing':
            rows = ''.join('<li>%s</li>' % inline(items[i + k]) for k in range(n))
            out.append('<ol class="cs__close">%s</ol>' % rows)
            i += n
            continue

        if what == 'cta':
            out.append('<div class="cs__cta cs__wide"><p>%s</p></div>' % inline(b))
            i += 1
            continue

        if what == 'vsl-steps':
            # "“A” structure." sits in the same paragraph as the first step
            out.append('<p class="cs__p">%s</p>' % html.escape(b['runs'][0]['t']))
            cards, j = [], i
            while j < len(items) and items[j]['kind'] != 'h3':
                t = text_of(items[j])
                m = re.match(r'^(\d+\.)\s*(.+)$', t.split('structure.')[-1])
                if items[j]['kind'] == 'p' and m:
                    entries, j = collect_list(j + 1)
                    cards.append('<article class="cs__step">'
                                 '<p class="cs__step__h"><span>%s</span> %s</p>%s</article>'
                                 % (html.escape(m.group(1)), html.escape(m.group(2)),
                                    ul(entries, ' cs__ul--tight')))
                else:
                    j += 1
            out.append('<div class="cs__steps cs__wide">%s</div>' % ''.join(cards))
            i = j
            continue

        if what == 'precall':
            cards, j = [], i
            while j < len(items) and items[j]['kind'] != 'h2':
                if items[j]['kind'] == 'list-open':
                    entries, j = collect_list(j)
                    cards[-1] += ul(entries, ' cs__ul--tight')
                    continue
                t = text_of(items[j])
                if t.startswith('→'):
                    cards[-1] += '<p class="cs__sys__d">%s</p>' % inline(items[j])
                else:
                    cards.append('<p class="cs__sys__k">%s</p>' % inline(items[j]))
                j += 1
            out.append('<div class="cs__sys cs__wide">%s</div>'
                       % ''.join('<article class="cs__sysc">%s</article>' % c
                                 for c in cards))
            i = j
            continue

    # ---- a bare link on its own line ---------------------------------------
    runs = [r for r in b.get('runs', []) if 't' in r]
    if len(runs) == 1 and runs[0].get('href') and runs[0]['t'].startswith('http'):
        out.append('<a class="cs__url" href="%s" target="_blank" rel="noopener">%s</a>'
                   % (html.escape(clean_href(runs[0]['href'])), html.escape(runs[0]['t'])))
        i += 1
        continue

    # ---- plain paragraph ----------------------------------------------------
    t = inline(b)
    if t:
        cls = ' cs__p--label' if text_of(b).endswith(':') and len(text_of(b)) < 40 else ''
        out.append('<p class="cs__p%s">%s</p>' % (cls, t))
    i += 1


# ---------------------------------------------------------------------------
HTML = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Case Study: 0 to $79,400/mo VSL Call Funnel in 30 days at a 5.14x ROAS</title>
<style>
/* ============================================================================
   See build-case-doc.py. The document in the deck's style: one ground, one
   ink ramp, one accent, and a five colour highlight system, every tint light
   enough to read straight through.

     blue   method      green  result     red  what broke
     amber  warning     violet sample copy
   ========================================================================= */
:root {
  --ground: #F5F6F7;
  --surface: #FFFFFF;
  --ink: #1B1D20;
  --ink-2: #4A4F57;
  --ink-3: #868C95;
  --hairline: #E3E5E8;

  --blue: #1877F2;      --blue-tint: #EDF4FE;   --blue-deep: #1A4F93;
  --green: #42B72A;     --green-tint: #EBF7E7;  --green-deep: #246D14;
  --red: #E31D3E;       --red-tint: #FDEDF0;    --red-deep: #A42A40;
  --amber: #E09B2D;     --amber-tint: #FEF5E6;  --amber-deep: #8A5A08;
  --violet: #6E5BE0;    --violet-tint: #F2F0FD; --violet-deep: #463A96;

  --sans: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text',
          'Helvetica Neue', Helvetica, Arial, sans-serif;
}

* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--ground); color: var(--ink);
  font-family: var(--sans); -webkit-font-smoothing: antialiased;
}

.cs {
  width: min(__COL__px, 100%); margin: 0 auto; padding: 64px 0 180px;
}
.cs__wide {
  width: min(__WIDE__px, 92vw);
  position: relative; left: 50%; transform: translateX(-50%);
}

/* ---- the masthead -------------------------------------------------------- */
.cs__hero { margin-bottom: 104px; text-align: center; }
.cs__logo { display: block; margin: 0 auto 46px; height: auto; }
.cs__h1 {
  margin: 0 auto; max-width: 980px;
  font-size: 58px; font-weight: 600; letter-spacing: -0.032em; line-height: 1.07;
}
.cs__h1 em { font-style: normal; color: var(--blue); }
.cs__proof { display: grid; gap: 22px; margin-top: 52px; }

/* ---- headings ------------------------------------------------------------ */
.cs__h2 {
  margin: 104px 0 28px; padding-top: 34px; border-top: 1px solid var(--hairline);
  font-size: 38px; font-weight: 600; letter-spacing: -0.028em; line-height: 1.12;
}
.cs__h2--srpa {
  margin: 72px 0 22px; padding-top: 0; border-top: 0;
  display: flex; align-items: baseline; gap: 14px; font-size: 32px;
}
.cs__h3 {
  margin: 68px 0 22px;
  font-size: 27px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink);
}
.cs__h2 + .cs__h3 { margin-top: 36px; }

.cs__chip {
  flex: none; display: inline-flex; align-items: center; justify-content: center;
  min-width: 46px; padding: 0 11px; height: 42px; border-radius: 12px;
  background: var(--blue-tint); color: var(--blue-deep);
  font-size: 22px; font-weight: 700; letter-spacing: 0;
}
.cs__chipt { font-weight: 600; }

/* ---- text ---------------------------------------------------------------- */
.cs__p, .cs__ul li, .cs__note p {
  font-size: 19.5px; font-weight: 420; line-height: 1.66; color: var(--ink-2);
}
.cs__p { margin: 0 0 20px; }
.cs__p--label { color: var(--ink); font-weight: 600; margin-top: 34px; }
a { color: var(--blue-deep); text-decoration-color: rgba(24, 119, 242, 0.35);
    text-underline-offset: 3px; }

.cs__display {
  margin: 44px 0 30px;
  font-size: 34px; font-weight: 600; letter-spacing: -0.022em; color: var(--ink);
}

.cs__ul { margin: 6px 0 26px; padding: 0; list-style: none; }
.cs__ul li { position: relative; margin: 0 0 12px; padding-left: 26px; }
.cs__ul li::before {
  content: ""; position: absolute; left: 4px; top: 13px;
  width: 7px; height: 7px; border-radius: 50%; background: #C3C8D0;
}
.cs__ul--tight li { margin-bottom: 9px; font-size: 18px; line-height: 1.55; }
.cs__ul--tick { margin: 18px 0 0; display: grid; gap: 4px; }
.cs__ul--tick li {
  margin: 0; padding: 18px 22px 18px 58px;
  background: var(--surface); border: 1px solid var(--hairline); border-radius: 14px;
  color: var(--ink); font-weight: 500;
}
.cs__ul--tick li::before {
  left: 22px; top: 50%; width: 20px; height: 20px; margin-top: -10px;
  border-radius: 50%; background: var(--blue-tint);
}
.cs__ul--tick li::after {
  content: ""; position: absolute; left: 28px; top: 50%; margin-top: -4px;
  width: 8px; height: 4px; border-left: 2px solid var(--blue);
  border-bottom: 2px solid var(--blue); transform: rotate(-45deg);
}

/* ---- the highlight system ------------------------------------------------ */
.cs__note {
  margin: 30px 0; padding: 22px 26px 22px 28px;
  border-radius: 14px; border-left: 3px solid;
}
.cs__note p { margin: 0; }
.cs__note p + p { margin-top: 14px; }
.cs__note--blue   { background: var(--blue-tint);   border-color: var(--blue);
                    color: var(--blue-deep); }
.cs__note--green  { background: var(--green-tint);  border-color: var(--green);
                    color: var(--green-deep); }
.cs__note--red    { background: var(--red-tint);    border-color: var(--red);
                    color: var(--red-deep); }
.cs__note--amber  { background: var(--amber-tint);  border-color: var(--amber);
                    color: var(--amber-deep); }
.cs__note--violet { background: var(--violet-tint); border-color: var(--violet);
                    color: var(--violet-deep); }
.cs__note--blue p, .cs__note--green p, .cs__note--red p,
.cs__note--amber p, .cs__note--violet p { color: inherit; }
.cs__note--violet p { font-size: 19px; }
.cs__note--lead { margin: 40px 0 0; padding: 30px 34px; }
.cs__note--lead p { font-size: 24px; font-weight: 500; line-height: 1.5; }
.cs__note .cs__ul { margin: 16px 0 0; }
.cs__note .cs__ul li { color: inherit; }
.cs__note .cs__ul li::before { background: currentColor; opacity: 0.45; }

.cs__statement {
  margin: 40px 0; padding: 34px 38px; border-radius: 18px;
  background: var(--blue-tint);
}
.cs__statement__t {
  margin: 0; font-size: 38px; font-weight: 600; letter-spacing: -0.026em;
  color: var(--blue-deep);
}
.cs__statement__s {
  margin: 12px 0 0; font-size: 20px; font-weight: 450; line-height: 1.55;
  color: var(--blue-deep); opacity: 0.86;
}

/* the belief and the reframe, side by side */
.cs__pair { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin: 32px 0; }
.cs__pair > div {
  padding: 24px 26px; border-radius: 14px; border-left: 3px solid;
  font-size: 20px; font-weight: 500; line-height: 1.5;
}
.cs__pair__a { background: var(--red-tint); border-color: var(--red);
               color: var(--red-deep); }
.cs__pair__b { background: var(--blue-tint); border-color: var(--blue);
               color: var(--blue-deep); }

/* Meta's own example, as the sequence it is */
.cs__seq {
  margin: 32px 0; padding: 26px 30px; border-radius: 16px;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__seq__k { margin: 0 0 18px; font-size: 18px; font-weight: 600; color: var(--ink); }
.cs__seq__l { margin: 0; padding: 0; list-style: none; counter-reset: s; }
.cs__seq__l li {
  position: relative; counter-increment: s; padding: 0 0 0 44px;
  font-size: 19px; line-height: 1.5; color: var(--ink-2);
}
.cs__seq__l li + li { margin-top: 16px; }
.cs__seq__l li::before {
  content: counter(s); position: absolute; left: 0; top: -1px;
  width: 28px; height: 28px; border-radius: 50%;
  background: var(--ground); color: var(--ink-3);
  font-size: 14px; font-weight: 700; line-height: 28px; text-align: center;
}
.cs__seq__l li + li::after {
  content: ""; position: absolute; left: 13.5px; top: -17px; height: 16px;
  border-left: 1px dashed #CBD1D9;
}

/* the three lists in the TLDR */
.cs__three { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px;
             margin: 30px 0 34px; }
.cs__mini {
  padding: 22px 24px; border-radius: 16px;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__mini--red { background: var(--red-tint); border-color: #F6D7DD; }
.cs__mini--red .cs__mini__k { color: var(--red-deep); }
.cs__mini--red .cs__ul li { color: var(--red-deep); }
.cs__mini--red .cs__ul li::before { background: var(--red); opacity: 0.55; }
.cs__mini__k { margin: 0 0 16px; font-size: 17px; font-weight: 600; color: var(--ink); }
.cs__mini .cs__ul { margin: 0; }
.cs__mini .cs__ul li { margin-bottom: 8px; }

/* ---- figures ------------------------------------------------------------- */
.cs__fig {
  margin: 34px 0; padding: 10px; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--hairline);
  box-shadow: 0 4px 22px rgba(20, 30, 50, 0.06);
}
.cs__fig img { display: block; width: 100%; height: auto; border-radius: 10px; }
.cs__fig--flush { margin: 0; }
.cs__fig--portrait { width: 400px; margin: 30px auto 40px; }

/* ---- the links out ------------------------------------------------------- */
.cs__url {
  display: block; margin: 26px 0; padding: 16px 20px; border-radius: 12px;
  background: var(--surface); border: 1px solid var(--hairline);
  font-size: 15px; line-height: 1.45; word-break: break-all;
  text-decoration: none; color: var(--blue-deep);
}
.cs__url:hover { border-color: #C9D8EE; }

.cs__video {
  display: block; margin: 34px 0; padding: 10px 10px 0; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--hairline);
  box-shadow: 0 4px 22px rgba(20, 30, 50, 0.06);
  text-decoration: none; max-width: 620px; margin-left: auto; margin-right: auto;
}
.cs__video .cs__fig { border: 0; box-shadow: none; padding: 0; }
.cs__video__t {
  display: block; padding: 18px 12px 20px;
  font-size: 18px; font-weight: 600; letter-spacing: -0.01em; color: var(--ink);
}

.cs__docs { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin: 30px 0; }
.cs__doc {
  display: flex; align-items: center; gap: 16px;
  padding: 20px 24px; border-radius: 16px; text-decoration: none;
  background: var(--surface); border: 1px solid var(--hairline);
  font-size: 18px; font-weight: 600; letter-spacing: -0.012em; color: var(--ink);
}
.cs__doc:hover { border-color: #C9D8EE; }
.cs__doc__i {
  flex: none; width: 34px; height: 42px; border-radius: 6px;
  background: var(--blue-tint); border: 1px solid #CFE0FB; position: relative;
}
.cs__doc__i::before, .cs__doc__i::after {
  content: ""; position: absolute; left: 8px; height: 2px; border-radius: 1px;
  background: #9CC2F5;
}
.cs__doc__i::before { top: 13px; width: 18px; }
.cs__doc__i::after  { top: 21px; width: 12px; }

/* ---- the tables ---------------------------------------------------------- */
.cs__tablewrap {
  margin: 34px 0; border-radius: 18px; overflow: hidden;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__table { width: 100%; border-collapse: collapse; }
.cs__table th {
  padding: 16px 24px; text-align: left; background: #FAFBFC;
  border-bottom: 1px solid var(--hairline);
  font-size: 14px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
  color: var(--ink-3);
}
.cs__table td {
  padding: 18px 24px; border-bottom: 1px solid var(--hairline);
  font-size: 18px; line-height: 1.45; color: var(--ink-2); vertical-align: middle;
}
.cs__table tr:last-child td { border-bottom: 0; }
.cs__td1 { white-space: nowrap; }
.cs__td1 .cs__chip { min-width: 38px; height: 34px; font-size: 17px; margin-right: 12px;
                     vertical-align: middle; }
.cs__td1 .cs__chipt { color: var(--ink); font-weight: 600; vertical-align: middle; }

/* the full ad */
.cs__ad {
  margin: 30px 0 10px; padding: 34px 38px; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--hairline);
  box-shadow: 0 4px 22px rgba(20, 30, 50, 0.06);
}
.cs__ad p { margin: 0 0 16px; font-size: 19px; line-height: 1.6; color: var(--ink-2); }
.cs__ad p:last-child { margin-bottom: 0; }
.cs__adk {
  display: flex; align-items: center; gap: 12px;
  margin: 34px 0 18px !important;
  padding-top: 22px; border-top: 1px solid var(--hairline);
}
.cs__ad > .cs__adk:first-child { margin-top: 0 !important; padding-top: 0; border-top: 0; }
.cs__adk .cs__chip { min-width: 38px; height: 34px; font-size: 17px; }
.cs__adk .cs__chipt { color: var(--ink); font-weight: 600; font-size: 18px; }

/* ---- the VSL script ------------------------------------------------------ */
.cs__steps {
  display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin: 30px 0 40px;
}
.cs__step {
  padding: 24px 26px 20px; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__step__h {
  margin: 0 0 16px; font-size: 21px; font-weight: 600; letter-spacing: -0.016em;
  color: var(--ink);
}
.cs__step__h span { color: var(--blue); margin-right: 4px; }
.cs__step .cs__ul { margin: 0; }
.cs__step .cs__ul li:last-child { margin-bottom: 0; }

/* ---- the pre-call systems ------------------------------------------------ */
.cs__sys { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin: 30px 0; }
.cs__sysc {
  padding: 24px 26px; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__sys__k {
  margin: 0; font-size: 21px; font-weight: 600; letter-spacing: -0.016em; color: var(--ink);
}
.cs__sys__d { margin: 12px 0 0; font-size: 18px; line-height: 1.55; color: var(--ink-2); }
.cs__sysc .cs__ul { margin: 14px 0 0; }
.cs__sysc .cs__ul li:last-child { margin-bottom: 0; }

/* ---- the close ----------------------------------------------------------- */
.cs__close { margin: 26px 0 0; padding: 0; list-style: none; display: grid; gap: 12px; }
.cs__close li {
  padding: 22px 26px; border-radius: 14px; border-left: 3px solid var(--red);
  background: var(--red-tint); color: var(--red-deep);
  font-size: 20px; font-weight: 500; line-height: 1.5;
}
.cs__close li:last-child {
  border-color: var(--green); background: var(--green-tint); color: var(--green-deep);
}

.cs__cta {
  margin-top: 64px; padding: 40px; border-radius: 20px; text-align: center;
  background: var(--surface); border: 1px solid var(--hairline);
}
.cs__cta p { margin: 0; font-size: 23px; font-weight: 600; letter-spacing: -0.016em;
             color: var(--ink); }

/* ---- narrow -------------------------------------------------------------- */
@media (max-width: 1120px) {
  .cs { padding: 40px 20px 110px; }
  .cs__wide { width: 100%; left: 0; transform: none; }
  .cs__h1 { font-size: 36px; }
  .cs__h2 { font-size: 28px; margin-top: 72px; }
  .cs__statement__t { font-size: 28px; }
  .cs__three, .cs__steps, .cs__sys, .cs__docs, .cs__pair { grid-template-columns: 1fr; }
}
</style>
</head>
<body>

<main class="cs">

__BODY__

</main>

</body>
</html>
'''

os.makedirs('pages', exist_ok=True)
page = (HTML.replace('__COL__', str(COL)).replace('__WIDE__', str(WIDE))
            .replace('__BODY__', '\n\n'.join(out)))
open(OUT, 'w').write(page)
print('wrote %s  (%.1f MB)' % (OUT, len(page) / 1e6))
