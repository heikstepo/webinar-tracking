#!/usr/bin/env python3
"""One card per week, in the shape of the case study cards.

800x1080, a left edge for the camera to butt against, and one centred column
with room around it. The crowding came from putting three phases, a key and a
standing bar on one board at once; here each week is its own card and the long
library gets a card of its own, so no card holds more than a handful of lines.

The three types keep the colours they have everywhere else: the accent for
done for you, ink for 1 on 1, a quiet grey for the standing library.

    ./build-offer-cards.py    writes the cards and their 16:9 twins
"""
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# (slug, eyebrow, title, [(type, label, note)], small note under the list)
CARDS = [
    ('offer-week-1', 'Week 1', 'Audit, Research + Angles', [
        ('support', '1h onboarding / audit call', ''),
        ('dfy', 'DFY market research', ''),
        ('dfy', 'DFY first campaign&rsquo;s angles + which ads to run', ''),
        ('dfy', 'DFY ad account + funnel review Loom',
         'if you&rsquo;re already running ads'),
        ('tools', 'Access to everything from day 1', ''),
    ], ''),

    ('offer-week-2-3', 'Weeks 2-3', 'Build + Launch', [
        ('step', 'Offer', 'Rework the promise, pricing and packaging'),
        ('step', 'Funnel', 'Landing page, VSL, pre-call system, tracking'),
        ('step', 'Ads', 'Write and record the ads'),
        ('step', 'Launch', 'First campaign goes live'),
    ], 'Launch as soon as your part is done'),

    ('offer-week-4-90', 'Week 4 to Day 90', 'Optimize + Scale', [
        ('dfy', 'DFY weekly ad account + funnel review Loom',
         'what to turn off, what to scale, what to test next'),
        ('plain', 'Test new ads and angles', ''),
        ('plain', 'Fix one funnel step at a time', ''),
        ('plain', 'Put more budget on what&rsquo;s working', ''),
        ('plain', 'Add warm-up content that leads see before the call', ''),
    ], 'You know how to run it yourself'),

    ('offer-weekly', 'Every week', 'For the full 90 days', [
        ('support', 'Weekly 1 on 1 call', ''),
        ('support', 'DM access, same-day replies Mon-Fri', ''),
        ('support', 'Loom replies', ''),
    ], ''),

    ('offer-library', 'Templates + tools', 'Access to everything from day 1', [
        ('tools', 'SOPs', ''),
        ('tools', 'Winning Swipe Vault', ''),
        ('tools', 'AI-based landing page templates', ''),
        ('tools', 'Pre-call system templates', ''),
        ('tools', 'Financial model calculator', ''),
        ('tools', 'AI-based KPI tracker', ''),
        ('tools', 'Market research prompts', ''),
        ('tools', 'Ad scriptwriter prompt', ''),
        ('tools', 'Campaign launch checklist', ''),
    ], ''),

    # ---- the DWY VSL, in running order ------------------------------------
    ('vsl-offer', 'The next 90 days',
     'Meta ads into a predictable and consistent acquisition channel', [
         ('plain', 'For your high ticket business', ''),
         ('plain', 'Only qualified leads, day in and day out', ''),
         ('plain', 'Even if you don&rsquo;t have a big audience', ''),
     ], ''),

    ('vsl-results', 'Done for you + done with you', 'A couple of results', [
        ('fig', '$160K/mo in cash collected', 'Steven'),
        ('fig', '$14K spent, over $110K back in a month', 'Nick'),
        ('fig', 'Over $79K in the first month', 'Adam'),
        ('fig', 'Well over seven figures', 'Simon'),
        ('fig', 'Zero to over $400K in cash collected', 'Rauf'),
    ], ''),

    ('vsl-not-for-you', 'Who it&rsquo;s not for', 'This is not for you', [
        ('plain', 'You&rsquo;re first starting out', ''),
        ('plain', 'No proof of concept for your offer at all', ''),
    ], 'Don&rsquo;t book a call'),

    ('vsl-done-with-you', '90 days', 'Done with you', [
        ('plain', 'Not a course, not a coaching offer', ''),
        ('dfy', 'A couple of done for you elements on the key pieces', ''),
    ], ''),

    ('vsl-book-a-call', 'Below this video', 'Fill out the survey, book a call', [
        ('plain', 'The first call is almost a consulting call', ''),
        ('plain', 'I audit the account: what&rsquo;s working, what&rsquo;s not', ''),
        ('plain', 'If it&rsquo;s not a fit, I&rsquo;ll tell you', ''),
    ], ''),
]

# Who it's for, built a point at a time: one card per line, each holding every
# line before it, so the list grows on screen while he talks down it.
FOR_YOU = [
    '$10K to $30K a month with your high ticket offer',
    'Info, agency, consulting or coaching',
    'Closing on sales calls at $4K to $6K and up',
    'Proof of concept: people are actually buying',
    'Thinking about Meta ads, or tried them before',
]

CARDS += [('vsl-for-you-%d' % n, 'Who it&rsquo;s for', 'This is for you if',
           [('plain', line, '') for line in FOR_YOU[:n]], '')
          for n in range(1, len(FOR_YOU) + 1)]


TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<link rel="stylesheet" href="../4pi.css">
<link rel="stylesheet" href="../voice-quiet.css">
<style>
/* ============================================================================
   See build-offer-cards.py. The case study card's proportions: a narrow board,
   one column, and more ground than type. Rows carry a dot in their type's
   colour rather than a filled card, because a card this size only needs to
   say which of the three a line is, not shout it.

   Class names are prefixed wk; neither shared sheet uses them.
   ========================================================================= */
@page { size: __W__px __H__px; margin: 0; }

.slide { width: __W__px; height: __H__px; padding: 90px __PX__px;
         background: var(--ground); }
.edge { position: absolute; left: 0; top: 0; bottom: 0; width: 6px;
        background: #B9C0C9; }

.wk { width: __CW__px; text-align: left; }

.wk__eb {
  margin: 0 0 16px; font-size: 26px; font-weight: 700; letter-spacing: 0.12em;
  text-transform: uppercase; color: var(--blue);
}
.wk__t {
  margin: 0; font-size: 56px; font-weight: 600; letter-spacing: -0.03em;
  line-height: 1.06; color: var(--ink);
}
.wk__rule { width: 56px; height: 3px; border-radius: 2px; background: var(--blue);
            margin: 34px 0 40px; }

.wk__row { display: flex; align-items: flex-start; gap: 20px; }
.wk__row + .wk__row { margin-top: 30px; }
.wk__dot {
  flex: none; width: 14px; height: 14px; margin-top: 13px; border-radius: 50%;
  background: #C8CFD8;
}
.wk__dot--dfy { background: var(--blue); }
.wk__dot--support { background: var(--ink); }
.wk__dot--plain { width: 8px; height: 8px; margin-top: 16px; background: #CBD2DA; }

.wk__l {
  margin: 0; font-size: 34px; font-weight: 600; letter-spacing: -0.016em;
  line-height: 1.22; color: var(--ink);
}
.wk__row--plain .wk__l { font-weight: 500; }
.wk__fig {
  margin: 0; font-size: 42px; font-weight: 700; letter-spacing: -0.026em;
  line-height: 1.1; color: var(--blue);
}
.wk__who {
  margin: 10px 0 0; font-size: 26px; font-weight: 600; letter-spacing: -0.008em;
  color: var(--ink-2);
}
.wk__row--fig + .wk__row--fig { margin-top: 38px; }

.wk__n {
  margin: 8px 0 0; font-size: 23px; font-weight: 500; line-height: 1.3;
  color: var(--ink-3);
}

/* the four build steps: the number carries the order, so no dot */
.wk__row--step { gap: 22px; }
.wk__num {
  flex: none; width: 46px; margin-top: 4px;
  font-size: 26px; font-weight: 700; color: var(--blue);
}

.wk__end {
  margin: 44px 0 0; padding-top: 30px; border-top: 1px solid var(--hairline);
  font-size: 25px; font-weight: 600; letter-spacing: -0.008em; color: var(--ink-2);
}
</style>
</head>
<body>

<!-- no-autofit: its own canvas. -->
<section class="slide slide--center slide--mid">
__EDGE__
  <div class="wk"__WKSTYLE__>
    <p class="wk__eb">__EB__</p>
    <h1 class="wk__t">__T__</h1>
    <div class="wk__rule"></div>
__ROWS__
__END__
  </div>
</section>

</body>
</html>
'''


def _check_class_collisions():
    css = open('4pi.css').read() + open('voice-quiet.css').read()
    taken = set(re.findall(r'\.([a-zA-Z][\w-]*)', css))
    mine = set(re.findall(r'^\.([a-zA-Z][\w-]*)', TPL, re.M)) - {'slide', 'edge'}
    clash = sorted(mine & taken)
    if clash:
        raise SystemExit('class names already used by the shared stylesheets: '
                         + ', '.join(clash))


_check_class_collisions()


def rows(items):
    out, n = [], 0
    for kind, label, note in items:
        body = '<p class="wk__l">%s</p>' % label
        if note:
            body += '<p class="wk__n">%s</p>' % note
        if kind == 'fig':
            out.append('    <div class="wk__row wk__row--fig"><div>'
                       '<p class="wk__fig">%s</p><p class="wk__who">%s</p>'
                       '</div></div>' % (label, note))
        elif kind == 'step':
            n += 1
            out.append('    <div class="wk__row wk__row--step">'
                       '<span class="wk__num">%d</span><div>%s</div></div>'
                       % (n, body))
        else:
            out.append('    <div class="wk__row wk__row--%s">'
                       '<span class="wk__dot wk__dot--%s"></span><div>%s</div></div>'
                       % (kind, kind, body))
    return '\n'.join(out)


# Cards that are steps of one build hold the height of the finished card, so
# the heading and the first line sit still while the list grows under them.
HOLD = {'vsl-for-you-%d' % n: 677 for n in range(1, len(FOR_YOU) + 1)}

os.makedirs('slides/wide', exist_ok=True)

for slug, eb, title, items, end in CARDS:
    for wide in (False, True):
        w, h = (1920, 1080) if wide else (800, 1080)
        out = (TPL.replace('__W__', str(w)).replace('__H__', str(h))
                  .replace('__WKSTYLE__',
                           ' style="min-height:%dpx"' % HOLD[slug]
                           if slug in HOLD else '')
                  .replace('__PX__', '120' if wide else '60')
                  .replace('__CW__', '680')
                  .replace('__TITLE__', title)
                  .replace('__EB__', eb).replace('__T__', title)
                  .replace('__ROWS__', rows(items))
                  .replace('__END__',
                           '    <p class="wk__end">%s</p>' % end if end else '')
                  .replace('__EDGE__',
                           '' if wide else '  <div class="edge"></div>'))
        if wide:
            out = out.replace('href="../', 'href="../../')
        path = ('slides/wide/wide-%s.html' % slug) if wide else ('slides/%s.html' % slug)
        open(path, 'w').write(out)
    print('wrote slides/%s.html  (+ wide)' % slug)
