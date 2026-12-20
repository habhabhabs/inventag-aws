#!/usr/bin/env node
/**
 * Accessibility, layout and keyboard checks for the built site, plus screenshots.
 *
 *   cd website && npm run build
 *   npm run serve:pages -- --port 4173 &   (serves build/ like GitHub Pages, under /inventag-aws/)
 *   npm run check:a11y -- [--base http://localhost:4173/inventag-aws] [--shots ../screenshots] [--quick] [--strict-locales]
 *
 * Needs Playwright with Chromium. Playwright is NOT a dependency of the site
 * (it would add ~200 MB of browsers); point NODE_PATH at an existing install,
 * e.g. `NODE_PATH=$(npm root -g) npm run check:a11y`, or `npm i -D playwright
 * && npx playwright install chromium` locally. axe-core IS a devDependency.
 *
 * Per page x theme (light, dark) x viewport (320, 390, 768, 1440):
 *   - axe-core: WCAG 2.0/2.1/2.2 A and AA rules plus best practices -> failures
 *   - text contrast >= 4.5:1 (>= 3:1 for large text) against the effective
 *     background, including syntax-highlighting tokens -> failures
 *   - no horizontal page scroll -> failure
 *   - targets: >= 24px everywhere (WCAG 2.5.8) -> failure; >= 44px on touch
 *     viewports (320, 390, 768) -> failure. Links inside sentences are exempt.
 *   - controls that are invisible until hover (opacity 0) -> failure
 *   - buttons and link pills without a >= 3:1 boundary (border or fill
 *     against what is behind them, WCAG 1.4.11) -> failure
 * Once per theme on desktop and phone:
 *   - every Tab stop shows a visible focus indicator
 *   - skip link appears on first Tab and moves focus to the content
 *   - landing copy button and code-block copy buttons work from the keyboard
 *   - theme toggle, version dropdown and the mobile menu work from the keyboard
 *   - the analytics banner is reachable, and Google Analytics is not requested
 *     before consent
 * Interaction states (added after the UX advisor review):
 *   - pressed state: pressing a control changes its look compared with hover
 *   - search: shows a loading state while the index loads (never "No results"
 *     first), keeps Tab inside the dialog, Escape closes it from any element
 *     and returns focus to the trigger
 *   - wide tables: an overflowing table is a focusable, named region with an
 *     edge cue; the row label stays in view after a full scroll
 *   - cookie banner on a phone: 150px or less, and it states the current choice
 *   - phone menu: Close stays at the same height on every level, focus is not
 *     lost when a section opens, the language button is in the header
 *   - phone menu, at 320, 390 and 768 px, in English and (when built) French:
 *     the version row sits under the header, names a version, is >= 44px, opens
 *     a list with every archived version plus the current one, every link is
 *     >= 44px, the open version is focused, Tab never reaches the covered menu,
 *     choosing an archive opens it and closes the drawer, the first link on the
 *     archived page leads back, no horizontal scroll, and axe is clean with the
 *     list open
 * Phone leftovers of the mobile memo (X-08, section 8 items 1, 2, 4, 5, 6, 8, 9, 10, 13):
 *   one assertion per item. An item in OPEN_PHONE_ITEMS is known to be open: its
 *   failure is a warning, and a pass prints "remove it from OPEN_PHONE_ITEMS".
 *   Any other item fails the run. `--only-phone-leftovers` runs only these.
 * And: no infinite animations with prefers-reduced-motion.
 * Scroll reveal and site v2 (site-v2-phase3.md): every page is revealed first
 *   (scrolled to the end and back) and must then have no element still waiting
 *   (.is-pending), so contrast is checked on the final text, not a faded one.
 *   `--only-site-v2` runs only the checks below:
 *   - reduced motion: no it-motion class, nothing waiting, no animation at all
 *   - JavaScript off: nothing transparent on the landing and 404 pages
 *   - hero: no motion at all (nothing in it animated or faded, no data-hero)
 *   - docs pages have no scroll reveal
 *   - Tab into a waiting tile shows it fully at once; a table-of-contents style
 *     jump and a fast flick never leave a waiting element in view
 *   - no table edge cue on a table that does not scroll (820 px); light theme
 *     code blocks have a light body
 *   - tablet header (768, 820 px), six languages: Docs link and language word
 *     visible, no overlap, no sideways scroll
 *   - 404 page under /fr/, /es/, /zh-Hans/, /zh-Hant/, /ja/: html lang and the
 *     version menu label follow the address's language (register X-14)
 * Exit code 1 if anything fails.
 */
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
let chromium;
try {
  ({chromium} = require('playwright'));
} catch {
  console.error('Playwright not found. See the header of this file (NODE_PATH=$(npm root -g)).');
  process.exit(2);
}
const AXE_PATH = require.resolve('axe-core/axe.min.js');

const arg = (name, def) => {
  const i = process.argv.indexOf(name);
  return i > -1 ? process.argv[i + 1] : def;
};
const BASE = arg('--base', 'http://localhost:4173/inventag-aws');
const SHOTS = arg('--shots', null);
const QUICK = process.argv.includes('--quick');
// --strict-locales: a locale that is not served is a failure, not "skipped" (an assembled build must have it).
const STRICT_LOCALES = process.argv.includes('--strict-locales');
const ONLY_PHONE = process.argv.includes('--only-phone-leftovers');
const ONLY_V2 = process.argv.includes('--only-site-v2');

// Archived versions, newest first (never hard-coded: the check survives every release).
const VERSIONS = JSON.parse(fs.readFileSync(new URL('../versions.json', import.meta.url), 'utf8'));
const PAGES = [
  ['landing', '/'],
  ['docs-overview', '/docs'],
  ['intro', '/docs/getting-started/introduction'],
  ['quick-start', '/docs/getting-started/quick-start'],
  ['status', '/docs/getting-started/status'],
  ['cli-guide-run-a-scan', '/docs/user-guides/cli-user-guide'],
  ['production-safety-read-only-access', '/docs/user-guides/production-safety'],
  ['track-changes', '/docs/architecture/state-management'],
  ['scan-multiple-accounts', '/docs/guides/scan-multiple-accounts'],
  ['troubleshooting', '/docs/guides/troubleshooting'],
  ['archived', `/docs/${VERSIONS[0]}/getting-started/quick-start`],
  ['not-found', '/this-page-does-not-exist'],
];
const VIEWPORTS = [
  ['320', {width: 320, height: 640}, 2, true],
  ['390', {width: 390, height: 844}, 3, true],
  ['768', {width: 768, height: 1024}, 2, true],
  ['1440', {width: 1440, height: 900}, 1, false],
];
const SHOT_PAGES = new Set(['landing', 'intro', 'quick-start', 'cli-guide-run-a-scan']);
const SHOT_VIEWPORTS = {'390': {width: 390, height: 844}, '1440': {width: 1440, height: 900}};

function auditInPage(isTouch) {
  const parse = (c) => {
    const m = c.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const p = m[1].split(/[ ,/]+/).filter(Boolean).map(Number);
    return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1};
  };
  const lum = ({r, g, b}) => {
    const f = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const ratio = (a, b) => {
    const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
    return (x + 0.05) / (y + 0.05);
  };
  const over = (top, bottom) => ({
    r: top.r * top.a + bottom.r * (1 - top.a),
    g: top.g * top.a + bottom.g * (1 - top.a),
    b: top.b * top.a + bottom.b * (1 - top.a),
    a: 1,
  });
  const backgrounds = (el) => {
    const layers = [];
    for (let n = el; n; n = n.parentElement) {
      const cs = getComputedStyle(n);
      const img = cs.backgroundImage;
      if (img && img.includes('gradient')) {
        const stops = [...img.matchAll(/rgba?\([^)]+\)/g)].map((m) => parse(m[0]));
        layers.push({stops});
        if (stops.every((s) => s.a === 1)) break;
      }
      const bg = parse(cs.backgroundColor);
      if (bg && bg.a > 0) {
        layers.push({stops: [bg]});
        if (bg.a === 1) break;
      }
    }
    let candidates = [{r: 255, g: 255, b: 255, a: 1}];
    const rootBg = parse(getComputedStyle(document.documentElement).backgroundColor);
    if (rootBg && rootBg.a === 1) candidates = [rootBg];
    for (const layer of layers.reverse()) {
      candidates = layer.stops.flatMap((s) => candidates.map((c) => over(s, c)));
    }
    return candidates;
  };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    if (r.width < 1 || r.height < 1 || cs.visibility === 'hidden' || cs.display === 'none') return false;
    if (cs.clip && cs.clip.startsWith('rect(0')) return false;
    for (let n = el; n; n = n.parentElement) if (parseFloat(getComputedStyle(n).opacity) === 0) return false;
    return true;
  };
  const fails = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode;
    if (!t.textContent.trim()) continue;
    const el = t.parentElement;
    if (!el || seen.has(el) || !visible(el)) continue;
    if (el.closest('svg, [aria-hidden="true"], .sr-only, noscript')) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    const fg = parse(cs.color);
    if (!fg) continue;
    const size = parseFloat(cs.fontSize);
    const weight = parseInt(cs.fontWeight, 10) || 400;
    const large = size >= 24 || (size >= 18.66 && weight >= 700);
    const min = large ? 3 : 4.5;
    let worst = Infinity;
    for (const bg of backgrounds(el)) worst = Math.min(worst, ratio(over(fg, bg), bg));
    if (worst < min) {
      fails.push({
        text: t.textContent.trim().slice(0, 50),
        ratio: Math.round(worst * 100) / 100,
        color: cs.color,
        where: typeof el.className === 'string' ? el.className.slice(0, 60) : el.tagName,
      });
    }
  }
  const small = [];
  const hidden = [];
  for (const el of document.querySelectorAll('a[href], button, [role="button"], summary, input, select, [tabindex="0"]')) {
    if (el.closest('[aria-hidden="true"], .navbar-sidebar:not(.navbar-sidebar--show *)')) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (el.matches('.sr-only, [class*="skipToContent"]')) continue;
    if (parseFloat(cs.opacity) === 0 && !el.closest('.hash-link')) {
      hidden.push(`${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') || el.innerText || '').trim().slice(0, 30)}" is invisible until hover`);
    }
    if (el.matches('a.hash-link, pre[tabindex]')) continue;
    const inline = cs.display === 'inline' && el.closest('p, li, td, th, blockquote, .admonition, .alert, .theme-doc-version-banner, figcaption, dd');
    if (inline) continue;
    const min = isTouch ? 44 : 24;
    if (r.height < min - 0.5 || r.width < min - 0.5) {
      small.push(`${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') || el.innerText || '').trim().slice(0, 30)}" ${Math.round(r.width)}x${Math.round(r.height)} (< ${min})`);
    }
  }
  // Buttons and link pills must be identifiable by their own boundary
  // (WCAG 1.4.11): a 1px+ border, or a fill, at >= 3:1 against what is behind.
  const boundary = [];
  const pills = document.querySelectorAll(
    '.button, button, [class*="cellLink"], .pagination-nav__link, .navbar__search-input, ' +
      '.navbar__item.dropdown > .navbar__link, .header-github-link, [class*="backToTopButton"]',
  );
  for (const el of pills) {
    if (!visible(el) || el.closest('[aria-hidden="true"]')) continue;
    // icon-only controls identified by their icon, and text-styled buttons
    if (el.matches('.clean-btn.menu__caret, .navbar__toggle, .navbar-sidebar__close, [class*="collapseSidebarButton"], [class*="expandButton"], .footer__button, .menu__link, .hash-link, .it-mnav__row, .it-tree__toggle')) continue;
    // the boundary can be the control's own border or fill, or the frame of a
    // tight wrapper (e.g. the prev/next grid, the mobile "On this page" box)
    const boundaryOf = (node) => {
      const cs = getComputedStyle(node);
      const behind = backgrounds(node.parentElement)[0];
      const own = parse(cs.backgroundColor);
      const fill = own && own.a > 0 ? over(own, behind) : behind;
      let b = ratio(fill, behind);
      for (const side of ['Top', 'Right', 'Bottom', 'Left']) {
        const w = parseFloat(cs[`border${side}Width`]);
        const c = parse(cs[`border${side}Color`]);
        if (w >= 1 && c && c.a > 0 && cs[`border${side}Style`] !== 'none') {
          b = Math.max(b, Math.min(ratio(over(c, behind), behind), 21));
        }
      }
      return b;
    };
    let best = boundaryOf(el);
    const er = el.getBoundingClientRect();
    for (let n = el.parentElement, i = 0; n && i < 2 && best < 3; n = n.parentElement, i++) {
      const nr = n.getBoundingClientRect();
      // only a wrapper that hugs the control counts (within 2px on three sides)
      const hugs = [er.left - nr.left, nr.right - er.right, er.top - nr.top].filter((d) => Math.abs(d) <= 2).length >= 2;
      if (hugs) best = Math.max(best, boundaryOf(n));
    }
    if (best < 3) {
      boundary.push(`${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') || el.innerText || '').trim().slice(0, 30)}" boundary ${Math.round(best * 100) / 100}:1`);
    }
  }
  return {
    boundary,
    contrast: fails,
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
    small,
    hidden,
  };
}

const hydrated = (page) => page.waitForSelector('html[data-has-hydrated="true"]', {timeout: 10000}).catch(() => {});

// Scroll reveal (src/clientModules/reveal.js): scroll to the end in screen steps and back,
// so every waiting element is shown, then report what is still waiting.
async function revealPage(page) {
  await page.evaluate(async () => {
    const pause = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let y = 0; y < document.documentElement.scrollHeight; y += Math.round(innerHeight * 0.8)) {
      window.scrollTo(0, y);
      await pause(60);
    }
    window.scrollTo(0, document.documentElement.scrollHeight);
    await pause(60);
    window.scrollTo(0, 0);
  });
  await page.waitForTimeout(500);
  return page.evaluate(() => document.querySelectorAll('.is-pending').length);
}

async function runAxe(page) {
  await page.addScriptTag({path: AXE_PATH});
  return page.evaluate(async () => {
    const r = await window.axe.run(document, {
      runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']},
      resultTypes: ['violations'],
    });
    return r.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.slice(0, 3).map((n) => n.target.join(' ')),
      count: v.nodes.length,
    }));
  });
}

const failures = [];
const warnings = [];
const fail = (s) => failures.push(s);

async function newContext(browser, {viewport, dpr = 1, mobile = false, theme, consent = 'denied', reducedMotion}) {
  const ctx = await browser.newContext({
    viewport,
    deviceScaleFactor: dpr,
    isMobile: mobile,
    hasTouch: mobile,
    colorScheme: theme,
    reducedMotion,
  });
  await ctx.addInitScript(
    ([t, c]) => {
      try {
        if (t) localStorage.setItem('theme', t);
        if (c) localStorage.setItem('inventag-analytics', c);
      } catch (e) {}
    },
    [theme, consent],
  );
  return ctx;
}

const browser = await chromium.launch();
const viewports = QUICK ? VIEWPORTS.filter(([n]) => n === '390' || n === '1440') : VIEWPORTS;

// Phone leftovers of the mobile memo (v121-mobile-version-selector.md section 8), register row X-08.
// Items 3, 7, 11 and 12 of that list are covered elsewhere or are not phone behaviour. The nine items:
//   1 Space opens the version row        2 a choice closes the drawer       4 one active row in the main menu
//   5 no bare "Versions"/"Languages" row 6 the language is visible          8 breadcrumbs stay within two rows
//   9 the title of an archived page starts on the first screen             10 Escape returns focus to the menu button
//  13 the active version shows on the page without opening the menu (the language is item 6)
// Items in this set are open (nobody fixed them): the assertion warns. The others fail the run.
const OPEN_PHONE_ITEMS = new Set([4, 6, 8, 9]);

const uniqLabels = (texts) => [...new Set(texts.map((t) => t.trim()).filter(Boolean))];

async function phoneLeftovers() {
  const item = (n, ok, what) => {
    if (OPEN_PHONE_ITEMS.has(n)) {
      if (ok) console.log(`phone item ${n}: passes now; remove it from OPEN_PHONE_ITEMS`);
      else warnings.push(`phone item ${n} (open, X-08): ${what}`);
    } else if (!ok) {
      fail(`phone item ${n}: ${what}`);
    }
  };
  const start = '/docs/getting-started/quick-start';
  const arch = VERSIONS[0]; // the newest archive; the archived page of item 9
  const drawerOpen = async (page) => (await page.locator('nav.navbar.navbar-sidebar--show').count()) > 0;
  const openDrawer = async (page) => {
    await page.locator('.navbar__toggle').click();
    await page.waitForSelector('.navbar-sidebar--show');
    await page.waitForTimeout(300);
  };

  // 390 px: items 1, 2, 4, 5, 6, 10
  {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme: 'light'});
    const page = await ctx.newPage();
    await page.goto(BASE + start, {waitUntil: 'networkidle'});
    await hydrated(page);
    await openDrawer(page);
    const ver = page.locator('.navbar-sidebar__ver');
    // 4: one active entry in the main menu (the same page may show twice, as a link and as a row)
    const currentLabels = uniqLabels(await page.locator('.navbar-sidebar [aria-current="page"], .navbar-sidebar .menu__link--active').allInnerTexts());
    item(4, currentLabels.length <= 1, `the drawer marks ${currentLabels.length} entries as current (${currentLabels.join(', ')}); expected at most 1`);
    // 5: "Versions" and "Languages" are not bare rows of the main menu; the version control has a caret
    const rows = (await page.locator('.it-mnav__row').allInnerTexts()).map((t) => t.trim());
    const bare = rows.filter((t) => /^(versions?|languages?)$/i.test(t));
    const caret = await page.locator('.navbar-sidebar__ver .navbar-sidebar__ver-caret').count();
    item(5, bare.length === 0 && caret === 1, `bare rows: ${bare.join(', ') || 'none'}; version caret: ${caret}`);
    // 6: the current language is visible on the button (its accessible name already names it)
    const langText = (await page.locator('.navbar-sidebar__lang').innerText().catch(() => '')).trim();
    item(6, /english/i.test(langText), `the language button shows "${langText}", not the current language`);
    if (await ver.count()) {
      // 1: Space and Enter open the version list
      await ver.focus();
      await page.keyboard.press('Space');
      await page.waitForTimeout(200);
      const bySpace = (await page.locator('.it-mver').count()) > 0;
      item(1, bySpace, 'Space on the version row did not open the list');
      await page.keyboard.press('Escape');
      await page.waitForTimeout(150);
      await ver.focus();
      await page.keyboard.press('Enter');
      await page.waitForTimeout(200);
      item(1, (await page.locator('.it-mver').count()) > 0, 'Enter on the version row did not open the list');
      // 2: a choice made with the keyboard closes the drawer
      await page.locator('.it-mver a:not([aria-current])').first().focus();
      await page.keyboard.press('Enter');
      await page.waitForURL(/\/docs\/\d+\.\d+\.\d+\//, {timeout: 10000}).catch(() => {});
      await page.waitForTimeout(300);
      item(2, !(await drawerOpen(page)), 'the drawer is still open after choosing an archived version with the keyboard');
      // 10: after a link was followed, reopening the drawer and pressing Escape returns focus to the menu button
      await openDrawer(page);
      await page.keyboard.press('Escape');
      await page.waitForTimeout(200);
      const where = await page.evaluate(() => {
        const a = document.activeElement;
        return !a || a === document.body ? 'body' : a.classList.contains('navbar__toggle') ? 'toggle' : a.tagName.toLowerCase();
      });
      item(10, where === 'toggle', `after Escape closed the drawer, focus is on ${where}, not on the menu button`);
    } else {
      fail('phone items 1, 2, 10: no version row (.navbar-sidebar__ver) in the drawer');
    }
    await ctx.close();
  }

  // 320 px: item 8, then item 13 on the same page
  {
    const ctx = await newContext(browser, {viewport: {width: 320, height: 640}, dpr: 2, mobile: true, theme: 'light'});
    const page = await ctx.newPage();
    await page.goto(BASE + start, {waitUntil: 'networkidle'});
    await hydrated(page);
    const crumbs = await page.locator('.theme-doc-breadcrumbs').first().boundingBox();
    const height = crumbs ? Math.round(crumbs.height) : 0;
    item(8, height > 0 && height <= 88, `the breadcrumbs are ${height} px high (more than two 44 px rows)`);
    // 13: the active version shows on the page itself, outside the drawer (the version badge)
    const visibleOutside = await page.evaluate(() => {
      const shown = (el) => {
        const r = el.getBoundingClientRect();
        const cs = getComputedStyle(el);
        return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none';
      };
      return [...document.querySelectorAll('nav.navbar *, .theme-doc-version-badge, .theme-doc-version-banner')]
        .filter((el) => !el.closest('.navbar-sidebar') && shown(el))
        .map((el) => [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' '))
        .join(' ');
    });
    item(13, /v\d+\.\d+\.\d+/.test(visibleOutside), 'no version number is visible on the page without opening the menu');
    await ctx.close();
  }

  // 320 x 568: item 9, an archived page
  {
    const ctx = await newContext(browser, {viewport: {width: 320, height: 568}, dpr: 2, mobile: true, theme: 'light'});
    const page = await ctx.newPage();
    const res = await page.goto(`${BASE}/docs/${arch}${start.replace('/docs', '')}`, {waitUntil: 'networkidle'});
    if (!res || res.status() !== 200) fail(`phone item 9: the archived page v${arch} answered ${res ? res.status() : 'nothing'}`);
    await hydrated(page);
    const h1 = await page.locator('main h1').first().boundingBox();
    if (res && res.status() === 200) item(9, !!h1 && h1.y < 568, `the title of the archived page v${arch} starts at y = ${h1 ? Math.round(h1.y) : 'none'}, below the first screen (568 px)`);
    await ctx.close();
  }
}

function report() {
  const uniq = (a) => [...new Set(a)];
  if (warnings.length) {
    console.log(`Warnings (${uniq(warnings).length}):`);
    uniq(warnings).slice(0, 60).forEach((w) => console.log('  ' + w));
  }
  console.log(`Pages: ${PAGES.length}, viewports: ${viewports.map((v) => v[0]).join('/')}, themes: light/dark`);
  console.log(`\nFailures (${uniq(failures).length}):`);
  uniq(failures).forEach((f) => console.log('  ' + f));
  if (!failures.length) console.log('  none');
  process.exit(failures.length ? 1 : 0);
}

if (ONLY_PHONE) {
  await phoneLeftovers();
  await browser.close();
  report();
}

// 7. site v2: scroll reveal, hero, code and table cues, tablet header, 404 language (X-14)
async function siteV2Checks() {
  const opacity0 = (sel) => `[...document.querySelectorAll('${sel}')].filter((e) => parseFloat(getComputedStyle(e).opacity) < 1).length`;
  const served = async (page, locale, tag) => {
    const res = await page.goto(BASE + locale + '/docs', {waitUntil: 'domcontentloaded'});
    if (res && res.status() === 200) return true;
    if (STRICT_LOCALES) fail(`${tag}: no ${locale.slice(1)} build is served (--strict-locales)`);
    else console.log(`${tag}: skipped: no ${locale.slice(1)} build`);
    return false;
  };

  // 7a. reduced motion: nothing waits, nothing animates (finite animations included)
  {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme: 'dark', reducedMotion: 'reduce'});
    const page = await ctx.newPage();
    for (const p of ['/', '/this-page-does-not-exist']) {
      await page.goto(BASE + p, {waitUntil: 'networkidle'});
      await hydrated(page);
      const r = await page.evaluate(`({motion: document.documentElement.classList.contains('it-motion'), waiting: document.querySelectorAll('.is-pending').length,
        anim: document.getAnimations().filter((a) => a.playState === 'running').length, faded: ${opacity0('[data-reveal]')}})`);
      if (r.motion || r.waiting || r.anim || r.faded) fail(`reduced motion ${p}: it-motion ${r.motion}, waiting ${r.waiting}, running animations ${r.anim}, faded ${r.faded}`);
    }
    // a change to reduce while the page is open shows everything at once
    await ctx.close();
    const ctx2 = await newContext(browser, {viewport: {width: 1440, height: 900}, theme: 'light'});
    const page2 = await ctx2.newPage();
    await page2.goto(BASE + '/', {waitUntil: 'networkidle'});
    await hydrated(page2);
    const before = await page2.evaluate(() => document.querySelectorAll('.is-pending').length);
    if (!before) fail('motion: no element waits below the fold on the landing page (scroll reveal is not active)');
    await page2.emulateMedia({reducedMotion: 'reduce'});
    await page2.waitForTimeout(200);
    const after = await page2.evaluate(() => document.querySelectorAll('.is-pending').length);
    if (after) fail(`reduced motion switched on while open: ${after} element(s) still waiting`);
    await ctx2.close();
  }

  // 7b. JavaScript off: nothing transparent
  {
    const ctx = await browser.newContext({viewport: {width: 1440, height: 900}, javaScriptEnabled: false});
    const page = await ctx.newPage();
    for (const p of ['/', '/this-page-does-not-exist', '/docs/getting-started/quick-start']) {
      await page.goto(BASE + p, {waitUntil: 'load'});
      const n = await page.evaluate(`[...document.querySelectorAll('main *')].filter((e) => parseFloat(getComputedStyle(e).opacity) < 1 && e.getBoundingClientRect().height > 0 && !e.closest('.hash-link')).length`);
      if (n) fail(`JavaScript off ${p}: ${n} element(s) transparent`);
    }
    await ctx.close();
  }

  // 7c. hero, docs pages, focus, jump, flick (motion on)
  {
    const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme: 'dark'});
    const page = await ctx.newPage();
    await page.goto(BASE + '/', {waitUntil: 'commit'});
    await page.waitForSelector('h1');
    // the hero has no motion at all: nothing in it is animated or faded, and nothing is marked data-hero
    const hero = await page.evaluate(() => {
      const box = document.querySelector('main header');
      const all = box ? [box, ...box.querySelectorAll('*')] : [];
      return {
        found: !!box,
        animated: all.filter((e) => e.getAnimations().length).length,
        faded: all.filter((e) => parseFloat(getComputedStyle(e).opacity) < 1 && !e.closest('.sr-only')).length,
        marks: document.querySelectorAll('[data-hero]').length,
      };
    });
    if (!hero.found) fail('hero: no hero header found on the landing page');
    if (hero.animated || hero.faded || hero.marks) fail(`hero: must have no motion; animated ${hero.animated}, faded ${hero.faded}, data-hero marks ${hero.marks}`);
    await page.waitForLoadState('networkidle');
    await hydrated(page);
    // focus inside a waiting tile: fully visible within 50 ms
    const focus = await page.evaluate(async () => {
      const w = [...document.querySelectorAll('[data-reveal].is-pending')].find((x) => x.querySelector('a, button'));
      if (!w) return 'none';
      w.querySelector('a, button').focus();
      await new Promise((r) => setTimeout(r, 50));
      return parseFloat(getComputedStyle(w).opacity);
    });
    if (focus === 'none') fail('focus: no waiting tile with a link to test');
    else if (focus < 1) fail(`focus: a focused waiting tile is at opacity ${focus} after 50 ms (must be 1)`);
    // a jump of more than a screen: nothing in view still waits after 100 ms
    await page.goto(BASE + '/', {waitUntil: 'networkidle'});
    await hydrated(page);
    const jump = await page.evaluate(async () => {
      window.scrollTo(0, Math.round(document.documentElement.scrollHeight / 2));
      await new Promise((r) => setTimeout(r, 100));
      return [...document.querySelectorAll('[data-reveal]')].filter((e) => {
        const r = e.getBoundingClientRect();
        return r.top < innerHeight && r.bottom > 0 && parseFloat(getComputedStyle(e).opacity) < 1;
      }).length;
    });
    if (jump) fail(`jump: ${jump} element(s) in view not fully shown 100 ms after a jump to the middle of the landing page`);
    for (const p of ['/docs/getting-started/quick-start', '/docs']) {
      await page.goto(BASE + p, {waitUntil: 'networkidle'});
      await hydrated(page);
      const n = await page.evaluate(() => document.querySelectorAll('[data-reveal], .is-pending, [data-hero]').length);
      if (n) fail(`docs page ${p}: ${n} scroll reveal mark(s); docs pages have none`);
    }
    await ctx.close();
  }
  {
    // fast flick at 390: no element under opacity 0.5 in the reading band, on any frame
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme: 'dark'});
    const page = await ctx.newPage();
    await page.goto(BASE + '/', {waitUntil: 'networkidle'});
    await hydrated(page);
    await page.waitForTimeout(500);
    const r = await page.evaluate(async () => {
      const H = document.documentElement.scrollHeight - innerHeight;
      let frames = 0;
      let blank = 0;
      await new Promise((done) => {
        let t0 = 0;
        const step = (t) => {
          if (!t0) t0 = t;
          const y = Math.min(H, ((t - t0) / 1000) * 3700);
          window.scrollTo(0, y);
          frames++;
          const bad = [...document.querySelectorAll('[data-reveal]')].some((e) => {
            const b = e.getBoundingClientRect();
            return b.height > 60 && b.bottom > 120 && b.top < innerHeight - 120 && parseFloat(getComputedStyle(e).opacity) < 0.5;
          });
          if (bad) blank++;
          if (y < H) requestAnimationFrame(step);
          else done();
        };
        requestAnimationFrame(step);
      });
      return {frames, blank};
    });
    if (r.blank) fail(`fast flick (3700 px/s, 390 px): ${r.blank} of ${r.frames} frames show a waiting element in view`);
    await ctx.close();
  }

  // 7d. tables at 820 px: a cue only on a table that scrolls; light code blocks have a light body
  {
    const ctx = await newContext(browser, {viewport: {width: 820, height: 1180}, dpr: 1, mobile: true, theme: 'light'});
    const page = await ctx.newPage();
    await page.goto(BASE + '/docs/reference/cli', {waitUntil: 'networkidle'});
    await hydrated(page);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(400);
    const t = await page.evaluate(() => [...document.querySelectorAll('.table-frame')].filter((f) => {
      const sc = f.querySelector('.table-scroll');
      return f.querySelector('.table-frame__edge') && !(sc.scrollWidth > sc.clientWidth + 1);
    }).length);
    if (t) fail(`tables 820 px: ${t} edge cue(s) on tables that do not scroll`);
    const code = await page.evaluate(() => {
      const pre = document.querySelector('.theme-code-block pre');
      const m = getComputedStyle(pre).backgroundColor.match(/\d+/g).map(Number);
      return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) / 255;
    });
    if (code < 0.7) fail(`light theme: a code block body is dark (luminance ${code.toFixed(2)})`);
    await ctx.close();
  }

  // 7e. tablet header in six languages
  for (const locale of ['', '/fr', '/es', '/zh-Hans', '/zh-Hant', '/ja']) {
    for (const w of [768, 820]) {
      const tag = `tablet header ${locale ? locale.slice(1) : 'en'} ${w}px`;
      const ctx = await newContext(browser, {viewport: {width: w, height: 1024}, dpr: 1, mobile: true, theme: 'light'});
      const page = await ctx.newPage();
      if (locale && !(await served(page, locale, tag))) {
        await ctx.close();
        continue;
      }
      for (const p of ['/', '/docs/reference/cli']) {
        await page.goto(BASE + locale + p, {waitUntil: 'networkidle'});
        await hydrated(page);
        await page.evaluate(() => document.fonts.ready);
        const r = await page.evaluate(() => {
          const vis = (e) => !!e && e.getBoundingClientRect().width > 0 && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden';
          const items = [...document.querySelectorAll('.navbar__inner a, .navbar__inner button')].filter((e) => vis(e) && e.getBoundingClientRect().top < 60 && !e.closest('.dropdown__menu'));
          let overlap = 0;
          for (let i = 0; i < items.length; i++)
            for (let j = i + 1; j < items.length; j++) {
              const a = items[i].getBoundingClientRect();
              const b = items[j].getBoundingClientRect();
              if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) overlap++;
            }
          const docs = document.querySelector('.navbar__items:not(.navbar__items--right) > .nav-ico-docs');
          const lang = document.querySelector('.navbar__items--right > .dropdown:has([class*="iconLanguage"]) > .navbar__link');
          return {docs: vis(docs), lang: vis(lang) && lang.textContent.trim().length > 1, tall: items.filter((e) => e.getBoundingClientRect().height > 50).length, overlap, hscroll: document.documentElement.scrollWidth > innerWidth};
        });
        if (!r.docs || !r.lang || r.overlap || r.tall || r.hscroll) fail(`${tag} ${p}: Docs link ${r.docs}, language word ${r.lang}, overlaps ${r.overlap}, wrapped ${r.tall}, sideways scroll ${r.hscroll}`);
      }
      await ctx.close();
    }
  }

  // 7f. X-14: the 404 page under a language path speaks that language
  for (const locale of ['fr', 'es', 'zh-Hans', 'zh-Hant', 'ja']) {
    const tag = `404 /${locale}/ (X-14)`;
    const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme: 'light'});
    const page = await ctx.newPage();
    if (!(await served(page, '/' + locale, tag))) {
      await ctx.close();
      continue;
    }
    await page.goto(`${BASE}/${locale}/this-page-does-not-exist`, {waitUntil: 'networkidle'});
    await hydrated(page);
    await page.waitForTimeout(500);
    const label = JSON.parse(fs.readFileSync(new URL(`../i18n/${locale}/docusaurus-plugin-content-docs/current.json`, import.meta.url), 'utf8'))['version.label'].message;
    const r = await page.evaluate(() => ({
      lang: document.documentElement.getAttribute('lang'),
      version: [...document.querySelectorAll('.navbar__item.dropdown > .navbar__link')].map((e) => e.textContent.trim()),
    }));
    if (r.lang !== locale) fail(`${tag}: html lang is "${r.lang}", expected "${locale}"`);
    if (!r.version.includes(label)) fail(`${tag}: version menu label is ${JSON.stringify(r.version)}, expected "${label}"`);
    await ctx.close();
  }
}

if (ONLY_V2) {
  await siteV2Checks();
  await browser.close();
  report();
}


// 1. page sweep
for (const [vName, viewport, dpr, touch] of viewports) {
  for (const theme of ['light', 'dark']) {
    const ctx = await newContext(browser, {viewport, dpr, mobile: touch, theme});
    const page = await ctx.newPage();
    for (const [pName, p] of PAGES) {
      const res = await page.goto(BASE + p, {waitUntil: 'networkidle'});
      const expect404 = pName === 'not-found';
      if (!res || (res.status() >= 400 && !expect404)) {
        fail(`${pName}: HTTP ${res && res.status()}`);
        continue;
      }
      await hydrated(page);
      // layout settles once the fonts are in; tables set their scroll state then
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(400);
      const tag = `${pName} [${vName}, ${theme}]`;
      const waiting = await revealPage(page);
      if (waiting) fail(`${tag}: ${waiting} element(s) still waiting to be revealed after scrolling the whole page`);
      const r = await page.evaluate(auditInPage, touch);
      for (const f of r.contrast) fail(`${tag} contrast ${f.ratio}:1 "${f.text}" (${f.color}; ${f.where})`);
      if (r.scrollWidth > r.clientWidth) fail(`${tag} horizontal scroll: ${r.scrollWidth} > ${r.clientWidth}`);
      r.small.forEach((s) => fail(`${tag} target size: ${s}`));
      r.hidden.forEach((s) => fail(`${tag} ${s}`));
      r.boundary.forEach((s) => fail(`${tag} control ${s} (< 3:1, WCAG 1.4.11)`));
      for (const v of await runAxe(page)) {
        fail(`${tag} axe ${v.id} (${v.impact}, ${v.count}x): ${v.help} -> ${v.nodes.join(' | ')}`);
      }
    }
    await ctx.close();
  }
}

// 2. screenshots (consent already decided, so the banner does not cover content; pages revealed first)
if (SHOTS) {
  fs.mkdirSync(SHOTS, {recursive: true});
  for (const [vName, viewport] of Object.entries(SHOT_VIEWPORTS)) {
    for (const theme of ['light', 'dark']) {
      const mobile = vName === '390';
      const ctx = await newContext(browser, {viewport, dpr: mobile ? 3 : 2, mobile, theme});
      const page = await ctx.newPage();
      for (const [pName, p] of PAGES.filter(([n]) => SHOT_PAGES.has(n))) {
        await page.goto(BASE + p, {waitUntil: 'networkidle'});
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({path: path.join(SHOTS, `${pName}-${theme}-${viewport.width}x${viewport.height}.png`)});
      }
      await ctx.close();
    }
  }
}

// 3. keyboard and behaviour
for (const theme of ['light', 'dark']) {
  // desktop
  {
    const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme});
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write']);
    const page = await ctx.newPage();
    for (const p of ['/', '/docs/getting-started/quick-start']) {
      await page.goto(BASE + p, {waitUntil: 'networkidle'});
      for (let i = 0; i < 40; i++) {
        await page.keyboard.press('Tab');
        const f = await page.evaluate(() => {
          const el = document.activeElement;
          if (!el || el === document.body) return null;
          const cs = getComputedStyle(el);
          const ring = (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2) || (cs.boxShadow && cs.boxShadow !== 'none');
          return {ring, label: `${el.tagName.toLowerCase()} "${(el.getAttribute('aria-label') || el.innerText || '').trim().slice(0, 30)}"`};
        });
        if (f && !f.ring) fail(`focus not visible [${theme}] ${p}: ${f.label}`);
      }
    }
    // skip link
    await page.goto(BASE + '/docs/getting-started/quick-start', {waitUntil: 'networkidle'});
    await page.keyboard.press('Tab');
    const skip = await page.evaluate(() => {
      const el = document.activeElement;
      const r = el.getBoundingClientRect();
      return {text: el.textContent.trim(), visible: r.width > 1 && r.top >= 0 && r.top < 100};
    });
    if (!/skip/i.test(skip.text) || !skip.visible) fail(`skip link not first or not visible [${theme}]: "${skip.text}"`);
    await page.keyboard.press('Enter');
    await page.keyboard.press('Tab');
    const afterSkip = await page.evaluate(() => !!document.activeElement.closest('main, [id="__docusaurus_skipToContent_fallback"]'));
    if (!afterSkip) fail(`skip link does not move focus into the content [${theme}]`);
    // landing copy button
    await page.goto(BASE + '/', {waitUntil: 'networkidle'});
    await hydrated(page);
    const copyBtn = page.getByRole('button', {name: /copy all/i});
    await copyBtn.focus();
    await page.keyboard.press('Enter');
    await page.waitForTimeout(200);
    const status = await page.locator('[role="status"]').first().textContent();
    const clip = await page.evaluate(() => navigator.clipboard.readText());
    if (!/copied/i.test(status || '')) fail(`landing copy button: no "Copied" status [${theme}]`);
    if (!clip.startsWith('python3 -m venv .venv') || clip.includes('$ ')) {
      fail(`landing copy button copied the wrong text [${theme}]: ${JSON.stringify(clip.slice(0, 60))}`);
    }
    // code block copy button
    await page.goto(BASE + '/docs/getting-started/installation', {waitUntil: 'networkidle'});
    await hydrated(page);
    const codeCopy = page.getByRole('button', {name: 'Copy code to clipboard'}).first();
    await codeCopy.focus();
    await page.keyboard.press('Enter');
    await page.waitForTimeout(200);
    const clip2 = await page.evaluate(() => navigator.clipboard.readText());
    if (!clip2.includes('pipx install inventag-aws')) fail(`code block copy button did not copy the block [${theme}]`);
    // theme toggle: Docusaurus 3.10 cycles system -> light -> dark, so check
    // that the button's state (its label) changes, not only data-theme
    await hydrated(page);
    const toggle = page.locator('[class*="colorModeToggle"] button');
    const before = await toggle.getAttribute('aria-label');
    await toggle.focus();
    await page.keyboard.press('Enter');
    await page.waitForTimeout(150);
    const after = await toggle.getAttribute('aria-label');
    if (before === after) fail(`theme toggle does not respond to Enter [${theme}]`);
    // version dropdown
    await page.reload({waitUntil: 'networkidle'});
    await hydrated(page);
    // Docusaurus shows the version dropdown only when there are archived versions
    const dd = page.locator('.navbar__item.dropdown > .navbar__link').first();
    if ((await dd.count()) > 0) {
      await dd.focus();
      await page.keyboard.press('Enter');
      await page.waitForTimeout(150);
      await page.keyboard.press('Tab');
      const inMenu = await page.evaluate(() => !!document.activeElement.closest('.dropdown__menu'));
      if (!inMenu) fail(`version dropdown: Tab after Enter does not reach the menu [${theme}]`);
    }
    await ctx.close();
  }
  // phone: mobile menu
  {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 3, mobile: true, theme});
    const page = await ctx.newPage();
    await page.goto(BASE + '/docs/getting-started/quick-start', {waitUntil: 'networkidle'});
    await hydrated(page);
    const toggle = page.getByRole('button', {name: /toggle navigation bar/i});
    await toggle.focus();
    await page.keyboard.press('Enter');
    await page.waitForTimeout(400);
    const open = await page.evaluate(() => document.querySelector('.navbar-sidebar--show') !== null);
    if (!open) fail(`mobile menu does not open from the keyboard [${theme}]`);
    const links = await page.locator('.navbar-sidebar .menu__link').count();
    if (links < 5) fail(`mobile menu has only ${links} links [${theme}]`);
    await page.keyboard.press('Escape');
    await ctx.close();
  }
}

// 4. analytics: banner shows on first visit, no Google request before consent
{
  const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme: 'light', consent: null});
  const page = await ctx.newPage();
  const ga = [];
  page.on('request', (r) => /googletagmanager|google-analytics/.test(r.url()) && ga.push(r.url()));
  await page.goto(BASE + '/', {waitUntil: 'networkidle'});
  const banner = await page.locator('.consent-banner').count();
  if (!banner) fail('analytics banner not shown on first visit');
  for (const r of [await page.evaluate(auditInPage, false)]) r.boundary.forEach((b) => fail(`banner control ${b}`));
  for (const v of await runAxe(page)) fail(`landing with banner: axe ${v.id}: ${v.help} -> ${v.nodes.join(' | ')}`);
  await page.goto(BASE + '/docs/getting-started/quick-start', {waitUntil: 'networkidle'});
  if (ga.length) fail(`Google Analytics requested before consent: ${ga[0]}`);
  await page.getByRole('button', {name: 'Just the essentials'}).click();
  await page.goto(BASE + '/docs', {waitUntil: 'networkidle'});
  if (ga.length) fail('Google Analytics requested after "Just the essentials"');
  await page.getByRole('button', {name: 'Cookie preferences'}).click();
  await page.waitForTimeout(100);
  const focused = await page.evaluate(() => !!document.activeElement.closest('.consent-banner'));
  if (!focused) fail('"Cookie preferences" does not move focus to the banner');
  const named = await page.evaluate(() => /google|analytics 4/i.test(document.querySelector('.consent-banner')?.textContent || ''));
  if (named) fail('cookie banner names the analytics vendor (keep that on /privacy)');
  // allow, then withdraw: GA loads once, then cookies are cleared
  await page.getByRole('button', {name: 'Allow analytics'}).click();
  await page.waitForTimeout(800);
  if (!ga.length) fail('Google Analytics not loaded after "Allow analytics"');
  await page.context().addCookies([{name: '_ga', value: 'GA1.1.test', domain: new URL(page.url()).hostname, path: '/'}]);
  await page.getByRole('button', {name: 'Cookie preferences'}).click();
  await page.getByRole('button', {name: 'Just the essentials'}).click();
  const left = (await page.context().cookies()).filter((c) => c.name === '_ga' || c.name.startsWith('_ga_'));
  if (left.length) fail(`_ga cookies left after withdrawing consent: ${left.map((c) => c.name).join(', ')}`);
  // the close button counts as essentials only
  await page.evaluate(() => localStorage.removeItem('inventag-analytics'));
  await page.reload({waitUntil: 'networkidle'});
  await page.getByRole('button', {name: /close and keep just the essential/i}).click();
  const stored = await page.evaluate(() => localStorage.getItem('inventag-analytics'));
  if (stored !== 'denied') fail(`closing the banner stored "${stored}", expected "denied"`);
  await ctx.close();
}

// 6. interaction states
{
  // 6a. pressed state (desktop, mouse)
  for (const theme of ['light', 'dark']) {
    const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme});
    const page = await ctx.newPage();
    const probes = [
      ['/', '.button--primary'],
      ['/', '[class*="copyButton"]'],
      ['/docs/getting-started/quick-start', '.it-listen__btn'],
      ['/docs/getting-started/quick-start', '.it-searchbtn'],
      ['/docs/getting-started/quick-start', '[class*="colorModeToggle"] button'],
      ['/docs/getting-started/quick-start', '.it-mnav__row'],
      ['/docs/getting-started/quick-start', '.theme-code-block button'],
      ['/docs/getting-started/quick-start', '.pagination-nav__link'],
      ['/docs/getting-started/quick-start', '.table-of-contents__link'],
      ['/docs/getting-started/quick-start', '.footer__link-item'],
      ['/docs/getting-started/quick-start', '.breadcrumbs__link'],
    ];
    const look = (el) => {
      const cs = getComputedStyle(el);
      return [cs.backgroundColor, cs.borderTopColor, cs.transform, cs.boxShadow, cs.color].join('|');
    };
    let lastPath = null;
    for (const [p, sel] of probes) {
      if (p !== lastPath) {
        await page.goto(BASE + p, {waitUntil: 'networkidle'});
        await hydrated(page);
        lastPath = p;
      }
      const loc = page.locator(sel).first();
      if (!(await loc.count())) {
        fail(`pressed state [${theme}]: no element for ${sel} on ${p}`);
        continue;
      }
      await loc.scrollIntoViewIfNeeded();
      const box = await loc.boundingBox();
      if (!box) continue;
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.waitForTimeout(220);
      const hover = await loc.evaluate(look);
      await page.mouse.down();
      await page.waitForTimeout(40);
      const pressed = await loc.evaluate(look);
      await page.mouse.move(2, 2);
      await page.mouse.up();
      await page.waitForTimeout(50);
      if (hover === pressed) fail(`pressed state [${theme}]: ${sel} looks the same pressed as hovered`);
      if (/\.button--primary/.test(sel)) {
        const c = await loc.evaluate((el) => getComputedStyle(el).backgroundColor);
        if (c !== 'rgb(224, 79, 51)') fail(`primary button fill changed on press [${theme}]: ${c}`);
      }
    }
    await ctx.close();
  }

  // 6b. search: loading state, focus trap, Escape
  for (const theme of ['light', 'dark']) {
    for (const phone of [false, true]) {
      const ctx = await newContext(browser, {
        viewport: phone ? {width: 390, height: 844} : {width: 1440, height: 900},
        dpr: phone ? 3 : 1,
        mobile: phone,
        theme,
      });
      const page = await ctx.newPage();
      const tag = `[${phone ? '390' : '1440'}, ${theme}]`;
      await page.route('**/search-index.json*', async (route) => {
        await new Promise((r) => setTimeout(r, 1500));
        await route.continue();
      });
      await page.goto(BASE + '/docs/getting-started/quick-start', {waitUntil: 'networkidle'});
      await hydrated(page);
      await page.locator('.it-searchbtn').click();
      await page.waitForSelector('.it-search__input');
      await page.keyboard.type('accounts');
      let sawNoResults = false;
      let sawLoading = false;
      for (let i = 0; i < 12; i++) {
        const text = await page.locator('.it-search__body').innerText();
        if (/no results|aucun r|sin resultados|没有|沒有/i.test(text)) sawNoResults = true;
        if (/loading|searching/i.test(text)) sawLoading = true;
        if (await page.locator('.it-search__hit[role="option"]').count()) break;
        await page.waitForTimeout(250);
      }
      if (sawNoResults) fail(`search ${tag}: shows "No results" while the index is still loading`);
      if (!sawLoading) fail(`search ${tag}: no loading state while the index loads`);
      await page.waitForSelector('[role="option"]', {timeout: 8000}).catch(() => fail(`search ${tag}: no results for "accounts"`));
      let left = 0;
      for (let i = 0; i < 14; i++) {
        await page.keyboard.press('Tab');
        const inside = await page.evaluate(() => !!document.activeElement.closest('.it-search__dialog'));
        if (!inside) left++;
      }
      if (left) fail(`search ${tag}: Tab left the dialog ${left} times in 14 presses`);
      const seeAll = page.locator('.it-search__foot a');
      if (await seeAll.count()) await seeAll.focus();
      await page.keyboard.press('Escape');
      await page.waitForTimeout(150);
      if (await page.locator('.it-search__dialog').count()) fail(`search ${tag}: Escape did not close the dialog from "See all results"`);
      const back = await page.evaluate(() => document.activeElement && document.activeElement.classList.contains('it-searchbtn'));
      if (!back) fail(`search ${tag}: focus did not return to the search button after Escape`);
      if (phone) {
        await page.locator('.it-searchbtn').click();
        const close = await page.locator('.it-search__esc').boundingBox();
        if (!close || close.width < 43.5 || close.height < 43.5) fail(`search ${tag}: close button is ${close && Math.round(close.width)}x${close && Math.round(close.height)}, expected 44x44`);
      }
      await ctx.close();
    }
  }

  // 6c. wide tables on a phone
  for (const theme of ['light', 'dark']) {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme});
    const page = await ctx.newPage();
    await page.goto(BASE + '/docs/reference/cli', {waitUntil: 'networkidle'});
    await hydrated(page);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(600);
    const r = await page.evaluate(() => {
      const out = {overflowing: 0, bad: [], noCue: 0, noLabelAfter: []};
      for (const sc of document.querySelectorAll('.table-scroll')) {
        if (sc.scrollWidth <= sc.clientWidth + 1) continue;
        out.overflowing++;
        if (sc.getAttribute('tabindex') !== '0' || sc.getAttribute('role') !== 'group' || !sc.getAttribute('aria-label')) out.bad.push('unnamed or not focusable');
        const frame = sc.parentElement;
        if (!frame.querySelector('.table-frame__edge--end')) out.noCue++;
      }
      return out;
    });
    if (!r.overflowing) fail(`tables [390, ${theme}]: expected overflowing tables on the CLI reference`);
    if (r.bad.length) fail(`tables [390, ${theme}]: ${r.bad.length} overflowing table(s) are not a focusable, named region`);
    if (r.noCue) fail(`tables [390, ${theme}]: ${r.noCue} overflowing table(s) show no edge cue at rest`);
    const after = await page.evaluate(async () => {
      const sc = [...document.querySelectorAll('.table-scroll')].find((e) => e.scrollWidth > e.clientWidth + 1);
      if (!sc) return null;
      sc.scrollLeft = sc.scrollWidth;
      await new Promise((r) => setTimeout(r, 150));
      const cell = sc.querySelector('tbody td:first-child');
      const cr = cell.getBoundingClientRect();
      const sr = sc.getBoundingClientRect();
      return {labelVisible: cr.left >= sr.left - 1 && cr.right <= sr.right + 1, startEdge: !!sc.parentElement.querySelector('.table-frame__edge--start'), endEdge: !!sc.parentElement.querySelector('.table-frame__edge--end')};
    });
    if (after && !after.labelVisible) fail(`tables [390, ${theme}]: row label scrolled out of view`);
    if (after && (!after.startEdge || after.endEdge)) fail(`tables [390, ${theme}]: edge cue wrong at the end of the scroll (start ${after.startEdge}, end ${after.endEdge})`);
    await ctx.close();
  }

  // 6d. cookie banner on a phone, and its state after "Allow analytics"
  {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme: 'light', consent: null});
    const page = await ctx.newPage();
    await page.goto(BASE + '/', {waitUntil: 'networkidle'});
    await hydrated(page);
    const h = await page.locator('.consent-banner').boundingBox();
    if (!h || h.height > 150.5) fail(`cookie banner [390]: ${h && Math.round(h.height)}px tall, expected 150px or less`);
    await page.getByRole('button', {name: 'Allow analytics'}).click();
    await page.getByRole('button', {name: 'Cookie preferences'}).click();
    await page.waitForTimeout(150);
    const pressed = await page.evaluate(() => [...document.querySelectorAll('.consent-banner__actions button')].map((b) => b.getAttribute('aria-pressed')));
    if (pressed.join() !== 'true,false') fail(`cookie banner: after "Allow analytics" the buttons report aria-pressed ${pressed.join()}, expected true,false`);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(100);
    if (await page.locator('.consent-banner').count()) fail('cookie banner: Escape did not close the reopened banner');
    const choice = await page.evaluate(() => localStorage.getItem('inventag-analytics'));
    if (choice !== 'granted') fail(`cookie banner: Escape changed the stored choice to ${choice}`);
    await ctx.close();
  }

  // 6e. phone menu: stable header, kept focus, language in the header
  {
    const ctx = await newContext(browser, {viewport: {width: 390, height: 844}, dpr: 2, mobile: true, theme: 'light'});
    const page = await ctx.newPage();
    await page.goto(BASE + '/docs/getting-started/quick-start', {waitUntil: 'networkidle'});
    await hydrated(page);
    await page.getByRole('button', {name: /toggle navigation bar/i}).click();
    await page.waitForSelector('.navbar-sidebar--show');
    await page.waitForTimeout(300);
    const closeY = async () => Math.round((await page.locator('.navbar-sidebar__close').boundingBox()).y);
    const ys = [await closeY()];
    if (!(await page.locator('.navbar-sidebar__lang').count())) fail('phone menu: no language button in the header');
    // drill down: open a section, then go back to the main menu
    const row = page.locator('.it-mnav__row--section').first();
    if (await row.count()) {
      await row.focus();
      await page.keyboard.press('Enter');
      await page.waitForTimeout(150);
      const onBody = await page.evaluate(() => document.activeElement === document.body);
      if (onBody) fail('phone menu: focus dropped to <body> after opening a section');
      ys.push(await closeY());
      await page.locator('.it-mnav__back').focus();
      await page.keyboard.press('Enter');
      await page.waitForTimeout(150);
      const rowFocused = await page.evaluate(() => !!document.activeElement && document.activeElement.classList.contains('it-mnav__row--section'));
      if (!rowFocused) fail('phone menu: focus is not on the section row after Back');
    }
    const back = page.locator('.navbar-sidebar__back');
    if (await back.count()) {
      await back.click();
      await page.waitForTimeout(250);
      ys.push(await closeY());
    }
    if (new Set(ys).size > 1) fail(`phone menu: Close moves between levels (y = ${ys.join(', ')})`);
    const lang = page.locator('.navbar-sidebar__lang');
    if (await lang.count()) {
      await lang.click();
      const links = await page.locator('.it-mlang__link').count();
      if (links < 5) fail(`phone menu: language list has ${links} links, expected 5`);
      const cur = await page.evaluate(() => document.activeElement && document.activeElement.getAttribute('aria-current'));
      if (cur !== 'true') fail('phone menu: the current language is not focused when the list opens');
    }
    await ctx.close();
  }

  // 6f. phone menu: the version row and its list, per width and language
  for (const locale of ['', '/fr']) {
    for (const [w, h] of [[320, 640], [390, 844], [768, 1024]]) {
      const tag = `phone menu version row ${locale ? locale.slice(1) : 'en'} ${w}px`;
      const start = `${locale}/docs/getting-started/quick-start`;
      const ctx = await newContext(browser, {viewport: {width: w, height: h}, dpr: 2, mobile: true, theme: 'light'});
      const page = await ctx.newPage();
      const res = await page.goto(BASE + start, {waitUntil: 'networkidle'});
      if (locale && (!res || res.status() !== 200)) {
        if (STRICT_LOCALES) fail(`${tag}: no ${locale.slice(1)} build is served (--strict-locales)`);
        else console.log(`${tag}: skipped: no ${locale.slice(1)} build`);
        await ctx.close();
        continue;
      }
      await hydrated(page);
      const noScroll = async (what) => {
        const m = await page.evaluate(() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}));
        if (m.sw > m.cw) fail(`${tag}: horizontal scroll ${what} (${m.sw} > ${m.cw})`);
      };
      const drawerClosed = async () => (await page.locator('nav.navbar.navbar-sidebar--show').count()) === 0;
      const openDrawer = async () => {
        await page.locator('.navbar__toggle').click();
        await page.waitForSelector('.navbar-sidebar--show');
        await page.waitForTimeout(300);
      };
      const ver = page.locator('.navbar-sidebar__ver');
      const openList = async () => {
        await ver.click();
        await page.waitForSelector('.it-mver');
      };
      await openDrawer();
      if (!(await ver.count())) {
        fail(`${tag}: no version row (.navbar-sidebar__ver) in the drawer`);
        await ctx.close();
        continue;
      }
      const rowText = (await ver.innerText()).trim();
      if (!/v\d+\.\d+\.\d+/.test(rowText)) fail(`${tag}: the row names no version ("${rowText}")`);
      const rowBox = await ver.boundingBox();
      if (!rowBox || rowBox.height < 44) fail(`${tag}: the row is ${rowBox ? Math.round(rowBox.height) : 0}px high (< 44)`);
      if ((await ver.getAttribute('aria-expanded')) !== 'false') fail(`${tag}: aria-expanded is not false when closed`);
      await noScroll('with the drawer open');
      // open the list: one link per archive plus the current version
      await openList();
      const links = page.locator('.it-mver a');
      const n = await links.count();
      if (n < VERSIONS.length + 1) fail(`${tag}: the list has ${n} links, expected ${VERSIONS.length + 1}`);
      for (let i = 0; i < n; i++) {
        const b = await links.nth(i).boundingBox();
        if (!b || b.height < 44 - 0.5) fail(`${tag}: list link ${i + 1} is ${b ? Math.round(b.height) : 0}px high (< 44)`);
      }
      const cur = await page.evaluate(() => document.activeElement && document.activeElement.getAttribute('aria-current'));
      if (cur !== 'true') fail(`${tag}: the open version is not focused with aria-current when the list opens`);
      await noScroll('with the version list open');
      if (w === 390 && !locale) {
        for (const v of await runAxe(page)) fail(`${tag}: axe ${v.id}: ${v.help} -> ${v.nodes.join(' | ')}`);
      }
      // Tab past the last link must not land on the menu the list covers
      await links.nth(n - 1).focus();
      await page.keyboard.press('Tab');
      const covered = await page.evaluate(() => {
        const el = document.activeElement;
        if (!el || el === document.body) return false;
        const r = el.getBoundingClientRect();
        const top = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        return !(top === el || (top && el.contains(top)));
      });
      if (covered) fail(`${tag}: Tab past the last link lands on an element the list covers`);
      // Escape closes the list only, focus returns to the row
      await links.nth(0).focus();
      await page.keyboard.press('Escape');
      await page.waitForTimeout(150);
      if (await page.locator('.it-mver').count()) fail(`${tag}: Escape did not close the list`);
      if (await drawerClosed()) fail(`${tag}: Escape closed the whole drawer`);
      if (!(await page.evaluate(() => document.activeElement && document.activeElement.classList.contains('navbar-sidebar__ver')))) {
        fail(`${tag}: focus is not on the row after Escape`);
      }
      // choose the newest archive
      const arch = VERSIONS[0];
      await openList();
      await page.locator('.it-mver a', {hasText: new RegExp(`^v${arch.replace(/\./g, '\\.')}$`)}).click();
      await page.waitForURL(new RegExp(`${locale}/docs/${arch.replace(/\./g, '\\.')}/getting-started/quick-start`), {timeout: 10000}).catch(() => {});
      await page.waitForTimeout(300);
      if (!page.url().includes(`/docs/${arch}/`)) fail(`${tag}: choosing v${arch} led to ${page.url()}`);
      if (!(await drawerClosed())) fail(`${tag}: the drawer is still open after choosing v${arch}`);
      await noScroll(`on the archived page v${arch}`);
      // on the archived page: the row names it, and the first link leads back
      await openDrawer();
      const archText = (await ver.innerText()).trim();
      if (!archText.includes(`v${arch}`)) fail(`${tag}: on v${arch} the row says "${archText}"`);
      await openList();
      await page.locator('.it-mver a').first().click();
      await page.waitForTimeout(600);
      const back = new URL(page.url()).pathname;
      if (back.includes(`/docs/${arch}/`) || !back.endsWith('/docs/getting-started/quick-start')) fail(`${tag}: the first link on v${arch} led to ${back}, not the current page`);
      if (!(await drawerClosed())) fail(`${tag}: the drawer is still open after the first link on v${arch}`);
      await ctx.close();
    }
  }
}

// 6g. phone leftovers
await phoneLeftovers();

// 7. site v2
await siteV2Checks();

// 5. reduced motion
{
  const ctx = await newContext(browser, {viewport: {width: 1440, height: 900}, theme: 'light', reducedMotion: 'reduce'});
  const page = await ctx.newPage();
  for (const [pName, p] of PAGES) {
    await page.goto(BASE + p, {waitUntil: 'networkidle'});
    const running = await page.evaluate(() =>
      document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.getTiming().iterations === Infinity).length);
    if (running) fail(`${pName}: ${running} infinite animation(s) running with prefers-reduced-motion`);
  }
  await ctx.close();
}
await browser.close();

report();
