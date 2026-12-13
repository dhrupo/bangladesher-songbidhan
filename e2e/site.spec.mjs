import { test, expect } from '@playwright/test';

const SHOTS = 'evidence/shots';

test.beforeEach(async ({ page }) => {
  await page.goto('./');
  await expect(page.locator('#findings tr')).toHaveCount(15);
});

test('page is Bangla and the summary shows the export counts in Bangla digits', async ({ page }) => {
  await expect(page.locator('html')).toHaveAttribute('lang', 'bn');
  await expect(page.locator('#stat-articles')).toHaveText('১৭০');
  await expect(page.locator('#stat-footnotes')).toHaveText('১৩৩');
  await expect(page.locator('#stat-amendments')).toHaveText('১৭');
  await expect(page.locator('#stat-findings')).toHaveText('১৫');
  await expect(page.getByText('সমস্যা (৪টি ত্রুটি)')).toBeVisible();
});

test('the site is named বাংলাদেশের সংবিধান and links to its repo', async ({ page }) => {
  await expect(page).toHaveTitle(/^বাংলাদেশের সংবিধান: /);
  await expect(page.getByRole('link', { name: 'বাংলাদেশের সংবিধান', exact: true })).toHaveAttribute('href', '#top');
  await expect(page.locator('footer').getByRole('link', { name: 'GitHub' }))
    .toHaveAttribute('href', 'https://github.com/dhrupo/bangladesher-songbidhan');
});

test('timeline has all 17 amendments with court status', async ({ page }) => {
  const points = page.locator('#chart-timeline [data-amendment]');
  await expect(points).toHaveCount(17);
  await expect(page.locator('#chart-timeline [data-status="struck-down"]')).toHaveCount(3);
  await expect(page.locator('#chart-timeline [data-status="restored"]')).toHaveCount(1);
  await page.locator('#chart-timeline [data-amendment="13"]').click();
  await expect(page.locator('#amendment-card')).toContainText('ত্রয়োদশ সংশোধন');
  await expect(page.locator('#amendment-card')).toContainText('২০ নভেম্বর ২০২৫');
});

test('hovering a timeline point shows a tooltip and clicking opens that amendment', async ({ page }) => {
  const seventh = page.locator('#chart-timeline [data-amendment="7"]');
  await seventh.hover();
  const tooltip = page.locator('#tooltip');
  await expect(tooltip).toBeVisible();
  await expect(tooltip).toContainText('সপ্তম সংশোধন');
  await expect(tooltip).toContainText('১৯৮৬');
  await seventh.click();
  await expect(page.locator('#amendment-card')).toContainText('সপ্তম সংশোধন');
  await expect(page.locator('#amendment-card')).toContainText('বাতিল');
});

test('keyboard: Enter on a timeline point opens its card, Esc closes the tooltip in one press', async ({ page }) => {
  const fifteenth = page.locator('#chart-timeline [data-amendment="15"]');
  await fifteenth.focus();
  await expect(page.locator('#tooltip')).toContainText('পঞ্চদশ সংশোধন');
  await page.keyboard.press('Escape');
  await expect(page.locator('#tooltip')).toBeHidden();
  await expect(fifteenth).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('#amendment-card')).toContainText('পঞ্চদশ সংশোধন');
  await expect(fifteenth).toBeFocused();
});

test('timeline runs from 1971 with one shaded band per government era', async ({ page }) => {
  const chart = page.locator('#chart-timeline');
  await expect(chart.locator('.tick', { hasText: /^১৯৭১$/ })).toHaveCount(1);
  await expect(chart.locator('.tick', { hasText: /^১৯৭২$/ })).toHaveCount(0);
  await expect(chart.locator('.era')).toHaveCount(15);
  const eraList = page.locator('figure[data-chart="timeline"] .era-list li');
  await expect(eraList).toHaveCount(15);
  await expect(eraList.nth(5)).toContainText('অন্তর্বর্তী সরকার');
  await expect(eraList.nth(5)).toContainText('৬ ডিসেম্বর ১৯৯০');
  await expect(eraList.last()).toContainText('বিএনপি');
  await expect(eraList.last()).toContainText('১৭ ফেব্রুয়ারি ২০২৬');
  await expect(eraList.nth(13)).toHaveText('৫ আগস্ট ২০২৪ – ১৭ ফেব্রুয়ারি ২০২৬: অন্তর্বর্তী সরকার (শপথ ৮ আগস্ট ২০২৪)');
  await expect(eraList.filter({ hasText: 'শপথ' })).toHaveCount(1);
});

test('timeline x-axis line reaches the end of the last era band', async ({ page }) => {
  const chart = page.locator('#chart-timeline');
  const axisEnd = Number(await chart.locator('line.axis').getAttribute('x2'));
  const lastBand = chart.locator('.era rect').last();
  const bandEnd = Number(await lastBand.getAttribute('x')) + Number(await lastBand.getAttribute('width'));
  expect(axisEnd).toBeCloseTo(bandEnd, 1);
});

test('an amendment names its parliament, party and the parts it changed', async ({ page }) => {
  const ninth = page.locator('#chart-timeline [data-amendment="9"]');
  await ninth.hover();
  await expect(page.locator('#tooltip')).toContainText('৪র্থ সংসদ · জাতীয় পার্টি');
  await expect(page.locator('#tooltip')).toContainText('ভাগ ৭, ১১');
  await ninth.click();
  const card = page.locator('#amendment-card');
  await expect(card).toContainText('৪র্থ সংসদ · জাতীয় পার্টি');
  await expect(card).toContainText('ভাগ ৭: নির্বাচন — ১টি অনুচ্ছেদ');
  await expect(card).toContainText('ভাগ ১১: বিবিধ — ১টি অনুচ্ছেদ');
  const fifthRow = page.locator('figure[data-chart="timeline"] tbody tr').nth(4);
  await expect(fifthRow).toContainText('২য় সংসদ');
  await expect(fifthRow).toContainText('সামরিক শাসন');
});

test('the thirteenth amendment row shows it passed on 26 March 1996', async ({ page }) => {
  const thirteenthRow = page.locator('figure[data-chart="timeline"] tbody tr').nth(12);
  await expect(thirteenthRow).toContainText('ত্রয়োদশ সংশোধন');
  await expect(thirteenthRow).toContainText('২৬ মার্চ ১৯৯৬');
});

test('clicking the eleventh amendment opens the eleventh, though the twelfth passed the same day', async ({ page }) => {
  await page.locator('#chart-timeline').scrollIntoViewIfNeeded();
  const dot = await page.locator('#chart-timeline [data-amendment="11"] .dot').boundingBox();
  await page.mouse.click(dot.x + dot.width / 2, dot.y + dot.height / 2);
  await expect(page.locator('#amendment-card h4')).toContainText('একাদশ সংশোধন');
});

for (const width of [375, 1440]) {
  test(`era labels fit inside their band and never overlap at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('./');
    await expect(page.locator('#chart-timeline .era')).toHaveCount(15);
    const boxes = await page.locator('#chart-timeline .era').evaluateAll(eras => eras.map(era => {
      const label = era.querySelector('.era-label');
      return { band: era.querySelector('rect').getBoundingClientRect().toJSON(), label: label && label.getBoundingClientRect().toJSON() };
    }));
    const labelled = boxes.filter(box => box.label);
    expect(labelled.length).toBeGreaterThanOrEqual(width > 1000 ? 8 : 1);
    for (const { band, label } of labelled) {
      expect(label.left).toBeGreaterThanOrEqual(band.left);
      expect(label.right).toBeLessThanOrEqual(band.right);
    }
    for (let i = 1; i < labelled.length; i++) expect(labelled[i].label.left).toBeGreaterThanOrEqual(labelled[i - 1].label.right);
  });
}

test('heatmap keeps the 11 amendments with footnotes, labelled with name and year, counts in the cells', async ({ page }) => {
  const chart = page.locator('#chart-heatmap');
  await expect(chart.locator('.row-label')).toHaveCount(11);
  await expect(chart.locator('.row-label', { hasText: 'পঞ্চদশ · ২০১১' })).toHaveCount(1);
  await expect(chart.locator('[data-amendment="5"]')).toHaveCount(0);
  await expect(page.locator('#heatmap-silent')).toHaveText('পাদটীকা নেই: পঞ্চম, ষষ্ঠ, সপ্তম, দশম, একাদশ, ত্রয়োদশ');
  await expect(chart.locator('[data-amendment="12"][data-part="4"] .cell-count')).toHaveText('৭');
  await expect(chart.locator('[data-amendment="12"][data-part="5"] .cell-count')).toHaveText('৪');
  await expect(chart.locator('[data-amendment="12"][data-part="1"] .cell-count')).toHaveCount(0);
  await expect(chart.locator('.part-head', { hasText: 'আইনসভা' })).toHaveCount(1);
});

test('under 600px the heatmap scrolls inside its own box, not the page', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto('./');
  const chart = page.locator('#chart-heatmap');
  await expect(chart.locator('.row-label')).toHaveCount(11);
  const sizes = await chart.evaluate(node => ({ scroll: node.scrollWidth, client: node.clientWidth, overflow: getComputedStyle(node).overflowX }));
  expect(sizes.scroll).toBeGreaterThan(sizes.client);
  expect(sizes.overflow).toBe('auto');
});

test('decade bars and the amendment-by-part heatmap show values on hover', async ({ page }) => {
  await expect(page.locator('#chart-decades [data-decade]')).toHaveCount(6);
  await page.locator('#chart-decades [data-decade="1970"]').hover();
  await expect(page.locator('#tooltip')).toContainText('১৯৭০-এর দশক');
  await expect(page.locator('#tooltip')).toContainText('৫টি সংশোধন');
  await page.locator('#chart-heatmap [data-amendment="12"][data-part="5"]').hover();
  await expect(page.locator('#tooltip')).toContainText('দ্বাদশ সংশোধন');
  await expect(page.locator('#tooltip')).toContainText('আইনসভা');
});

test('power words chart shows five terms with their counts, compound words included', async ({ page }) => {
  const figure = page.locator('figure[data-chart="power"]');
  const rows = figure.locator('#chart-power li');
  await expect(rows).toHaveCount(5);
  await expect(rows.filter({ hasText: 'রাষ্ট্রপতি' })).toContainText('১৫৫ বার');
  await expect(rows.filter({ hasText: 'প্রধানমন্ত্রী' })).toContainText('২৭ বার');
  await expect(rows.filter({ hasText: 'সুপ্রীম কোর্ট' })).toContainText('৩৬ বার');
  await expect(figure.locator('h3')).toContainText('রাষ্ট্রপতি');
  await expect(figure.locator('.kind')).toHaveText('মাপা');
  await expect(figure.locator('figcaption')).toContainText('যুক্ত শব্দসহ');
  await expect(figure.locator('details.table-view tbody tr')).toHaveCount(5);
});

test('change-kind chart has one stacked bar per amendment with footnotes', async ({ page }) => {
  const figure = page.locator('figure[data-chart="kinds"]');
  await expect(figure.locator('xpath=ancestor::section')).toHaveAttribute('id', 'past');
  const rows = figure.locator('#chart-kinds li');
  await expect(rows).toHaveCount(11);
  const fifteenth = rows.filter({ hasText: 'পঞ্চদশ' });
  await expect(fifteenth).toContainText('৭৮টি পাদটীকা');
  await expect(fifteenth.locator('[data-kind]')).toHaveCount(4);
  await expect(fifteenth.locator('.bar-label small')).toHaveText('বদলে দেওয়া ৫৫ · বাদ দেওয়া ৮ · ঢোকানো ১১ · যোগ করা ৪');
  await expect(rows.filter({ hasText: 'তৃতীয়' }).locator('[data-kind]')).toHaveCount(1);
  await expect(figure.locator('figcaption')).toContainText('অনুচ্ছেদের পাদটীকা');
  await expect(figure.locator('figcaption')).toContainText('পঞ্চদশ সংশোধনের ৩টি পাদটীকা আসলে প্রস্তাবনার');
  await expect(figure.locator('h3')).toHaveText('১৩৩টি পাদটীকার ৮২টি আগের পাঠ বদলে দিয়েছে');
  const tableRow = figure.locator('details.table-view tbody tr', { hasText: 'পঞ্চদশ' });
  await expect(tableRow.locator('td')).toHaveText(['পঞ্চদশ (২০১১)', '৫৫', '৮', '১১', '৪', '০']);
});

test('English vs Bangla list shows only confirmed gaps, and a row opens its article', async ({ page }) => {
  const block = page.locator('#en-bn');
  await expect(block.locator('xpath=ancestor::section')).toHaveAttribute('id', 'present');
  await expect(block.locator('tbody tr')).toHaveCount(10);
  const third = block.locator('tbody tr', { has: page.getByRole('button', { name: 'অনুচ্ছেদ ৩', exact: true }) });
  await expect(third.locator('td')).toHaveText(['৩', 'অষ্টম', '–']);
  const chapterNoteRow = block.locator('tbody tr', { has: page.getByRole('button', { name: 'অনুচ্ছেদ ১০৯', exact: true }) });
  await expect(chapterNoteRow.locator('td')).toHaveText(['১০৯', '–', 'দ্বাদশ']);
  await expect(block.getByRole('button', { name: 'অনুচ্ছেদ ৮৪', exact: true })).toHaveCount(0);
  await expect(block).toContainText('আরও ১৫টি অনুচ্ছেদে');
  await expect(page.locator('#method')).toContainText('চিহ্ন');
  await expect(page.locator('#method')).toContainText('এতে ১৫টি অনুচ্ছেদ পুরো বাদ পড়েছে');
  await third.getByRole('button').click();
  await expect(page.locator('#detail h3')).toContainText('অনুচ্ছেদ ৩:');
});

test('বিতর্ক part sits between present and future, with seven cards and a source link on every claim', async ({ page }) => {
  const part = page.locator('section#controversy');
  const order = await page.locator('section.part').evaluateAll(parts => parts.map(p => p.id));
  expect(order).toEqual(['past', 'present', 'controversy', 'future', 'method']);
  await expect(part.locator('.part-label')).toHaveText('পর্ব ৩');
  await expect(page.locator('#future .part-label')).toHaveText('পর্ব ৪');
  await expect(page.getByRole('navigation', { name: 'পর্ব', exact: true }).getByRole('link', { name: 'বিতর্ক', exact: true })).toHaveAttribute('href', '#controversy');

  const cards = part.locator('article');
  await expect(cards).toHaveCount(7);
  await expect(cards.first().getByRole('heading')).toHaveText('চতুর্থ সংশোধন (১৯৭৫)');
  await expect(cards.last().getByRole('heading')).toHaveText('সংস্কারের আলোচনা (২০২৪–২৬)');
  const claims = part.locator('article dd');
  await expect(claims).toHaveCount(38);
  for (const claim of await claims.all()) {
    const links = claim.getByRole('link');
    expect(await links.count()).toBeGreaterThanOrEqual(1);
    const names = await links.allTextContents();
    expect(new Set(names).size).toBe(names.length);
    for (const link of await links.all()) {
      await expect(link).toHaveAttribute('href', /^https?:\/\//);
      await expect(link).toHaveAttribute('target', '_blank');
      await expect(link).toHaveAttribute('rel', /noopener/);
    }
  }
  const fifteenth = cards.filter({ has: page.getByRole('heading', { name: 'পঞ্চদশ সংশোধন (২০১১)', exact: true }) });
  await expect(fifteenth).toContainText('৯ জুলাই ২০২৬');
});

test('keyboard: Tab walks through every বিতর্ক source link in order', async ({ page }) => {
  const links = page.locator('#controversy article a');
  const hrefs = await links.evaluateAll(nodes => nodes.map(node => node.href));
  expect(hrefs.length).toBeGreaterThan(38);
  await links.first().focus();
  const reached = [];
  for (let i = 0; i < hrefs.length; i++) {
    reached.push(await page.evaluate(() => document.activeElement.href));
    await page.keyboard.press('Tab');
  }
  expect(reached).toEqual(hrefs);
});

test('severity filter narrows the findings table', async ({ page }) => {
  const rows = page.locator('#findings tr');
  await page.getByRole('button', { name: 'ত্রুটি (৪)', exact: true }).click();
  await expect(rows).toHaveCount(4);
  await expect(page.getByRole('button', { name: 'ত্রুটি (৪)', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: 'সব (১৫)', exact: true }).click();
  await expect(rows).toHaveCount(15);
});

test('picking an article shows its Bangla text, findings and history', async ({ page }) => {
  await page.getByRole('button', { name: /^অনুচ্ছেদ ৯৬,/ }).click();
  const detail = page.locator('#detail');
  await expect(detail.getByRole('heading', { level: 3 })).toHaveText(/^অনুচ্ছেদ ৯৬: বিচারকদের পদের মেয়াদ/);
  await expect(detail.locator('.article-text')).toContainText('৯৬');
  await expect(detail).toContainText('ষোড়শ সংশোধন');
  await expect(detail.locator('.sev.error')).toBeVisible();
  await expect(detail.getByRole('link', { name: 'bdlaws-এ বাংলায় পড়ুন', exact: true })).toHaveAttribute('href', /act-957\/section-\d+\.html$/);
});

test('an article with no Bangla footnotes shows no stray null text', async ({ page }) => {
  await page.getByRole('button', { name: /^অনুচ্ছেদ ৩,/ }).click();
  const detail = page.locator('#detail');
  await expect(detail.getByRole('heading', { level: 3 })).toHaveText(/^অনুচ্ছেদ ৩:/);
  await expect(detail).toContainText('অষ্টম সংশোধন');
  await expect(detail).not.toContainText('null');
});

test('search hides articles that do not match', async ({ page }) => {
  const search = page.getByLabel('অনুচ্ছেদ খুঁজুন: নম্বর বা শিরোনাম');
  await search.fill('বিচারক');
  const visible = page.locator('#map button:visible');
  await expect(visible).toHaveCount(5);
  await search.fill('৯৬');
  await expect(visible).toHaveCount(1);
  await search.fill('বিচারকদের পদের মেয়াদ');
  await expect(visible).toHaveCount(1);
  await search.fill('96');
  await expect(visible).toHaveCount(1);
  await search.fill('৪৭ক');
  await expect(visible).toHaveCount(1);
  await search.fill('');
  await expect(visible).toHaveCount(170);
});

for (const file of ['data.json', 'analysis.json', 'bn.json']) {
  test(`a failed load of ${file} shows an error instead of an empty page`, async ({ page }) => {
    await page.route(`**/${file}`, route => route.fulfill({ status: 500, body: 'error' }));
    await page.goto('./');
    await expect(page.getByRole('alert')).toContainText('তথ্য আনা যায়নি');
    await expect(page.locator('#stat-articles')).toHaveText('–');
  });
}

test('an arc between two articles opens the first article', async ({ page }) => {
  await expect(page.locator('#chart-arcs [data-pair]')).toHaveCount(36);
  const arc = page.locator('#chart-arcs [data-pair="125-152"]');
  await arc.focus();
  await expect(page.locator('#tooltip')).toContainText('৩টি সংশোধনে একসঙ্গে');
  await page.keyboard.press('Enter');
  await expect(page.locator('#detail').getByRole('heading', { level: 3 })).toHaveText(/^অনুচ্ছেদ ১২৫:/);
});

test('future part shows the projection band, labelled as a trend', async ({ page }) => {
  const chart = page.locator('#chart-projection');
  await expect(chart.locator('.band')).toHaveCount(2);
  await expect(chart.getByText('এই ধারা চললে').first()).toBeVisible();
  await expect(page.locator('#chance-all')).toHaveText('৯৬%');
  await expect(page.locator('#chance-recent')).toHaveText('৭৪%');
  await expect(page.locator('#recurrence [data-article]')).toHaveCount(17);
  await expect(page.locator('#gini')).toHaveText('০.৫৬');
});

test('projection headline runs low to high even when the recent chance is the higher one', async ({ page }) => {
  await page.route('**/analysis.json', async route => {
    const analysis = await (await route.fetch()).json();
    analysis.projection.recent.chance_at_least_one = 0.98;
    await route.fulfill({ json: analysis });
  });
  await page.reload();
  await expect(page.locator('#projection-title')).toContainText('৯৬%–৯৮%');
});

test('method part states the sample size and every chart says measured or estimated', async ({ page }) => {
  await expect(page.locator('#method')).toContainText('n = ১৭');
  const captions = page.locator('figure[data-chart] figcaption .kind');
  expect(await captions.count()).toBeGreaterThanOrEqual(7);
  for (const text of await captions.allTextContents()) expect(['মাপা', 'অনুমান']).toContain(text.trim());
  await expect(page.locator('#chart-projection').locator('xpath=ancestor::figure').locator('.kind')).toHaveText('অনুমান');
});

test('projection year slider has a value before any interaction, and table views are keyboard reachable', async ({ page }) => {
  const slider = page.getByRole('slider', { name: 'বছর বেছে নিন', exact: true });
  await expect(slider).toHaveAttribute('aria-valuenow', '2026');
  await expect(slider).toHaveAttribute('aria-valuetext', /১৭টি সংশোধন/);
  await slider.focus();
  await page.keyboard.press('ArrowRight');
  await expect(slider).toHaveAttribute('aria-valuenow', '2027');
  await expect(page.locator('#tooltip')).toContainText('এই ধারা চললে');
  await expect(page.locator('.table-view .table-wrap[tabindex="0"]')).toHaveCount(await page.locator('.table-view').count());
});

test('every chart has a table view', async ({ page }) => {
  const figures = page.locator('figure[data-chart]');
  const count = await figures.count();
  expect(count).toBeGreaterThanOrEqual(7);
  for (let i = 0; i < count; i++) await expect(figures.nth(i).locator('details.table-view table')).toHaveCount(1);
});

test('the page uses plain words: none of the retired ones, and the table toggle reads টেবিলে দেখুন', async ({ page }) => {
  const retired = ['সারণি', 'ছাঁকুন', 'নিবর্তনমূলক', 'গাঢ় রং', 'অসংগতি', 'পুনর্বহাল', 'প্রত্যাবর্তন', 'কেন্দ্রীভবন', 'আস্থা-ব্যবধান', 'অপঠিত', 'অস্তিত্বহীন']
    .map(word => word.normalize('NFC'));
  const text = await page.evaluate(() => [document.body.textContent,
    ...[...document.querySelectorAll('[aria-label]')].map(node => node.getAttribute('aria-label'))].join(' ').normalize('NFC'));
  expect(retired.filter(word => text.includes(word))).toEqual([]);
  const toggles = await page.locator('details.table-view > summary').allTextContents();
  expect(new Set(toggles)).toEqual(new Set(['টেবিলে দেখুন']));
});

test('no English UI words outside quotes from the source', async ({ page }) => {
  const text = await page.evaluate(() => {
    const clone = document.body.cloneNode(true);
    clone.querySelectorAll('[lang="en"], code, script, style').forEach(node => node.remove());
    return clone.innerText;
  });
  const words = [...new Set(text.match(/[A-Za-z]{2,}/g) || [])];
  expect(words.filter(w => !['bdlaws', 'Lean', 'GitHub'].includes(w))).toEqual([]);
});

for (const [width, height] of [[375, 812], [375, 667], [601, 900], [720, 900]]) {
  test(`every findings cell is fully visible, not clipped by its box, at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto('./');
    await expect(page.locator('#findings tr')).toHaveCount(15);
    const clipped = await page.locator('#findings td').evaluateAll(cells => cells.filter(cell => {
      const box = cell.getBoundingClientRect();
      const visible = cell.closest('.table-wrap').getBoundingClientRect();
      return box.left < Math.max(0, visible.left) - 0.5 || box.right > Math.min(window.innerWidth, visible.right) + 0.5;
    }).length);
    expect(clipped).toBe(0);
  });
}

test('every chart box spaces its parts evenly: title, chart, legend, caption, table toggle', async ({ page }) => {
  const gaps = await page.locator('figure[data-chart]').evaluateAll(figures => figures.map(figure => {
    const parts = [...figure.children].filter(child => child.getClientRects().length).map(child => child.getBoundingClientRect());
    return parts.slice(1).map((box, i) => Math.round(box.top - parts[i].bottom));
  }));
  expect([...new Set(gaps.flat())]).toEqual([14]);
});

test('on a phone each finding is a card that names its fields', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto('./');
  const firstRow = page.locator('#findings tr').first();
  await expect(firstRow).toHaveCSS('display', 'block');
  const labels = await firstRow.locator('td').evaluateAll(cells => cells.map(cell => getComputedStyle(cell, '::before').content));
  expect(labels).toEqual(['"গুরুত্ব"', '"যাচাই"', '"অনুচ্ছেদ"', '"কী ভুল"']);
});

for (const [width, height] of [[1440, 900], [1366, 768], [375, 812], [375, 667], [601, 900], [720, 900], [320, 568]]) {
  test(`no sideways scroll at ${width}x${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto('./');
    await expect(page.locator('#findings tr')).toHaveCount(15);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });
}

test('page has no console errors; full-page shots in light and dark', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  await page.reload();
  await expect(page.locator('#findings tr')).toHaveCount(15);
  await page.screenshot({ path: `${SHOTS}/site-light.png`, fullPage: true });
  await page.getByRole('button', { name: 'ডার্ক মোড', exact: true }).click();
  await page.screenshot({ path: `${SHOTS}/site-dark.png`, fullPage: true });
  expect(errors).toEqual([]);
});

const pageBackground = page => page.evaluate(() => getComputedStyle(document.body).backgroundColor);

const expectThemeIcon = async (toggle, shown, hidden) => {
  await expect(toggle.locator(`svg[data-icon="${shown}"]`)).toBeVisible();
  await expect(toggle.locator(`svg[data-icon="${hidden}"]`)).toBeHidden();
};

test('theme switch turns the page dark and back, and remembers the choice', async ({ page }) => {
  const toggle = page.getByRole('button', { name: 'ডার্ক মোড', exact: true });
  await expect(toggle).toHaveAttribute('aria-pressed', 'false');
  await expectThemeIcon(toggle, 'moon', 'sun');
  const light = await pageBackground(page);
  await toggle.click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(toggle).toHaveAttribute('aria-pressed', 'true');
  await expectThemeIcon(toggle, 'sun', 'moon');
  expect(await pageBackground(page)).not.toBe(light);
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(toggle).toHaveAttribute('aria-pressed', 'true');
  await expectThemeIcon(toggle, 'sun', 'moon');
  await toggle.click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expectThemeIcon(toggle, 'moon', 'sun');
  expect(await pageBackground(page)).toBe(light);
});

test('theme follows the system setting until the reader picks one', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('./');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.getByRole('button', { name: 'ডার্ক মোড', exact: true })).toHaveAttribute('aria-pressed', 'true');
});
