#!/usr/bin/env python3
"""The proof collage: four screenshots pinned on one board.

For the case study video. The shots are inlined as base64 so the slide stays
self contained, kept at close to their own pixel size so the figures in them
survive, and set at a degree or so off square: a screenshot laid dead straight
on a slide reads as a slide element, and these should read as evidence.

The dark captures are left dark. Matching them to the ground would mean
repainting someone's dashboard, and the contrast is what makes the board look
like four different places rather than one made-up one.

    ./build-proof-collage.py    writes the 16:9 slide
"""
import base64
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

W, H = 1920, 1080

# (file, x, y, width, rotation, crop) in placement order; height follows the
# source. The Meta table carries 800px of empty grid to the right of its last
# column, which is cropped off rather than laid out around.
SHOTS = [
    ('meta-campaigns',     96, 170, 1010, -0.5, (0, 0, 1140, 400)),
    ('stripe-revenue',     96, 556, 1010,  0.9, None),
    ('digest',             96, 814, 1010,  0.5, None),
    ('overview-revenue', 1140, 310,  700, -1.1, None),
]


def shot(slug, x, y, w, rot, crop):
    from io import BytesIO
    from PIL import Image
    im = Image.open('shots/%s.png' % slug)
    if crop:
        im = im.crop(crop)
    iw, ih = im.size
    h = round(w * ih / iw)
    buf = BytesIO()
    im.save(buf, 'PNG')
    b64 = base64.b64encode(buf.getvalue()).decode()
    return ('  <img class="pf__s" alt="" src="data:image/png;base64,%s"\n'
            '       style="left:%gpx; top:%gpx; width:%gpx; height:%gpx; '
            'transform:rotate(%gdeg)">' % (b64, x, y, w, h, rot))


TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Proof collage</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-proof-collage.py. Four captures on the deck's ground, each with
   the same rounded corner and the same shadow, so what differs between them
   is only what they show.

   Class names are prefixed pf; neither shared sheet uses them.
   ========================================================================= */
@page { size: __W__px __H__px; margin: 0; }

.slide {
  position: relative; width: __W__px; height: __H__px; padding: 0;
  background: var(--ground);
  background-image: radial-gradient(#DCE0E6 1.6px, transparent 1.7px);
  background-size: 30px 30px; background-position: 10px 10px;
}

.pf__s {
  position: absolute; display: block;
  border-radius: 14px;
  box-shadow: 0 10px 34px rgba(20, 30, 50, 0.16),
              0 2px 6px rgba(20, 30, 50, 0.10);
}
</style>
</head>
<body>

<!-- no-autofit: its own canvas, not a panel. -->
<section class="slide">

__SHOTS__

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

out = (TPL.replace('__W__', str(W)).replace('__H__', str(H))
          .replace('__SHOTS__', '\n\n'.join(shot(*s) for s in SHOTS)))

path = 'slides/wide/wide-proof-collage.html'
open(path, 'w').write(out)
print('wrote %s' % path)
