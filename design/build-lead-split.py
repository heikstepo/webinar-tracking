#!/usr/bin/env python3
"""One ad account, two offers: where a lead goes depends on whether it

    Meta Ads ---- Qualified ----> DFY UGC offer
             \\--- Unqualified --> DWY Consulting

No headline: the diagram is the sentence. The qualified branch carries the
accent, the other one does not, so the split reads before either label does.

    ./build-lead-split.py    writes slides/wide/wide-lead-split.html
"""
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))


def logo(slug):
    src = open('logos/%s.svg' % slug).read()
    box = re.search(r'viewBox="([^"]+)"', src).group(1)
    body = src[src.index('>', src.index('<svg')) + 1:src.rindex('</svg>')]
    return box, re.sub(r'\s*fill="[^"]*"', '', body).strip()


META_BOX, META = logo('meta')

SW, SH = 1700, 680            # the stage

SRC_W, SRC_H = 430, 280       # the ad account
DST_W, DST_H = 600, 250       # the two offers
DST_X = 1100
SRC_Y = SH / 2                # the trunk's centre line
TOP_Y, BOT_Y = 145, 535       # the two branches' centre lines


# ------------------------------------------------------------- connectors --
def tip(x, y, cls):
    return ('<g transform="translate(%.1f %.1f)">'
            '<path class="tip %s" d="M0 0 L -26 -10 L -26 10 Z"/></g>' % (x, y, cls))


def bend(x1, y1, x2, y2, cls):
    """Leaves and arrives horizontally, so both heads are level with the box
    they point at however far the branch travels."""
    dx = (x2 - x1) * 0.5
    return ('<path class="flow %s" d="M%.1f %.1f C %.1f %.1f, %.1f %.1f, %.1f %.1f"/>'
            % (cls, x1, y1, x1 + dx, y1, x2 - dx, y2, x2 - 26, y2) + tip(x2, y2, cls))


def midpoint(x1, y1, x2, y2):
    """Where to hang the label: the cubic above, at t = 0.5."""
    dx = (x2 - x1) * 0.5
    return ((x1 + 3 * (x1 + dx) + 3 * (x2 - dx) + x2) / 8,
            (y1 + 3 * y1 + 3 * y2 + y2) / 8)


TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Meta Ads, two offers</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-lead-split.py. One source, two destinations, and the only thing
   that differs between the branches is the accent: the qualified one is drawn
   in it, the other is drawn in the hairline grey the rest of the deck uses
   for a path that is still a path.

   Class names are prefixed sp; neither shared sheet uses them.
   ========================================================================= */
@page { size: 1920px 1080px; margin: 0; }

.slide { width: 1920px; height: 1080px; padding: 90px 110px; background: var(--ground); }

.sp { position: relative; width: __SW__px; height: __SH__px; }

/* The wires sit under the boxes, so a head stops at an edge rather than on
   top of one. */
.sp__wires { position: absolute; inset: 0; }
.sp__wires svg { display: block; width: 100%; height: 100%; }
.sp__wires .flow { fill: none; stroke-width: 3.4; stroke-linecap: round; }
.sp__wires .quiet { stroke: #B6C2D0; }
.sp__wires .lead  { stroke: var(--blue); }
.sp__wires .tip.quiet { fill: #B6C2D0; stroke: none; }
.sp__wires .tip.lead  { fill: var(--blue); stroke: none; }

.sp__box {
  position: absolute; box-sizing: border-box;
  background: var(--surface); border: 1px solid var(--hairline); border-radius: 22px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.sp__box--lead { border: 3px solid var(--blue); }

.sp__t {
  margin: 0; padding: 0 22px; text-align: center;
  font-size: 39px; font-weight: 600; letter-spacing: -0.015em; line-height: 1.16;
  color: var(--ink);
}
.sp__mark { display: block; width: 70px; height: 70px; margin-bottom: 22px;
            fill: var(--ink); }

/* The label rides the wire, on the ground colour rather than on white, so it
   reads as part of the line and not as a third box. */
.sp__tag {
  position: absolute; transform: translate(-50%, -50%);
  padding: 11px 26px; border-radius: 999px;
  font-size: 27px; font-weight: 600; letter-spacing: -0.006em; white-space: nowrap;
}
.sp__tag--lead  { background: #E4EFFD; color: #11467F; }
.sp__tag--quiet { background: #E8ECF1; color: var(--ink-2); }
</style>
</head>
<body>

<!-- no-autofit: its own canvas, not a panel. -->
<section class="slide slide--center slide--mid">

  <div class="sp">

    <div class="sp__wires">
      <svg viewBox="0 0 __SW__ __SH__" aria-hidden="true">
__WIRES__
      </svg>
    </div>

__PARTS__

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


def box(x, y, w, h, title, cls='', mark=False):
    m = ('<svg class="sp__mark" viewBox="%s" aria-hidden="true">%s</svg>'
         % (META_BOX, META)) if mark else ''
    return ('<div class="sp__box%s" style="left:%gpx; top:%gpx; width:%gpx; '
            'height:%gpx">%s<p class="sp__t">%s</p></div>'
            % (cls, x, y - h / 2, w, h, m, title))


def tag(x, y, text, cls):
    return ('<p class="sp__tag sp__tag--%s" style="left:%.1fpx; top:%.1fpx">%s</p>'
            % (cls, x, y, text))


branches = [(TOP_Y, 'Qualified', 'DFY UGC offer', 'lead'),
            (BOT_Y, 'Unqualified', 'DWY Consulting', 'quiet')]

wires, parts = [], [box(0, SRC_Y, SRC_W, SRC_H, 'Meta Ads', mark=True)]
for y, label, dest, kind in branches:
    wires.append(bend(SRC_W, SRC_Y, DST_X, y, kind))
    mx, my = midpoint(SRC_W, SRC_Y, DST_X, y)
    parts.append(tag(mx, my, label, kind))
    parts.append(box(DST_X, y, DST_W, DST_H, dest,
                     ' sp__box--lead' if kind == 'lead' else ''))

out = (TPL.replace('__SW__', str(SW)).replace('__SH__', str(SH))
          .replace('__WIRES__', '\n'.join('        ' + w for w in wires))
          .replace('__PARTS__', '\n'.join('    ' + p for p in parts)))

path = 'slides/wide/wide-lead-split.html'
open(path, 'w').write(out)
print('wrote %s' % path)
