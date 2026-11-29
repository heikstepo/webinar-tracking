#!/usr/bin/env python3
"""The proof collage: four captures and two blow-ups, at 4K.

Authored at 3840x2160 and rendered at scale 1, so a CSS pixel is an output
pixel. Every resize happens here in Pillow with Lanczos and is written at its
exact final size, so the browser never resamples anything: what is placed is
what comes out.

The captures are enlarged to a little under 2x, which is the most they take
before the board is viewed larger than the capture was taken: at 1080p, half
of this canvas, a 1.85x capture still lands at under its own pixel size, so
it is being downsampled on screen and reads sharp. At 1:1 they were pristine
and far too small to read, which is the failure that matters.

The figure that matters is also set beside each capture in our own type,
ringed on the source and joined by a line: type is sharp at any size, so the
number survives wherever the board ends up.

    ./build-proof-collage.py    writes the 4K slide
    ./render.sh slides/wide/wide-proof-collage.html 1
"""
import base64
import os
import re
from io import BytesIO

from PIL import Image, ImageFilter

os.chdir(os.path.dirname(os.path.abspath(__file__)))

W, H = 3840, 2160

# (slug, crop, scale, x, y)
SHOTS = [
    ('meta-campaigns', (0, 0, 1140, 400), 1.85, 120, 90),
    ('overview-revenue', None, 1.72, 2300, 90),
    ('stripe-revenue', None, 1.85, 120, 1200),
    # only the line that carries the number: the two header rows above it are
    # small print, and dropping them buys the line another 40% of size
    ('digest', (0, 24, 936, 67), 2.30, 120, 1750),
]

# (shot index, region in that shot's own pixels, callout x, y, parts)
# The figures are read off the captures; nothing here is computed by us.
CALLOUTS = [
    (0, (205, 334, 322, 384), 150, 890,
     {'k': 'Total spent', 'v': '$15,437.36'}),
    (1, (16, 102, 204, 184), 2330, 950,
     {'k': 'Gross revenue', 'v': '$15,300.00', 'pill': '&uarr; 100.0%',
      'sub': '$0.00 last period'}),
    (2, (18, 66, 138, 120), 2300, 1250,
     {'k': 'Gross revenue', 'v': '$34,342.00'}),
    (3, (266, 44, 404, 62), 2330, 1600,
     {'k': 'Cash collected', 'v': '$79.4K', 'sub': '$59,600 + &euro;18,000 combined'}),
]


def bitmap(slug, crop, scale):
    im = Image.open('shots/%s.png' % slug).convert('RGB')
    if crop:
        im = im.crop(crop)
    if scale != 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)),
                       Image.LANCZOS)
        # Lanczos leaves enlarged type slightly soft; a light pass puts the
        # edge back without the halo a heavy one would draw round every glyph.
        im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=45, threshold=2))
    buf = BytesIO()
    im.save(buf, 'PNG')
    return im.width, im.height, base64.b64encode(buf.getvalue()).decode()


TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Proof collage</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-proof-collage.py. A 4K board: four captures at the size their own
   pixels allow, and two blow-ups of the lines that carry the numbers.

   Nothing is rotated here. At this size a tilt costs a resample of the whole
   capture, and sharpness is the point of this one.

   Class names are prefixed pf; neither shared sheet uses them.
   ========================================================================= */
@page { size: __W__px __H__px; margin: 0; }

.slide {
  position: relative; width: __W__px; height: __H__px; padding: 0;
  background: var(--ground);
  background-image: radial-gradient(#DCE0E6 3px, transparent 3.2px);
  background-size: 60px 60px; background-position: 20px 20px;
}

.pf__s {
  position: absolute; display: block; border-radius: 22px;
  box-shadow: 0 18px 60px rgba(20, 30, 50, 0.16),
              0 4px 12px rgba(20, 30, 50, 0.10);
}
/* ---- the figure, set again in type --------------------------------------- */
.pf__c { position: absolute; }
.pf__k {
  margin: 0; font-size: 36px; font-weight: 700; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--ink-3);
}
.pf__v {
  margin: 14px 0 0; display: flex; align-items: center; gap: 24px;
  font-size: 124px; font-weight: 700; letter-spacing: -0.04em; line-height: 1;
  color: var(--ink);
}
.pf__pill {
  padding: 12px 24px; border-radius: 16px;
  background: #E7F5E3; color: #248A13;
  font-size: 38px; font-weight: 700; letter-spacing: -0.01em;
}
.pf__sub { margin: 16px 0 0; font-size: 36px; font-weight: 600; color: var(--ink-3); }
.pf__rule { width: 96px; height: 7px; border-radius: 4px; background: var(--blue);
            margin-bottom: 20px; }

.pf__w { position: absolute; inset: 0; z-index: 3; }
.pf__w svg { display: block; width: 100%; height: 100%; }
.pf__w .ring { fill: none; stroke: var(--blue); stroke-width: 5; }
.pf__w .tie { stroke: var(--blue); stroke-width: 3; opacity: 0.45;
              stroke-dasharray: 14 12; }
</style>
</head>
<body>

<!-- no-autofit: its own canvas, not a panel. -->
<section class="slide">

__SHOTS__

  <div class="pf__w">
    <svg viewBox="0 0 __W__ __H__" aria-hidden="true">
__LINKS__
    </svg>
  </div>

</section>

</body>
</html>
'''


def _check_class_collisions():
    css = open('4pi.css').read() + open('voice-quiet.css').read()
    taken = set(re.findall(r'\.([a-zA-Z][\w-]*)', css))
    mine = set(re.findall(r'^\.([a-zA-Z][\w-]*)', TPL, re.M)) - {'slide'}
    clash = sorted(mine & taken)
    if clash:
        raise SystemExit('class names already used by the shared stylesheets: '
                         + ', '.join(clash))


_check_class_collisions()

placed, tags = [], []
for slug, crop, scale, x, y in SHOTS:
    w, h, b64 = bitmap(slug, crop, scale)
    placed.append({'crop': crop, 'scale': scale, 'x': x, 'y': y, 'w': w, 'h': h})
    tags.append('  <img class="pf__s" alt="" src="data:image/png;base64,%s"\n'
                '       style="left:%gpx; top:%gpx; width:%gpx; height:%gpx">'
                % (b64, x, y, w, h))

links = []
for si, region, cx, cy, parts in CALLOUTS:
    s_ = placed[si]
    ox0, oy0 = (s_['crop'][0], s_['crop'][1]) if s_['crop'] else (0, 0)
    rx, ry, rx2, ry2 = region
    k = s_['scale']
    x = s_['x'] + (rx - ox0) * k
    y = s_['y'] + (ry - oy0) * k
    w, h = (rx2 - rx) * k, (ry2 - ry) * k
    links.append('      <rect class="ring" x="%g" y="%g" width="%g" height="%g" '
                 'rx="8"/>' % (x - 10, y - 10, w + 20, h + 20))
    links.append('      <path class="tie" d="M%g %g L %g %g"/>'
                 % (x + w / 2, y + h + 12, cx + 60, cy - 16))

    pill = ('<span class="pf__pill">%s</span>' % parts['pill']) if parts.get('pill') else ''
    sub = ('<p class="pf__sub">%s</p>' % parts['sub']) if parts.get('sub') else ''
    tags.append('  <div class="pf__c" style="left:%gpx; top:%gpx">'
                '<div class="pf__rule"></div>'
                '<p class="pf__k">%s</p>'
                '<p class="pf__v">%s%s</p>%s</div>'
                % (cx, cy, parts['k'], parts['v'], pill, sub))

out = (TPL.replace('__W__', str(W)).replace('__H__', str(H))
          .replace('__SHOTS__', '\n\n'.join(tags))
          .replace('__LINKS__', '\n'.join(links)))

path = 'slides/wide/wide-proof-collage.html'
open(path, 'w').write(out)
print('wrote %s' % path)
for (slug, crop, scale, x, y), p in zip(SHOTS, placed):
    print('  %-18s %4dx%-4d at %4d,%-4d  x%.2f' % (slug, p['w'], p['h'], x, y, scale))
