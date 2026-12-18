#!/usr/bin/env python3
"""The whole build on one board: paid ads, the VSL funnel, sales.

Three columns across a full 16:9 frame rather than three cards stacked down a
panel. The middle one is the widest because it holds four times the content,
and its five named groups run in two columns inside it, so the tallest list on
the board is still read in parts and the row stays about as deep as the first
column. Cards keep their own height: sales is two lines, and a card stretched
to match the others would only draw the eye to the empty half of it.

    ./build-deliverables-board.py
    ./render.sh slides/wide/wide-deliverables-board.html 2
"""
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

from deliverables import ADS, FUNNEL, SALES        # noqa: E402

W, H = 1920, 1080
COLS = (470, 700, 470)                             # 1640 + two 30px gaps = 1700

TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Paid Ads, VSL Funnel, Sales</title>
<link rel="stylesheet" href="../../4pi.css">
<link rel="stylesheet" href="../../voice-quiet.css">
<style>
/* ============================================================================
   See build-deliverables-board.py. Three columns, the middle one wide enough
   to hold the funnel's five groups in two columns of its own.

   Class names are prefixed db; neither shared sheet uses them.
   ========================================================================= */
@page { size: __W__px __H__px; margin: 0; }

.slide { width: __W__px; height: __H__px; padding: 90px 110px; background: var(--ground); }

.db {
  display: grid; grid-template-columns: __COLS__; gap: 30px;
  align-items: start; text-align: left;
}

.db__card {
  background: var(--surface); border: 1px solid var(--hairline);
  border-radius: 24px; padding: 34px 36px 38px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}
.db__h {
  margin: 0 0 22px;
  font-size: 32px; font-weight: 600; letter-spacing: -0.014em; color: var(--blue);
}

.db__l { margin: 0; padding: 0; list-style: none; }
.db__l li {
  position: relative; padding-left: 26px; margin-bottom: 14px;
  font-size: 22px; font-weight: 500; line-height: 1.3; color: var(--ink);
}
.db__l li:last-child { margin-bottom: 0; }
.db__l li::before {
  content: ""; position: absolute; left: 0; top: 11px;
  width: 9px; height: 9px; border-radius: 50%; background: #B9CFEC;
}

/* the funnel's groups, two to a row inside the middle column */
.db__cols { columns: 2; column-gap: 34px; }
.db__set { break-inside: avoid; margin: 0 0 24px; }
.db__set:last-child { margin-bottom: 0; }
.db__k {
  margin: 0 0 12px;
  font-size: 17px; font-weight: 700; letter-spacing: 0.07em;
  text-transform: uppercase; color: var(--ink-3);
}
</style>
</head>
<body>

<!-- no-autofit: its own canvas, not a panel. -->
<section class="slide slide--center slide--mid">

  <div class="db">
__CARDS__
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


def items(xs):
    return ('<ul class="db__l">'
            + ''.join('<li>%s</li>' % x for x in xs) + '</ul>')


def card(head, body):
    return ('    <div class="db__card">\n      <h2 class="db__h">%s</h2>\n'
            '      %s\n    </div>' % (head, body))


groups = ''.join('<div class="db__set"><p class="db__k">%s</p>%s</div>'
                 % (name, items(xs)) for name, xs in FUNNEL)

cards = [card('Paid Ads', items(ADS)),
         card('VSL Funnel', '<div class="db__cols">%s</div>' % groups),
         card('Sales', items(SALES))]

out = (TPL.replace('__W__', str(W)).replace('__H__', str(H))
          .replace('__COLS__', ' '.join('%dpx' % c for c in COLS))
          .replace('__CARDS__', '\n'.join(cards)))

path = 'slides/wide/wide-deliverables-board.html'
open(path, 'w').write(out)
print('wrote %s' % path)
