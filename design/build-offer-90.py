#!/usr/bin/env python3
"""The 90 day offer, as four slides you present from.

One file, four screens, arrow keys. Right reveals the next item and then the
next slide, left walks back, A opens the whole slide at once. The stage is a
fixed 1920x1080 scaled to whatever window it is opened in, so nothing ever
scrolls and the type is the same size on every machine.

Every deliverable carries one of three types, and the type is the colour:

    done for you        the accent, filled, the loudest thing on the slide
    1 on 1 support      ink, a rule down its edge
    templates + tools   quiet, outlined, because it is the standing library

    ./build-offer-90.py    writes pages/offer-90-days.html
"""
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------------- the words --
TOOLS = [
    ('14 course modules', ''),
    ('Winning Swipe Vault', 'ads, VSLs, funnels, webinars'),
    ('AI-based landing page templates', ''),
    ('Pre-call system templates',
     'pre-call VSL, emails, SMS, SDR flow, FAQ videos, thank you page video'),
    ('Financial model calculator', ''),
    ('AI-based KPI tracker', ''),
    ('Market research prompts', ''),
    ('Ad scriptwriter prompt', ''),
    ('Campaign launch checklist', ''),
]

STEPS = [
    ('1', 'Offer', 'Rework the promise, pricing and packaging',
     [('support', '1 on 1 calls')]),
    ('2', 'Funnel', 'Landing page, VSL, pre-call system, tracking',
     [('tools', 'Landing page templates'), ('tools', 'Swipe Vault'),
      ('tools', 'Pre-call templates'), ('tools', 'KPI tracker')]),
    ('3', 'Ads', 'Write and record the ads',
     [('tools', 'Ad scriptwriter prompt'),
      ('dfy', 'Loom reviews on every ad script')]),
    ('4', 'Launch', 'First campaign goes live',
     [('tools', 'Campaign launch checklist')]),
]

WEEKLY = ['Test new ads and angles',
          'Fix one funnel step at a time',
          'Put more budget on what&rsquo;s working',
          'Add warm-up content that leads see before the call']

ALWAYS = ['Weekly 1 on 1 call', 'Weekly group consulting call',
          'DM access, same-day replies Mon-Fri', 'Loom replies']

PHASES = ['Week 1', 'Weeks 2-3', 'Week 4 to Day 90']

# slide 4: every deliverable, in the phase it is first handed over
TIMELINE = [
    ('Week 1', 'Audit, Research + Angles', [
        ('dfy', 'Full market research', ''),
        ('dfy', 'First campaign&rsquo;s angles + which ads to write', ''),
        ('dfy', 'Ad account + funnel review Loom', ''),
        ('support', '1h onboarding / audit call', ''),
        ('tools', '14 course modules', ''),
        ('tools', 'Winning Swipe Vault', ''),
        ('tools', 'Landing page templates', ''),
        ('tools', 'Pre-call system templates', ''),
        ('tools', 'Campaign launch checklist', ''),
        ('tools', 'KPI tracker', ''),
        ('tools', 'Financial model calculator', ''),
        ('tools', 'Market research prompts', ''),
        ('tools', 'Ad scriptwriter prompt', ''),
    ]),
    ('Weeks 2-3', 'Build + Launch', [
        ('dfy', 'Loom reviews on every ad script', ''),
    ]),
    ('Week 4 to Day 90', 'Optimize + Scale', [
        ('dfy', 'Weekly ad account + funnel review Looms', ''),
    ]),
]


# --------------------------------------------------------------- the parts --
def card(kind, title, note='', cls=''):
    n = '<span class="o__note">%s</span>' % note if note else ''
    return ('<div class="o__card o__card--%s%s" data-step>'
            '<p class="o__ct">%s</p>%s</div>' % (kind, cls, title, n))


def chip(kind, text):
    return '<span class="o__chip o__chip--%s" data-step>%s</span>' % (kind, text)


def label(text, sub=''):
    s = '<span class="o__gs">%s</span>' % sub if sub else ''
    return '<p class="o__g" data-step>%s%s</p>' % (text, s)


LEGEND = ('<div class="o__key">'
          + ''.join('<span class="o__k o__k--%s"><i></i>%s</span>' % (k, t)
                    for k, t in (('dfy', 'Done for you'),
                                 ('support', '1 on 1 support'),
                                 ('tools', 'Templates + tools')))
          + '</div>')


def progress(active):
    out = []
    for i, p in enumerate(PHASES):
        on = ' o__pg--on' if i == active else ''
        out.append('<span class="o__pg%s"><i></i>%s</span>' % (on, p))
    return ('<div class="o__top"><div class="o__bar">%s</div>%s</div>'
            % (''.join(out), LEGEND))


def head(eyebrow, title):
    eb = '<p class="o__eb">%s</p>' % eyebrow if eyebrow else ''
    return '<header class="o__h">%s<h1 class="o__t">%s</h1></header>' % (eb, title)


FOOT = ('<footer class="o__f"><p class="o__fk">Every week for the full 90 days</p>'
        '<div class="o__fl">%s</div></footer>'
        % ''.join('<span>%s</span>' % a for a in ALWAYS))


# ------------------------------------------------------------- the slides --
s1 = '''%s
%s
  <div class="o__two">

    <div class="o__col">
      %s
      %s
      %s
      %s
    </div>

    <div class="o__col">
      %s
      <div class="o__tools">%s</div>
    </div>

  </div>''' % (
    progress(0), head('Week 1', 'Audit, Research + Angles'),
    label('Done for you'),
    card('dfy', 'Full market research')
    + card('dfy', 'First campaign&rsquo;s angles + which ads to write')
    + card('dfy', 'Ad account + funnel review Loom',
           'if you&rsquo;re already running ads'),
    label('1 on 1 support'),
    card('support', '1h onboarding / audit call'),
    label('Templates + tools', 'Access to everything from day 1'),
    ''.join('<div class="o__tool" data-step><p>%s</p>%s</div>'
            % (t, '<span>%s</span>' % d if d else '') for t, d in TOOLS))

s2 = '''%s
%s
  <div class="o__steps">%s</div>
  <p class="o__small" data-step>Launch as soon as your part is done</p>''' % (
    progress(1), head('Weeks 2-3', 'Build + Launch'),
    ''.join('<div class="o__step"><div data-step><p class="o__sn">%s</p>'
            '<p class="o__st">%s</p>'
            '<p class="o__sd">%s</p></div>'
            '<div class="o__sc">%s</div></div>'
            % (n, t, d, ''.join(chip(k, c) for k, c in cs))
            for n, t, d, cs in STEPS))

s3 = '''%s
%s
  <div class="o__two o__two--wide">

    <div class="o__col">
      %s
      <div class="o__hero o__card--dfy" data-step>
        <p class="o__ht">Weekly ad account + funnel review Loom</p>
        <p class="o__hn">What to turn off, what to scale, what to test next</p>
      </div>
    </div>

    <div class="o__col">
      %s
      %s
      <p class="o__end" data-step>You know how to run it yourself</p>
    </div>

  </div>''' % (
    progress(2), head('Week 4 to Day 90', 'Optimize + Scale'),
    label('Done for you'),
    label('What we do every week'),
    ''.join('<div class="o__week" data-step><i></i><p>%s</p></div>' % w
            for w in WEEKLY))

s4 = '''  <div class="o__top"><span class="o__bar"></span>__KEY__</div>
%s
  <div class="o__rail">%s</div>''' % (
    head('', 'The full 90 days'),
    ''.join('<div class="o__ph"><div data-step><p class="o__phk">%s</p>'
            '<p class="o__pht">%s</p></div><div class="o__phl">%s</div></div>'
            % (k, t, ''.join(card(a, b) for a, b, _ in items))
            for k, t, items in TIMELINE))

SLIDES = [s1, s2, s3, s4]

TPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The 90 days</title>
<style>
/* ============================================================================
   See build-offer-90.py. A fixed 1920x1080 stage scaled to the window, so the
   deck never scrolls and the type never changes size relative to the slide.

   Three types, three treatments, the same on every slide:
     dfy      filled accent, the loudest thing on the board
     support  white, an ink rule down its edge
     tools    white, hairline, quiet: the standing library
   ========================================================================= */
:root {
  --ground: #F5F6F7;
  --surface: #FFFFFF;
  --ink: #1B1D20;
  --ink-2: #4A4F57;
  --ink-3: #868C95;
  --hairline: #E3E5E8;
  --blue: #1877F2;
  --blue-deep: #11467F;
  --blue-tint: #E4EFFD;
  --sans: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text',
          'Helvetica Neue', Helvetica, Arial, sans-serif;
}
* { box-sizing: border-box; }
html, body { height: 100%; overflow: hidden; }
body {
  margin: 0; background: var(--ground); color: var(--ink);
  font-family: var(--sans); -webkit-font-smoothing: antialiased;
  display: flex; align-items: center; justify-content: center;
}

.stage {
  position: relative; width: 1920px; height: 1080px; flex: none;
  transform: scale(var(--s, 1)); transform-origin: center center;
}
.slide {
  position: absolute; inset: 0; padding: 56px 96px 0; overflow: hidden;
  display: none; flex-direction: column;
}
.slide--on { display: flex; }

/* reveal */
[data-step] { opacity: 0; transition: opacity .18s ease; }
[data-step].on { opacity: 1; }

/* ---- the phase bar ------------------------------------------------------- */
.o__top { display: flex; align-items: center; gap: 56px; margin: 0 0 34px; }
.o__bar { display: flex; gap: 18px; flex: 1; }
.o__pg {
  flex: 1; display: flex; align-items: center; gap: 14px;
  font-size: 23px; font-weight: 600; letter-spacing: 0.04em;
  text-transform: uppercase; color: #AFB5BE;
}
.o__pg i { flex: 1; height: 6px; border-radius: 3px; background: #DFE3E9; }
.o__pg--on { color: var(--ink); }
.o__pg--on i { background: var(--blue); }

/* ---- heading ------------------------------------------------------------- */
.o__h { margin: 0 0 32px; }
.o__eb {
  margin: 0 0 14px; font-size: 27px; font-weight: 700; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--blue);
}
.o__t { margin: 0; font-size: 68px; font-weight: 600; letter-spacing: -0.03em;
        line-height: 1.04; color: var(--ink); }

/* ---- groups -------------------------------------------------------------- */
.o__g {
  margin: 0 0 20px; font-size: 23px; font-weight: 700; letter-spacing: 0.09em;
  text-transform: uppercase; color: var(--ink-3);
}
.o__g + * { margin-top: 0; }
.o__gs { display: block; margin-top: 8px; font-size: 22px; font-weight: 600;
         letter-spacing: 0; text-transform: none; color: var(--ink-2); }
.o__col + .o__col { margin-left: 0; }
.o__col > .o__g:not(:first-child) { margin-top: 40px; }

/* ---- cards --------------------------------------------------------------- */
.o__card {
  border-radius: 18px; padding: 24px 28px; margin-bottom: 16px;
  background: var(--surface); border: 1px solid var(--hairline);
}
.o__ct { margin: 0; font-size: 34px; font-weight: 600; letter-spacing: -0.016em;
         line-height: 1.16; }
.o__note { display: block; margin-top: 10px; font-size: 23px; font-weight: 500; }

.o__card--dfy {
  background: var(--blue); border-color: var(--blue); color: #fff;
  box-shadow: 0 10px 30px rgba(24, 119, 242, 0.22);
}
.o__card--dfy .o__note { color: rgba(255, 255, 255, 0.82); }
.o__card--support { border-left: 6px solid var(--ink); }
.o__card--tools { border-left: 6px solid #C8CFD8; }

/* ---- the tools column ---------------------------------------------------- */
.o__tools { display: flex; flex-direction: column; gap: 7px; }
.o__tool {
  padding: 9px 18px; border-radius: 12px;
  background: var(--surface); border: 1px solid var(--hairline);
  border-left: 6px solid #C8CFD8;
}
.o__tool p { margin: 0; font-size: 24px; font-weight: 600;
             letter-spacing: -0.01em; color: var(--ink); }
.o__tool span { display: block; margin-top: 3px; font-size: 19px;
                font-weight: 500; line-height: 1.25; color: var(--ink-3); }

/* ---- two column body ----------------------------------------------------- */
.o__two { display: grid; grid-template-columns: 1fr 790px; gap: 56px; }
.o__two--wide { grid-template-columns: 1fr 760px; }

/* ---- the four build steps ------------------------------------------------ */
.o__steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; }
.o__step {
  background: var(--surface); border: 1px solid var(--hairline);
  border-radius: 22px; padding: 30px 28px 26px;
}
.o__sn { margin: 0 0 14px; font-size: 26px; font-weight: 700; color: var(--blue); }
.o__st { margin: 0 0 12px; font-size: 44px; font-weight: 600;
         letter-spacing: -0.022em; color: var(--ink); }
.o__sd { margin: 0 0 24px; font-size: 25px; font-weight: 500; line-height: 1.3;
         color: var(--ink-2); }
.o__sc { display: flex; flex-wrap: wrap; gap: 10px; }
.o__chip {
  display: inline-block; padding: 11px 18px; border-radius: 11px;
  font-size: 22px; font-weight: 600; letter-spacing: -0.006em;
  background: var(--ground); border: 1px solid var(--hairline); color: var(--ink-2);
  border-left: 5px solid #C8CFD8;
}
.o__chip--support { border-left-color: var(--ink); color: var(--ink); }
.o__chip--dfy {
  background: var(--blue); border-color: var(--blue); border-left-color: var(--blue);
  color: #fff;
}
.o__small { margin: 32px 0 0; font-size: 26px; font-weight: 600;
            color: var(--ink-3); }

/* ---- week 4 to day 90 ---------------------------------------------------- */
.o__hero {
  border-radius: 26px; padding: 44px 46px;
  box-shadow: 0 14px 40px rgba(24, 119, 242, 0.24);
}
.o__ht { margin: 0; font-size: 56px; font-weight: 600; letter-spacing: -0.026em;
         line-height: 1.1; color: #fff; }
.o__hn { margin: 20px 0 0; font-size: 28px; font-weight: 500; line-height: 1.3;
         color: rgba(255, 255, 255, 0.86); }
.o__week { display: flex; align-items: flex-start; gap: 16px; margin-bottom: 18px; }
.o__week i { flex: none; width: 10px; height: 10px; margin-top: 15px;
             border-radius: 50%; background: #C8CFD8; }
.o__week p { margin: 0; font-size: 32px; font-weight: 500;
             letter-spacing: -0.012em; color: var(--ink); }
.o__end {
  margin: 34px 0 0; padding-top: 30px; border-top: 1px solid var(--hairline);
  font-size: 36px; font-weight: 600; letter-spacing: -0.018em; color: var(--ink);
}

/* ---- the full 90 days ---------------------------------------------------- */
.o__rail { display: grid; grid-template-columns: 1.55fr 1fr 1fr; gap: 34px; }
.o__ph { border-top: 6px solid var(--blue); padding-top: 24px; }
.o__ph:nth-child(2) { border-top-color: #8FC0F5; }
.o__ph:nth-child(3) { border-top-color: #C7DCF6; }
.o__phk { margin: 0 0 6px; font-size: 25px; font-weight: 700;
          letter-spacing: 0.08em; text-transform: uppercase; color: var(--blue); }
.o__pht { margin: 0 0 22px; font-size: 38px; font-weight: 600;
          letter-spacing: -0.02em; color: var(--ink); }
.o__phl { display: grid; grid-template-columns: 1fr 1fr; gap: 10px;
          align-content: start; }
.o__ph:nth-child(n+2) .o__phl { grid-template-columns: 1fr; }
.o__phl .o__card { margin: 0; padding: 14px 18px; border-radius: 12px; }
.o__phl .o__ct { font-size: 24px; line-height: 1.2; }

/* ---- the standing bar ---------------------------------------------------- */
.o__f {
  position: absolute; left: 96px; right: 96px; bottom: 40px;
  display: flex; align-items: center; gap: 36px;
  padding-top: 26px; border-top: 1px solid var(--hairline);
}
.o__fk {
  margin: 0; flex: none; font-size: 22px; font-weight: 700; letter-spacing: 0.08em;
  text-transform: uppercase; color: var(--ink-3);
}
.o__fl { display: flex; gap: 14px; flex: 1; }
.o__fl span {
  flex: 1; padding: 14px 18px; border-radius: 12px; text-align: center;
  background: var(--surface); border: 1px solid var(--hairline);
  font-size: 23px; font-weight: 600; letter-spacing: -0.008em; color: var(--ink);
}

/* ---- the key ------------------------------------------------------------- */
.o__key { display: flex; gap: 26px; flex: none; }
.o__k { display: flex; align-items: center; gap: 10px; font-size: 20px;
        font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase;
        color: var(--ink-3); }
.o__k i { width: 14px; height: 14px; border-radius: 4px; }
.o__k--dfy i { background: var(--blue); }
.o__k--support i { background: var(--ink); }
.o__k--tools i { background: #fff; border: 2px solid #C8CFD8; }
</style>
</head>
<body>

<div class="stage">
__SLIDES__
</div>

<script>
(function () {
  var stage = document.querySelector('.stage');
  function fit() {
    var s = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.setProperty('--s', s);
  }
  addEventListener('resize', fit); fit();

  var slides = [].slice.call(document.querySelectorAll('.slide'));
  var bits = slides.map(function (s) {
    return [].slice.call(s.querySelectorAll('[data-step]'));
  });
  var i = 0, step = 0;

  function draw() {
    slides.forEach(function (s, n) { s.classList.toggle('slide--on', n === i); });
    bits[i].forEach(function (b, n) { b.classList.toggle('on', n < step); });
  }
  function go(d) {
    if (d > 0) {
      if (step < bits[i].length) { step++; }
      else if (i < slides.length - 1) { i++; step = 0; }
    } else {
      if (step > 0) { step--; }
      else if (i > 0) { i--; step = bits[i].length; }
    }
    draw();
  }
  addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { go(1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { go(-1); e.preventDefault(); }
    else if (e.key === 'a' || e.key === 'A') { step = bits[i].length; draw(); }
  });
  draw();
})();
</script>

</body>
</html>
'''

body = '\n'.join(
    '<section class="slide">\n%s\n%s\n</section>'
    % (s.replace('__KEY__', LEGEND), FOOT) for s in SLIDES)

os.makedirs('pages', exist_ok=True)
open('pages/offer-90-days.html', 'w').write(TPL.replace('__SLIDES__', body))
print('wrote pages/offer-90-days.html')
