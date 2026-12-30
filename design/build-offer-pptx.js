/* The week cards as a 16:9 deck.
 *
 * Nothing about the cards changes: each one is rendered as it stands, scaled
 * up to fill a slideshow frame the way the deck's other widescreen slides
 * are, and dropped onto a slide as a full bleed image. Working copies are
 * made next to the originals so the committed card files are never touched.
 *
  *   npm install pptxgenjs
 *   NODE_PATH=/opt/node-tools/node_modules:../node_modules node build-offer-pptx.js
 */
const { chromium } = require('playwright');
const pptxgen = require('pptxgenjs');
const fs = require('fs');
const os = require('os');
const path = require('path');

const PANEL = 680, FW = 1920, FH = 1080, MX = 120, MY = 90, CAP = 1.5, DSF = 1.5;
const SLIDES = [
  ['week-1', 'Week 1: Audit, Research + Angles'],
  ['week-2-3', 'Weeks 2-3: Build + Launch'],
  ['week-4-90', 'Week 4 to Day 90: Optimize + Scale'],
  ['weekly', 'Every week: For the full 90 days'],
  ['library', 'Templates + tools: Access to everything from day 1'],
];

(async () => {
  const shots = fs.mkdtempSync(path.join(os.tmpdir(), 'offer-ppt-'));
  const b = await chromium.launch({ args: ['--no-sandbox'] });
  const pg = await b.newPage({ viewport: { width: FW, height: FH + 120 },
                               deviceScaleFactor: DSF });

  for (const [slug] of SLIDES) {
    const src = `slides/wide/wide-offer-${slug}.html`;
    const tmp = `slides/wide/_tmp-${slug}.html`;
    // the cards are marked no-autofit because they are their own canvas; for
    // a slideshow they are meant to fill the frame, so the marker comes off
    fs.writeFileSync(tmp, fs.readFileSync(src, 'utf8')
      .replace('<!-- no-autofit: its own canvas. -->', ''));

    await pg.goto('file://' + path.resolve(tmp));
    await pg.waitForTimeout(200);
    const h = await pg.evaluate(() =>
      Math.round(document.querySelector('.wk').getBoundingClientRect().height));
    const s = Math.min((FW - 2 * MX) / PANEL, (FH - 2 * MY) / h, CAP);

    fs.writeFileSync(tmp, fs.readFileSync(tmp, 'utf8')
      .replace('</style>', `
/* The column keeps its width so nothing reflows, and scales about its centre
   so the slide's own centring still places it. */
.fit { display: flex; flex-direction: column; align-items: center;
       justify-content: center; width: ${PANEL}px; transform: scale(${s.toFixed(4)}); }
</style>`)
      .replace(/(<section class="slide[^"]*">)/, '$1\n<div class="fit">')
      .replace('</section>', '</div>\n</section>'));

    await pg.goto('file://' + path.resolve(tmp));
    await pg.waitForTimeout(300);
    // the slide element, not the viewport: the page carries a 24px margin
    await pg.locator('.slide').screenshot({ path: path.join(shots, slug + '.png') });
    fs.unlinkSync(tmp);
    console.log(slug.padEnd(12), 'h=' + h, 'scale=' + s.toFixed(3));
  }
  await b.close();

  const p = new pptxgen();
  p.layout = 'LAYOUT_16x9';
  p.title = 'The 90 days';
  for (const [slug, name] of SLIDES) {
    const s = p.addSlide();
    s.background = { color: 'F5F6F7' };
    s.addImage({ path: path.join(shots, slug + '.png'), x: 0, y: 0, w: 10, h: 5.625 });
    s.addNotes(name);
  }
  await p.writeFile({ fileName: 'exports/the-90-days.pptx' });
  console.log('wrote exports/the-90-days.pptx');
})();
