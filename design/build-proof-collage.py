#!/usr/bin/env python3
"""The proof collage, two boards: each capture with the figure blown up.

Two pages rather than one, so a capture gets half a 4K frame instead of a
quarter and is still readable when the board is shown small.

Each capture carries a blow-up of the cell that holds the number, ringed on
the source and tied to the inset. A blow-up of 13px dashboard type is soft by
nature; it is enlarged with Lanczos and given one light unsharp pass, which
is as far as it can be taken before the glyphs grow halos.

Everything is resized here in Pillow and placed at its exact pixel size, so
the browser never resamples anything.

    ./build-proof-collage.py
    ./render.sh slides/wide/wide-proof-collage-1.html 1
    ./render.sh slides/wide/wide-proof-collage-2.html 1
"""
import base64
import os
import re
from io import BytesIO

from PIL import Image, ImageFilter

os.chdir(os.path.dirname(os.path.abspath(__file__)))

W, H = 3840, 2160

# Two boards. Each item: the capture, then the region of it to blow up.
#   shot: (slug, crop, scale, x, y)
#   zoom: (region in the capture's own pixels, scale, x, y)
PAGES = [
    [
        {'shot': ('meta-campaigns', (0, 0, 1140, 400), 2.20, 130, 230),
         'zoom': ((210, 330, 320, 386), 5.0, 2790, 500)},
        {'shot': ('digest', (0, 24, 936, 67), 2.75, 130, 1620),
         'zoom': ((272, 42, 400, 64), 5.0, 2790, 1470)},
    ],
    [
        {'shot': ('stripe-revenue', None, 2.40, 130, 260),
         'zoom': ((12, 60, 144, 126), 5.0, 3010, 420)},
        {'shot': ('overview-revenue', None, 2.00, 130, 1080),
         'zoom': ((10, 96, 212, 190), 4.4, 1900, 1300)},
    ],
]


def bitmap(slug, crop, scale, sharpen=False):
    im = Image.open('shots/%s.png' % slug).convert('RGB')
    if crop:
        im = im.crop(crop)
    if scale != 1:
        im = im.resize((round(im.width * scale), round(im.height * scale)),
                       Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(
            radius=1.4 if sharpen else 1.1,
            percent=80 if sharpen else 45, threshold=2))
    buf = BytesIO()
    im.save(buf, 'PNG')
    return im.width, im.height, base64.b64encode(buf.getvalue()).decode()


TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Proof collage __N__</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-proof-collage.py. Two captures to a board, each with the cell
   that holds its number blown up beside it, ringed on the source and tied to
   the inset.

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
/* the blow-up is a detail of the capture, not a second capture: the accent
   edge is what says so */
.pf__s--zoom {
  border-radius: 16px; outline: 6px solid var(--blue); outline-offset: 0;
  box-shadow: 0 22px 70px rgba(20, 30, 50, 0.22);
}

.pf__w { position: absolute; inset: 0; z-index: 3; }
.pf__w svg { display: block; width: 100%; height: 100%; }
.pf__w .ring { fill: none; stroke: var(--blue); stroke-width: 6; }
.pf__w .tie { stroke: var(--blue); stroke-width: 4; opacity: 0.5;
              stroke-dasharray: 16 14; }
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


def img(cls, x, y, w, h, b64):
    return ('  <img class="pf__s%s" alt="" src="data:image/png;base64,%s"\n'
            '       style="left:%gpx; top:%gpx; width:%gpx; height:%gpx">'
            % (cls, b64, x, y, w, h))


for n, page in enumerate(PAGES, 1):
    tags, links = [], []
    for item in page:
        slug, crop, scale, sx, sy = item['shot']
        region, zscale, zx, zy = item['zoom']

        w, h, b64 = bitmap(slug, crop, scale)
        tags.append(img('', sx, sy, w, h, b64))

        # the blow-up is cut from the source pixels, not from the enlarged
        # copy, so it is one resample rather than two
        rx, ry, rx2, ry2 = region
        ox0, oy0 = (crop[0], crop[1]) if crop else (0, 0)
        zw, zh, zb64 = bitmap(slug, (rx + ox0 * 0, ry + oy0 * 0, rx2, ry2)
                              if not crop else
                              (rx, ry, rx2, ry2), zscale, sharpen=True)
        tags.append(img(' pf__s--zoom', zx, zy, zw, zh, zb64))

        # where that region sits on the placed capture
        gx = sx + (rx - ox0) * scale
        gy = sy + (ry - oy0) * scale
        gw, gh = (rx2 - rx) * scale, (ry2 - ry) * scale
        links.append('      <rect class="ring" x="%g" y="%g" width="%g" '
                     'height="%g" rx="10"/>' % (gx - 8, gy - 8, gw + 16, gh + 16))
        links.append('      <path class="tie" d="M%g %g L %g %g"/>'
                     % (gx + gw + 10, gy, zx, zy))
        links.append('      <path class="tie" d="M%g %g L %g %g"/>'
                     % (gx + gw + 10, gy + gh, zx, zy + zh))

        print('  %-18s %4dx%-4d x%.2f   zoom %4dx%-4d x%.1f'
              % (slug, w, h, scale, zw, zh, zscale))

    out = (TPL.replace('__W__', str(W)).replace('__H__', str(H))
              .replace('__N__', str(n))
              .replace('__SHOTS__', '\n\n'.join(tags))
              .replace('__LINKS__', '\n'.join(links)))
    path = 'slides/wide/wide-proof-collage-%d.html' % n
    open(path, 'w').write(out)
    print('wrote %s' % path)
