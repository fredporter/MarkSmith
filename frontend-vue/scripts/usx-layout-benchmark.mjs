// USX layout benchmark — measures page-frame alignment, outer-padding
// variance and nested scroll containers per surface at fixed viewports.
// Spec: docs/USX-LAYOUT.md. Results: docs/USX-BENCHMARKS.md.
//
// Requires the dev server (default http://127.0.0.1:5175) and a system
// Chrome/Chromium. No browser download: Playwright drives the installed
// browser via executablePath (override with CHROME_PATH).
//
// Usage:
//   node scripts/usx-layout-benchmark.mjs [--base URL] [--json]
//     [--only name,name] [--screenshot-dir DIR]
import { chromium } from '@playwright/test';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const SURFACES = [
  { name: 'system', path: '/system' },
  { name: 'preferences', path: '/system?tab=preferences' },
  { name: 'dashboard', path: '/' },
  { name: 'documentation', path: '/documentation' },
  { name: 'snackbar', path: '/snackbar' },
];
const VIEWPORTS = [
  { width: 360, height: 800 },
  { width: 768, height: 1024 },
  { width: 1200, height: 800 },
];
// Frame = the element that owns the page's outer edges. Prefer the USX
// page frame; fall back to the pre-standard containers so the same script
// measures the baseline and the standardised layout.
const FRAME_SELECTORS = [
  '.usx-page',
  '.settings-grid',
  '.surface__content',
  '.documentation-content-inner',
  '.app-main',
  'main',
];

function parseArgs(argv) {
  const options = {
    base: process.env.UCORE_BASE_URL || 'http://127.0.0.1:5175',
    json: false,
    only: null,
    screenshotDir: null,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--json') options.json = true;
    else if (arg === '--base') options.base = argv[++i];
    else if (arg === '--only') options.only = new Set(argv[++i].split(','));
    else if (arg === '--screenshot-dir') options.screenshotDir = argv[++i];
    else throw new Error(`Unknown argument: ${arg}`);
  }
  return options;
}

function chromePath() {
  const candidates = [
    process.env.CHROME_PATH,
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ].filter(Boolean);
  return candidates.find((candidate) => existsSync(candidate));
}

async function measure(page, frameSelectors) {
  return page.evaluate((selectors) => {
    const round = (value) => Math.round(value * 10) / 10;
    const visible = (el) => {
      const rect = el.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0;
    };
    let frame = null;
    let frameSelector = null;
    for (const selector of selectors) {
      frame = [...document.querySelectorAll(selector)].find(visible) || null;
      if (frame) {
        frameSelector = selector;
        break;
      }
    }
    const main = document.querySelector('.app-main') || document.querySelector('main') || document.body;
    // A scroll container is an element that can actually scroll now
    // (overflow auto/scroll AND content taller than the box). Nested =
    // a scrollable element inside another scrollable element, excluding
    // the named exceptions (editor, terminal/GridCore, tables, shell nav).
    const exceptionOf = (el) => {
      const tagged = el.closest('[data-usx-scroll-exception]');
      if (tagged) return tagged.getAttribute('data-usx-scroll-exception');
      const cls = typeof el.className === 'string' ? el.className : '';
      if (/editor|codemirror|cm-editor/i.test(cls)) return 'editor';
      if (/terminal|gridcore|teletext/i.test(cls)) return 'terminal';
      if (/table/i.test(cls)) return 'table';
      return null;
    };
    const scrollable = [...main.querySelectorAll('*')].filter((el) => {
      const style = getComputedStyle(el);
      const overflowY = style.overflowY;
      return (
        (overflowY === 'auto' || overflowY === 'scroll') &&
        el.scrollHeight > el.clientHeight + 1 &&
        el.clientHeight > 0
      );
    });
    const mainScrollable =
      main !== document.body &&
      ['auto', 'scroll'].includes(getComputedStyle(main).overflowY) &&
      main.scrollHeight > main.clientHeight + 1;
    const allScrollable = mainScrollable ? [main, ...scrollable] : scrollable;
    let nested = 0;
    let excepted = 0;
    const nestedDetail = [];
    for (const el of allScrollable) {
      const ancestor = allScrollable.find((other) => other !== el && other.contains(el));
      if (!ancestor) continue;
      const exception = exceptionOf(el);
      if (exception) {
        excepted += 1;
      } else {
        nested += 1;
        nestedDetail.push(
          `${typeof el.className === 'string' ? el.className.split(' ')[0] : el.tagName} in ${
            typeof ancestor.className === 'string'
              ? ancestor.className.split(' ')[0]
              : ancestor.tagName
          }`,
        );
      }
    }
    const result = {
      url: location.pathname + location.search,
      frameSelector,
      scrollContainers: allScrollable.length,
      nestedScroll: nested,
      exceptedScroll: excepted,
      nestedDetail: [...new Set(nestedDetail)].slice(0, 6),
      horizontalOverflow: Math.max(
        0,
        document.documentElement.scrollWidth - window.innerWidth,
        main.scrollWidth - main.clientWidth,
      ),
    };
    if (frame) {
      const rect = frame.getBoundingClientRect();
      const style = getComputedStyle(frame);
      const padLeft = parseFloat(style.paddingLeft) || 0;
      const padRight = parseFloat(style.paddingRight) || 0;
      result.frameClass = typeof frame.className === 'string' ? frame.className : '';
      result.frameLeft = round(rect.left);
      result.frameRight = round(rect.right);
      result.frameWidth = round(rect.width);
      result.paddingInline = round(padLeft);
      result.paddingRight = round(padRight);
      result.contentLeft = round(rect.left + padLeft);
      result.contentRight = round(rect.right - padRight);
      result.contentWidth = round(rect.width - padLeft - padRight);
      result.columnGap = style.columnGap;
      result.gridTemplateColumns = style.gridTemplateColumns;
      // Effective outer padding: content edge inset from the shell main
      // edge, whether the frame or an ancestor owns the padding.
      result.effectivePaddingInline = round(result.contentLeft - main.getBoundingClientRect().left);
    }
    // Element standard (docs/USX-LAYOUT.md § Elements): shared control
    // height, chevron-in-box pickers, larger primary actions.
    const els = (selector) =>
      [...main.querySelectorAll(selector)].filter((el) => {
        const rect = el.getBoundingClientRect();
        return rect.width > 0 && rect.height > 0;
      });
    const heights = (list) => [...new Set(list.map((el) => Math.round(el.getBoundingClientRect().height)))].sort((a, b) => a - b);
    const compliant = (list, target) =>
      list.length
        ? Math.round((list.filter((el) => Math.abs(el.getBoundingClientRect().height - target) <= 1).length / list.length) * 100)
        : null;
    const inputs = els('input:not([type="checkbox"]):not([type="radio"]):not([type="hidden"])');
    const selects = els('select');
    const buttons = els('button, [role="button"]');
    const isPrimary = (el) =>
      (/primary/.test(el.className) || el.getAttribute('type') === 'submit') &&
      !/icon-button/.test(el.className);
    const isSmall = (el) => /--sm\b|btn--sm|button--sm/.test(el.className);
    const primaryButtons = buttons.filter((el) => isPrimary(el) && !isSmall(el));
    const standardButtons = buttons.filter((el) => !isPrimary(el) && !isSmall(el) && !/usx-toggle|tab/.test(el.className) && el.getAttribute('role') !== 'tab');
    const smallButtons = buttons.filter(isSmall);
    const toggles = els('.usx-toggle, [role="switch"]');
    const chevronSelects = selects.filter((el) =>
      el.closest('.u-select-chevron, .usx-picker')?.querySelector('.u-select-chevron__box, .usx-picker__chevron-box, .u-select-chevron__icon'),
    );
    const boxedChevronSelects = selects.filter((el) => {
      const wrap = el.closest('.u-select-chevron, .usx-picker');
      const box = wrap?.querySelector('.u-select-chevron__box, .usx-picker__chevron-box');
      if (box) return true;
      // Chevron-in-box may be the icon element itself styled as a
      // full-height compartment (bordered inline-start edge).
      const icon = wrap?.querySelector('.u-select-chevron__icon, .usx-picker__chevron');
      return Boolean(
        icon &&
          parseFloat(getComputedStyle(icon).borderLeftWidth) > 0 &&
          icon.getBoundingClientRect().width >= 40,
      );
    });
    const actionCompliant = primaryButtons.filter((el) => {
      const style = getComputedStyle(el);
      return el.getBoundingClientRect().height >= 55 && parseFloat(style.paddingLeft) >= 31;
    });
    result.elements = {
      inputs: inputs.length,
      inputHeights: heights(inputs),
      inputHeightCompliance: compliant(inputs, 48),
      selects: selects.length,
      selectHeights: heights(selects),
      selectHeightCompliance: compliant(selects, 48),
      chevronCompliance: selects.length ? Math.round((chevronSelects.length / selects.length) * 100) : null,
      chevronBoxCompliance: selects.length ? Math.round((boxedChevronSelects.length / selects.length) * 100) : null,
      bareSelects: selects.length - chevronSelects.length,
      primaryButtons: primaryButtons.length,
      primaryHeights: heights(primaryButtons),
      actionSizeCompliance: primaryButtons.length
        ? Math.round((actionCompliant.length / primaryButtons.length) * 100)
        : null,
      standardButtons: standardButtons.length,
      standardButtonHeights: heights(standardButtons),
      standardButtonCompliance: compliant(standardButtons, 48),
      smallButtons: smallButtons.length,
      smallButtonHeights: heights(smallButtons),
      toggles: toggles.length,
      toggleHeights: heights(toggles),
      toggleCompliance: compliant(toggles, 48),
    };
    const allHeights = [
      ...result.elements.inputHeights,
      ...result.elements.selectHeights,
      ...result.elements.standardButtonHeights,
    ];
    result.elements.controlHeightVariance = allHeights.length
      ? Math.max(...allHeights) - Math.min(...allHeights)
      : null;
    result.elements.controlDistinctHeights = [...new Set(allHeights)].sort((a, b) => a - b);
    return result;
  }, frameSelectors);
}

const options = parseArgs(process.argv.slice(2));
const surfaces = SURFACES.filter((s) => !options.only || options.only.has(s.name));
const executablePath = chromePath();
const browser = await chromium.launch(
  executablePath ? { executablePath } : { channel: 'chrome' },
);
const rows = [];
try {
  for (const viewport of VIEWPORTS) {
    const context = await browser.newContext({ viewport });
    const page = await context.newPage();
    for (const surface of surfaces) {
      await page.goto(`${options.base}${surface.path}`, {
        waitUntil: 'domcontentloaded',
        timeout: 30000,
      });
      await page.waitForTimeout(1500);
      const row = {
        surface: surface.name,
        viewport: viewport.width,
        ...(await measure(page, FRAME_SELECTORS)),
      };
      rows.push(row);
      if (options.screenshotDir) {
        mkdirSync(options.screenshotDir, { recursive: true });
        await page.screenshot({
          path: path.join(options.screenshotDir, `${surface.name}-${viewport.width}.png`),
        });
      }
    }
    await context.close();
  }
} finally {
  await browser.close();
}

// Alignment delta + padding variance across surfaces, per viewport.
const summary = VIEWPORTS.map(({ width }) => {
  const atWidth = rows.filter((r) => r.viewport === width && r.contentLeft !== undefined);
  const lefts = atWidth.map((r) => r.contentLeft);
  const rights = atWidth.map((r) => r.contentRight);
  const paddings = [...new Set(atWidth.map((r) => r.effectivePaddingInline))];
  return {
    viewport: width,
    surfaces: atWidth.length,
    contentLeftDelta: Math.round((Math.max(...lefts) - Math.min(...lefts)) * 10) / 10,
    contentRightDelta: Math.round((Math.max(...rights) - Math.min(...rights)) * 10) / 10,
    paddingValues: paddings,
    paddingVariance: paddings.length ? Math.max(...paddings) - Math.min(...paddings) : 0,
    maxNestedScroll: Math.max(...atWidth.map((r) => r.nestedScroll)),
    maxHorizontalOverflow: Math.max(...atWidth.map((r) => r.horizontalOverflow)),
  };
});

if (options.json) {
  console.log(JSON.stringify({ base: options.base, rows, summary }, null, 2));
} else {
  for (const row of rows) {
    console.log(
      [
        row.surface.padEnd(14),
        String(row.viewport).padStart(5),
        `frame=${row.frameSelector}`,
        `content=${row.contentLeft}..${row.contentRight} w=${row.contentWidth}`,
        `pad=${row.paddingInline}`,
        `scroll=${row.scrollContainers} nested=${row.nestedScroll} excepted=${row.exceptedScroll}`,
        `hoverflow=${row.horizontalOverflow}`,
        row.nestedDetail.length ? `[${row.nestedDetail.join('; ')}]` : '',
      ].join(' '),
    );
    const e = row.elements;
    console.log(
      `  elements inputs=${e.inputs} h=${e.inputHeights.join('/')} ok=${e.inputHeightCompliance}% ` +
        `selects=${e.selects} h=${e.selectHeights.join('/')} ok=${e.selectHeightCompliance}% ` +
        `chevron=${e.chevronCompliance}% box=${e.chevronBoxCompliance}% bare=${e.bareSelects} ` +
        `primary=${e.primaryButtons} h=${e.primaryHeights.join('/')} actionOk=${e.actionSizeCompliance}% ` +
        `buttons=${e.standardButtons} h=${e.standardButtonHeights.join('/')} ok=${e.standardButtonCompliance}% ` +
        `toggles=${e.toggles} h=${e.toggleHeights.join('/')} ok=${e.toggleCompliance}% ` +
        `controlVariance=${e.controlHeightVariance} distinct=${e.controlDistinctHeights.join('/')}`,
    );
  }
  for (const entry of summary) {
    console.log(
      `SUMMARY ${entry.viewport}px surfaces=${entry.surfaces} ` +
        `leftDelta=${entry.contentLeftDelta} rightDelta=${entry.contentRightDelta} ` +
        `padding=${entry.paddingValues.join('/')} variance=${entry.paddingVariance} ` +
        `maxNested=${entry.maxNestedScroll} maxHOverflow=${entry.maxHorizontalOverflow}`,
    );
  }
}
if (process.env.USX_BENCHMARK_OUT) {
  writeFileSync(process.env.USX_BENCHMARK_OUT, JSON.stringify({ rows, summary }, null, 2));
}
