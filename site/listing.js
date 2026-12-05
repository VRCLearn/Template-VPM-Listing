import { createElement, createRoot, DesktopList } from './material.js';
import listing from './listing-data.js';
import { createTranslator, resolveLocale } from './messages.js';

const toolbar = document.querySelector('#listing-toolbar');
const preferenceMenus = toolbar.querySelectorAll('[data-preference]');
const details = document.querySelector('#package-details');
const help = document.querySelector('#repository-help');
const menu = document.querySelector('#package-menu');
const download = document.querySelector('#download-package');
const search = document.querySelector('#package-search');
const directory = createRoot(document.querySelector('#package-directory'));
const addToVccUrl = document.querySelector('#add-to-vcc').getAttribute('href');
const typeLabels = { avatars: 'Avatars', worlds: 'Worlds', any: 'Any' };
let locale;
let t;
let openPackage;

// Material Web can mark the dialog as scrollable before its first overflow observation.
const detailScrollStyles = new CSSStyleSheet();
detailScrollStyles.replaceSync('.scrollable .scroller { overflow-y: auto; }');
for (const dialog of [details, help]) {
    dialog.shadowRoot.adoptedStyleSheets.push(detailScrollStyles);
    dialog.querySelector('[data-close]').addEventListener('click', () => dialog.close());
}

function setText(parent, selector, text) {
    const element = parent.querySelector(selector);
    element.textContent = text;
    element.hidden = !text;
}

function externalUrl(value) {
    if (!value || /[\u0000-\u0020\u007f\\]/u.test(value)) return '';
    try {
        const url = new URL(value);
        return (url.protocol === 'https:' || url.protocol === 'http:') && !url.username && !url.password ? url.href : '';
    } catch {
        return '';
    }
}

function renderOptionalLink(selector, text, href) {
    const section = details.querySelector(selector);
    const label = section.querySelector('span');
    const anchor = section.querySelector('a');
    section.hidden = !text;
    label.hidden = Boolean(href);
    label.textContent = text;
    anchor.hidden = !href;
    anchor.textContent = text;
    if (href) anchor.href = href;
    else anchor.removeAttribute('href');
}

function renderDetailsList(selector, values) {
    const section = details.querySelector(selector);
    section.querySelector('ul').replaceChildren(...values.map(value => {
        const item = document.createElement('li');
        item.textContent = value;
        return item;
    }));
    section.hidden = values.length === 0;
}

function typeLabel(record) {
    return t(typeLabels[record.type] ?? typeLabels.any);
}

function renderDetails(record) {
    const name = record.displayName || record.id;
    details.ariaLabel = name;
    setText(details, '#details-title', name);
    setText(details, '#details-description', record.description);
    details.querySelector('#details-information').hidden = !record.description;
    setText(details, '#details-id', record.id);
    setText(details, '#details-version', `v${record.version}`);
    setText(details, '#details-type', typeLabel(record));
    const authorUrl = externalUrl(record.authorUrl);
    renderOptionalLink('#details-author', record.authorName || (authorUrl ? t('Author website') : ''), authorUrl);
    renderDetailsList('#details-dependencies', Object.entries(record.dependencies)
        .map(([id, range]) => `${id} @ ${range}`));
    renderDetailsList('#details-keywords', record.keywords ?? []);
    const licenseUrl = externalUrl(record.licenseUrl);
    renderOptionalLink('#details-license', record.license || (licenseUrl ? t('View license') : ''), licenseUrl);
}

function showDetails(record) {
    openPackage = record;
    renderDetails(record);
    details.show();
}

menu.addEventListener('closed', () => menu.anchorElement?.setAttribute('aria-expanded', 'false'));

function rowIcon(name) {
    return createElement('md-icon', null, createElement('svg', { 'aria-hidden': true },
        createElement('use', { href: `#icon-${name}` })));
}

function showActions(anchor, downloadUrl) {
    menu.anchorElement?.setAttribute('aria-expanded', 'false');
    download.href = downloadUrl;
    menu.anchorElement = anchor;
    anchor.setAttribute('aria-expanded', 'true');
    menu.show();
}

function packageRow(record) {
    const name = record.displayName || record.id;
    const values = { name };
    const downloadUrl = externalUrl(record.downloadUrl);
    return {
        key: record.id,
        className: 'package-row',
        cells: [
            createElement('div', { className: 'package-summary' },
                createElement('strong', { className: 'package-name' }, name),
                createElement('p', { className: 'package-description', hidden: !record.description }, record.description),
                createElement('code', { className: 'package-id' }, record.id)),
            typeLabel(record),
            createElement('div', null,
                createElement('md-filled-tonal-button', {
                    className: 'row-add-vcc', href: addToVccUrl, 'aria-label': t('Add repository to VCC'),
                }, t('Add to VCC')),
                createElement('md-icon-button', {
                    className: 'show-details', title: t('Package details'), 'aria-label': t('Details for {name}', values),
                    'aria-haspopup': 'dialog', 'aria-controls': 'package-details', onClick: () => showDetails(record),
                }, rowIcon('info')),
                downloadUrl ? createElement('md-icon-button', {
                    className: 'show-menu', title: t('More actions for {name}', values), 'aria-label': t('More actions for {name}', values),
                    'aria-haspopup': 'menu', 'aria-controls': 'package-menu', 'aria-expanded': 'false',
                    onClick: event => showActions(event.currentTarget, downloadUrl),
                }, rowIcon('more')) : null),
        ],
    };
}

function renderDirectory() {
    if (menu.open) menu.close();
    const query = search.value.trim().toLowerCase();
    const columns = [
        { key: 'name', header: t('Name') },
        { key: 'type', header: t('Type'), width: 'var(--package-type-width)' },
        { key: 'actions', header: createElement('span', { className: 'visually-hidden' }, t('Actions')), className: 'package-actions', width: 'var(--package-actions-width)' },
    ];
    const rows = listing.packages.filter(record =>
        [record.displayName, record.id]
            .some(value => value.toLowerCase().includes(query)));
    directory.render(createElement(DesktopList, {
        label: t('Packages'), className: 'listing-desktop-list', sizing: 'fixed', columns,
        emptyMessage: createElement('span', { role: 'status' }, t('No matching packages.')),
        rows: rows.map(packageRow),
    }));
}

function renderLanguage() {
    locale = resolveLocale(listingPreferences.get('language'));
    t = createTranslator(locale);
    document.documentElement.lang = locale;
    const title = listing.name;
    document.title = title;
    setText(document, '#listing-title', title);
    setText(document, '#listing-description', listing.description);
    for (const element of document.querySelectorAll('[data-i18n]')) {
        element.textContent = t(element.dataset.i18n);
    }
    for (const element of document.querySelectorAll('[data-i18n-label]')) {
        const label = t(element.dataset.i18nLabel);
        element.setAttribute(element.hasAttribute('label') ? 'label' : 'aria-label', label);
        if (element.hasAttribute('title')) element.title = label;
    }
    const publisherName = document.querySelector('#publisher-name');
    const publisherUrl = externalUrl(listing.publisherUrl);
    if (publisherUrl) publisherName.href = publisherUrl;
    const [before, after] = t('Published by {publisher}').split('{publisher}');
    publisherName.parentElement.replaceChildren(before, publisherName, after);
    publisherName.parentElement.hidden = !listing.publisher;
    const informationLink = document.querySelector('#listing-information-link');
    const informationUrl = externalUrl(listing.informationUrl);
    informationLink.hidden = !informationUrl || informationUrl === externalUrl(listing.repositoryUrl);
    informationLink.textContent = listing.informationText || t('Learn more');
    if (!informationLink.hidden) informationLink.href = informationUrl;
    if (details.open && openPackage) renderDetails(openPackage);
    renderDirectory();
}

function syncPreferenceMenus() {
    for (const control of preferenceMenus) {
        const value = listingPreferences.get(control.dataset.preference);
        for (const option of control.querySelectorAll('md-menu-item')) {
            option.selected = option.dataset.value === value;
            option.setAttribute('aria-selected', String(option.selected));
        }
    }
}

for (const control of preferenceMenus) {
    const button = document.getElementById(control.getAttribute('anchor'));
    button.addEventListener('click', () => { control.open = !control.open; });
    control.addEventListener('opening', () => button.setAttribute('aria-expanded', 'true'));
    control.addEventListener('closing', () => button.setAttribute('aria-expanded', 'false'));
    control.addEventListener('close-menu', event => {
        const { reason, itemPath } = event.detail;
        const keyboardSelection = reason.kind === 'keydown' && (reason.key === 'Enter' || reason.key === 'Space');
        const selected = reason.kind === 'click-selection' || keyboardSelection;
        if (selected || (reason.kind === 'keydown' && reason.key === 'Escape')) {
            control.addEventListener('closed', () => button.focus(), { once: true });
        }
        if (!selected) return;
        const key = control.dataset.preference;
        listingPreferences.set(key, itemPath[0].dataset.value);
        if (key === 'language') renderLanguage();
        syncPreferenceMenus();
    }, { capture: true });
}

window.addEventListener('languagechange', () => {
    if (listingPreferences.get('language') === 'system') renderLanguage();
});
window.addEventListener('listing-preference-change', event => {
    if (event.detail === 'language') renderLanguage();
    syncPreferenceMenus();
});

search.addEventListener('input', renderDirectory);
renderLanguage();
syncPreferenceMenus();
toolbar.hidden = false;
document.querySelector('#github-button').hidden = !listing.repositoryUrl;

details.addEventListener('closed', () => { openPackage = undefined; });
for (const button of document.querySelectorAll('[data-show-help]')) {
    button.addEventListener('click', () => help.show());
}

for (const controls of document.querySelectorAll('[data-repository-source]')) {
    const source = controls.querySelector('[data-source-url]');
    const status = controls.querySelector('[data-copy-status]');
    let resetCopyStatus;

    controls.hidden = false;
    controls.querySelector('[data-copy-url]').addEventListener('click', async () => {
        clearTimeout(resetCopyStatus);
        try {
            await navigator.clipboard.writeText(source.value);
            status.textContent = t('URL copied.');
        } catch {
            source.focus();
            source.select();
            status.textContent = t('Copy the selected repository URL manually.');
        }
        resetCopyStatus = setTimeout(() => { status.textContent = ''; }, 5000);
    });
}
