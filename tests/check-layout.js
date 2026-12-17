import { chromium } from 'playwright-core';

async function checkLayout(page) {
    const widths = [1100, 747, 746, 463, 462, 390, 356, 330, 327, 326, 325, 324, 320, 280];
    const languages = ['en-US', 'zh-CN', 'zh-TW', 'ja-JP', 'ko-KR'];
    const key = 'vpm-listing:language';
    const saved = await page.evaluate(key => localStorage.getItem(key), key);
    try {
        for (const language of languages) {
            await page.evaluate(([key, value]) => localStorage.setItem(key, value), [key, language]);
            await page.reload();
            await page.waitForSelector('.package-row .show-menu');
            await page.evaluate(async () => { await document.fonts.ready; });
            let reference;
            for (const width of widths) {
                await page.setViewportSize({ width, height: 850 });
                const sizes = await page.evaluate(() => {
                    const check = (ok, message) => {
                        if (!ok) throw new Error(document.documentElement.lang + ' ' + innerWidth + 'px: ' + message);
                    };
                    const box = (root, selector) => root.querySelector(selector).getBoundingClientRect();
                    const close = (a, b) => Math.abs(a - b) < 1;
                    const bar = document.querySelector('.repository-source-controls');
                    const add = box(bar, '#add-to-vcc');
                    const copy = box(bar, '[data-copy-url]');
                    const url = box(bar, '[data-source-url]');
                    const stacked = add.top >= url.bottom;
                    check(document.documentElement.scrollWidth <= innerWidth, 'page overflows');
                    check(copy.right <= bar.getBoundingClientRect().right + 1, 'copy button clipped');
                    const sizes = [add.width, copy.width];
                    const viewport = document.querySelector('.desktop-list-viewport');
                    check(viewport.scrollHeight <= viewport.clientHeight, 'nested list scrolling');
                    check(!viewport.classList.contains('alcomd-scroll-area') && !viewport.querySelector('.os-scrollbar'),
                        'page list initialized an internal scrollbar');
                    const description = document.querySelector('.package-description');
                    description.textContent = 'Long description '.repeat(50);
                    check(description.clientHeight === parseFloat(getComputedStyle(description).lineHeight) &&
                        getComputedStyle(description).textOverflow === 'ellipsis', 'description not truncated');
                    for (const row of document.querySelectorAll('.package-row')) {
                        const group = row.querySelector('.package-action-group');
                        const bounds = group.getBoundingClientRect();
                        const button = box(row, '.row-add-vcc');
                        const info = box(row, '.show-details');
                        const more = box(row, '.show-menu');
                        const gap = parseFloat(getComputedStyle(group).columnGap);
                        const fits = button.width + info.width + more.width + 2 * gap <= bounds.width;
                        check(button.width > 0 && close(info.top, more.top), 'split icon group');
                        check(close(button.top, info.top) === fits, 'incorrect button wrap');
                        check(close(more.right, bounds.right) &&
                            close(button.right, fits ? info.left - gap : bounds.right), 'actions misaligned');
                        const cell = row.querySelector('.package-actions');
                        const inset = [row, cell].reduce((sum, el) => sum + parseFloat(getComputedStyle(el).paddingRight), 0);
                        check(close(more.right, row.getBoundingClientRect().right - inset), 'actions clipped or shifted');
                        check((button.top >= box(row, '.package-summary').bottom) === stacked, 'breakpoints disagree');
                        sizes.push(button.width);
                    }
                    return sizes;
                });
                reference ??= sizes;
                if (sizes.some((size, i) => Math.abs(size - reference[i]) > 1)) {
                    throw new Error(language + ' ' + width + 'px: button sizes changed');
                }
            }
        }
        await page.locator('.show-menu').first().click();
        await page.waitForSelector('#download-package');
        return { languages: languages.length, widths: widths.length };
    } finally {
        await page.evaluate(([key, saved]) => {
            if (saved === null) localStorage.removeItem(key);
            else localStorage.setItem(key, saved);
        }, [key, saved]);
        await page.reload();
    }
}

const browser = await chromium.launch({ channel: 'chrome' });
try {
    const page = await browser.newPage();
    page.setDefaultTimeout(10000);
    await page.goto(process.argv[2] ?? 'http://127.0.0.1:8000/');
    console.log(await checkLayout(page));
} finally {
    await browser.close();
}
