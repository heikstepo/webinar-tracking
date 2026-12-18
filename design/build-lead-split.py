#!/usr/bin/env python3
"""Two ad streams, two offers, and the creators that feed both.

    Meta Ads ---- Qualified -----> DFY UGC offer
             \\--- Unqualified ---> DWY Consulting

    Meta Ads ---> UGC Creator Info Offer ---- creator sourcing ---> both

The lead flow is solid: the accent for the qualified branch, the deck's
hairline grey for the other. Creator sourcing is dashed, because it is supply
rather than demand, and that is also what lets the one crossing in the middle
of the board read as two separate things rather than a knot.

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

SW, SH = 1700, 840            # the stage
TRUNK = 1660                  # the sourcing line turns up the right margin

# (x, centre y, w, h). The two offers stand in one column, the creator offer
# sits a row below the ads that feed it, and nothing has to cross a box: the
# sourcing line to the top offer turns up out of the creator box and comes in
# under the qualified one.
META_A = (0, 170, 340, 190)
META_B = (0, 710, 340, 190)
UGC = (470, 710, 420, 190)
DFY = (1140, 170, 440, 200)
DWY = (1140, 480, 440, 200)


# ------------------------------------------------------------- connectors --
def tip(x, y, cls, a=0):
    return ('<g transform="translate(%.1f %.1f) rotate(%g)">'
            '<path class="tip %s" d="M0 0 L -26 -10 L -26 10 Z"/></g>' % (x, y, a, cls))


def bend(x1, y1, x2, y2, cls):
    """Leaves and arrives horizontally, so the head is level with the box it
    points at however far the branch travels."""
    dx = (x2 - x1) * 0.5
    return ('<path class="flow %s" d="M%.1f %.1f C %.1f %.1f, %.1f %.1f, %.1f %.1f"/>'
            % (cls, x1, y1, x1 + dx, y1, x2 - dx, y2, x2 - 26, y2) + tip(x2, y2, cls))


def straight(x1, x2, y, cls):
    return ('<path class="flow %s" d="M%.1f %.1f H %.1f"/>' % (cls, x1, y, x2 - 26)
            + tip(x2, y, cls))


def manifold(x1, y1, trunk, ports, cls, r=22):
    """One line out of the creator offer that runs under the board, turns up
    the right margin and comes back into the far side of both offers. A bus
    rather than a bundle of curves, and out of everything else's way: it
    crosses nothing, which is why it is drawn on the outside."""
    top = min(ports, key=lambda q: q[1])
    out = ['<path class="flow %s" d="M%.1f %.1f H %.1f Q %.1f %.1f %.1f %.1f '
           'V %.1f Q %.1f %.1f %.1f %.1f H %.1f"/>'
           % (cls, x1, y1, trunk - r, trunk, y1, trunk, y1 - r,
              top[1] + r, trunk, top[1], trunk - r, top[1], top[0] + 26)]
    for x2, y2 in ports:
        if (x2, y2) != top:
            out.append('<path class="flow %s" d="M%.1f %.1f H %.1f"/>'
                       % (cls, trunk, y2, x2 + 26))
            out.append('<circle class="node %s" cx="%.1f" cy="%.1f" r="7"/>'
                       % (cls, trunk, y2))
        out.append(tip(x2, y2, cls, 180))
    return out


def mid_bend(x1, y1, x2, y2):
    dx = (x2 - x1) * 0.5
    return ((x1 + 3 * (x1 + dx) + 3 * (x2 - dx) + x2) / 8,
            (y1 + 3 * y1 + 3 * y2 + y2) / 8)





TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Two ad streams, two offers</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-lead-split.py. Lead flow solid, creator sourcing dashed, and one
   accent reserved for the branch that matters.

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
.sp__wires .feed  { stroke: #9FB0C4; stroke-dasharray: 13 11; }
.sp__wires .tip.quiet { fill: #B6C2D0; stroke: none; }
.sp__wires .tip.lead  { fill: var(--blue); stroke: none; }
.sp__wires .tip.feed  { fill: #9FB0C4; stroke: none; stroke-dasharray: none; }
.sp__wires .node.feed { fill: #9FB0C4; stroke: none; stroke-dasharray: none; }

.sp__box {
  position: absolute; box-sizing: border-box;
  background: var(--surface); border: 1px solid var(--hairline); border-radius: 22px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.sp__box--lead { border: 3px solid var(--blue); }

.sp__t {
  margin: 0; padding: 0 24px; text-align: center;
  font-size: 37px; font-weight: 600; letter-spacing: -0.015em; line-height: 1.16;
  color: var(--ink);
}
.sp__mark { display: block; width: 66px; height: 66px; margin-bottom: 20px;
            fill: var(--ink); }

/* The label rides the wire, on the ground colour rather than on white, so it
   reads as part of the line and not as a third box. */
.sp__tag {
  position: absolute; transform: translate(-50%, -50%);
  padding: 10px 24px; border-radius: 999px;
  font-size: 25px; font-weight: 600; letter-spacing: -0.006em; white-space: nowrap;
}
.sp__tag--lead  { background: #E4EFFD; color: #11467F; }
.sp__tag--quiet { background: #E8ECF1; color: var(--ink-2); }
.sp__tag--feed  { background: #E8ECF1; color: var(--ink-3); font-size: 22px;
                  padding: 8px 20px; }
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


def box(spec, title, cls='', mark=False):
    x, cy, w, h = spec
    m = ('<svg class="sp__mark" viewBox="%s" aria-hidden="true">%s</svg>'
         % (META_BOX, META)) if mark else ''
    return ('<div class="sp__box%s" style="left:%gpx; top:%gpx; width:%gpx; '
            'height:%gpx">%s<p class="sp__t">%s</p></div>'
            % (cls, x, cy - h / 2, w, h, m, title))


def tag(x, y, text, cls):
    return ('<p class="sp__tag sp__tag--%s" style="left:%.1fpx; top:%.1fpx">%s</p>'
            % (cls, x, y, text))


def right(spec):
    x, cy, w, _ = spec
    return x + w, cy


def left(spec):
    return spec[0], spec[1]


def top(spec):
    x, cy, w, h = spec
    return x + w * 0.78, cy - h / 2


def port(spec, share):
    """A point down a box's left edge, so two arrows can arrive at one box
    without landing on each other."""
    x, cy, _, h = spec
    return x, cy + h * share


def port_right(spec, share):
    x, cy, w, h = spec
    return x + w, cy + h * share


parts = [
    box(META_A, 'Meta Ads', mark=True),
    box(META_B, 'Meta Ads', mark=True),
    box(UGC, 'UGC Creator<br>Info Offer'),
    box(DFY, 'DFY UGC offer', ' sp__box--lead'),
    box(DWY, 'DWY Consulting'),
]
wires = []

# the lead flow out of the first stream, into the upper half of each offer
for dest, label, kind in ((DFY, 'Qualified', 'lead'),
                          (DWY, 'Unqualified', 'quiet')):
    x1, y1 = right(META_A)
    x2, y2 = port(dest, -0.24)
    wires.append(bend(x1, y1, x2, y2, kind))
    parts.append(tag(*mid_bend(x1, y1, x2, y2), label, kind))

# the second stream, straight into the creator offer
wires.append(straight(right(META_B)[0], left(UGC)[0], META_B[1], 'quiet'))

# and the creators it sources, up one trunk and into the lower half of both
# offers. The label sits on the stub before the fork, so it reads for both
x1, y1 = right(UGC)
wires += manifold(x1, y1, TRUNK,
                  [port_right(DFY, 0.24), port_right(DWY, 0.24)], 'feed')
parts.append(tag((x1 + TRUNK) / 2, y1, 'Creator sourcing', 'feed'))

out = (TPL.replace('__SW__', str(SW)).replace('__SH__', str(SH))
          .replace('__WIRES__', '\n'.join('        ' + w for w in wires))
          .replace('__PARTS__', '\n'.join('    ' + p for p in parts)))

path = 'slides/wide/wide-lead-split.html'
open(path, 'w').write(out)
print('wrote %s' % path)
