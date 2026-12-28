/* What the check scripts share: headless Chrome on a page of rack/, a rack that does not change under them,
   the mouse, and the list of results.

   Every check runs against fixture.json, a copy of the default rack as it was when the checks were written.
   The default rack in modules.js can change without breaking them. check.cjs looks at the real one once. */
const { chromium } = require('playwright-core');
const path = require('path');

const PAGE = 'file://' + path.resolve(__dirname, '../index.html');
const SHOTS = process.argv[2];
const STORE = 'modul.arcore.rack.v1';
const FIXTURE = require('./fixture.json');

const results = [];
function ok(name, pass, detail = '') {
  results.push(!!pass);
  console.log(`${pass ? 'ok  ' : 'FAIL'} ${name}${detail === '' ? '' : `  [${typeof detail === 'string' ? detail : JSON.stringify(detail)}]`}`);
}
const near = (a, b, tol) => Math.abs(a - b) <= tol;

/** What the checks do with a page: find a place on it, press it, wait, and photograph it. */
function on(page) {
  const box = sel => page.locator(sel).first().boundingBox();
  const centre = async sel => { const b = await box(sel); return [b.x + b.width / 2, b.y + b.height / 2]; };
  return {
    box, centre,
    shot: async (name, clip) => { if (SHOTS) await page.screenshot({ path: path.join(SHOTS, name + '.png'), clip }); },
    sleep: ms => page.waitForTimeout(ms),
    jack: (u, j) => centre(`.mod[data-u=${u}] .jk[data-j=${j}]`),
    /** Press at from, move to to, let go. held() runs before the button is let go. */
    async drag(from, to, steps = 12, held) {
      await page.mouse.move(...from);
      await page.mouse.down();
      await page.mouse.move(...to, { steps });
      await held?.();
      await page.mouse.up();
    },
  };
}

/** Run the checks in body, then report. The exit code is 1 when a check fails or the page logs an error.
    body gets the browser, a context whose first visit finds the fixture, a page of it, and the helpers below. */
async function run(body, { deviceScaleFactor } = {}) {
  // Headless Chrome only advances audio time with a null output device. It hides the scroll bars unless told not to.
  const browser = await chromium.launch({ channel: 'chrome', args: ['--autoplay-policy=no-user-gesture-required', '--disable-audio-output'], ignoreDefaultArgs: ['--hide-scrollbars'] });
  const context = await browser.newContext({ viewport: { width: 1500, height: 940 }, deviceScaleFactor });
  const errors = [], answers = [];
  /** Note the errors of a page, and answer its dialogs: yes, and for a prompt the next answer() or what it suggests. */
  const watch = p => {
    p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('pageerror', e => errors.push(`${e.message}\n${(e.stack || '').split('\n').slice(1, 3).join('\n')}`));
    p.on('requestfailed', r => errors.push('not loaded: ' + r.url()));
    p.on('dialog', d => d.accept(d.type() === 'prompt' ? answers.shift() ?? d.defaultValue() : undefined));
    return p;
  };
  const page = watch(await context.newPage());
  // Store the fixture once, from a file beside the rack. Do not use an init script: on a busy computer, a file:// page
  // that reads localStorage at its very start can get an empty storage of its own.
  await page.goto('file://' + path.join(__dirname, 'fixture.json'));
  await page.evaluate(([key, db]) => localStorage.setItem(key, db), [STORE, JSON.stringify({ current: FIXTURE.name, racks: { [FIXTURE.name]: FIXTURE } })]);
  await page.goto('about:blank');
  await body({
    browser, context, page, watch, ...on(page),
    answer: text => answers.push(text),
    rack: () => page.evaluate(() => JSON.parse(JSON.stringify(RACK.state.rack))),
    /** The modules of the rack that are selected: their u, sorted, with commas between. */
    selected: () => page.evaluate(() => (RACK.state.sel?.us || []).slice().sort().join()),
  });
  ok('no error in the console', errors.length === 0, errors.join(' | '));
  await browser.close();
  const failed = results.filter(x => !x).length;
  console.log(failed ? `\n${failed} of ${results.length} checks failed` : `\nall ${results.length} checks pass`);
  process.exit(failed ? 1 : 0);
}

module.exports = { PAGE, STORE, ok, near, on, run: (...args) => run(...args).catch(e => { console.error(e); process.exit(1); }) };
