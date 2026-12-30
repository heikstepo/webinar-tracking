#!/usr/bin/env python3
"""The week cards as one document, for Google Docs.

Reads the cards' own data so the doc cannot drift from them, and writes HTML
that Drive converts into a Doc: headings for each week, the lines as bullets,
and the type carried in colour with a key under the title, the same three
colours the cards use.

    ./build-offer-doc.py    writes ../design/exports/offer-90-days-doc.html
"""
import html
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# the cards' data, without running the card writer
src = open('build-offer-cards.py').read()
ns = {'__file__': os.path.abspath('build-offer-cards.py')}
exec(src[:src.index("\nTPL = '''")], ns)
CARDS = {c[0]: c for c in ns['CARDS']}

INK = {'dfy': '#1877F2', 'support': '#1B1D20', 'tools': '#5A5E66',
       'plain': '#1B1D20', 'step': '#1B1D20', 'fig': '#1877F2'}

ORDER = ['offer-week-1', 'offer-week-2-3', 'offer-week-4-90',
         'offer-weekly', 'offer-library']


def esc(t):
    return t.replace('&rsquo;', '\u2019').replace('&amp;', '&')


out = ['<!DOCTYPE html><html><head><meta charset="utf-8">'
       '<title>The 90 days</title></head><body>',
       '<h1>The 90 days</h1>',
       '<p><span style="color:#1877F2"><b>Done for you</b></span>'
       '&nbsp;&nbsp;&nbsp;<span style="color:#1B1D20"><b>1 on 1 support</b></span>'
       '&nbsp;&nbsp;&nbsp;<span style="color:#5A5E66"><b>Templates + tools</b></span></p>',
       '<hr>']

for slug in ORDER:
    _, eb, title, items, end = CARDS[slug]
    out.append('<h2>%s: %s</h2>' % (esc(eb), esc(title)))
    n = 0
    out.append('<ul>')
    for kind, label, note in items:
        if kind == 'step':
            n += 1
            label = '%d. %s' % (n, esc(label))
        else:
            label = esc(label)
        row = '<span style="color:%s">%s</span>' % (INK[kind], label)
        if note:
            row += '<br><span style="color:#868C95"><i>%s</i></span>' % esc(note)
        out.append('<li>%s</li>' % row)
    out.append('</ul>')
    if end:
        out.append('<p><b>%s</b></p>' % esc(end))

out.append('</body></html>')

os.makedirs('exports', exist_ok=True)
open('exports/offer-90-days-doc.html', 'w').write('\n'.join(out))
print('wrote exports/offer-90-days-doc.html')
