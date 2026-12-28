import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..', '..', '..');

const HTML_PAGES = [
  'index.html',
  'demos/landing-page/index.html',
  'demos/data-sql-analytics/output/report.html',
  'demos/sheets-automation/index.html',
  'demos/docs-sop/index.html',
];

const REQUIRED_FILES = [
  'index.html',
  'css/styles.css',
  'js/main.js',
  'README.md',
  'assets/kartik-photo.png',
  'assets/Kartik_Basrani_Resume.pdf',
  'assets/IBM_Generative_AI_Engineering_Certificate.pdf',
  'demos/landing-page/index.html',
  'demos/landing-page/styles.css',
  'demos/landing-page/app.js',
  'demos/landing-page/tests/landing-page.spec.js',
  'demos/data-sql-analytics/generate_messy_data.py',
  'demos/data-sql-analytics/clean_and_analyze.py',
  'demos/data-sql-analytics/sql/analytics_queries.sql',
  'demos/data-sql-analytics/data/raw_orders_messy.csv',
  'demos/data-sql-analytics/output/orders_cleaned.csv',
  'demos/data-sql-analytics/output/quarantined_rows.csv',
  'demos/data-sql-analytics/output/cleaning_audit.json',
  'demos/data-sql-analytics/output/ecommerce.db',
  'demos/data-sql-analytics/output/report.html',
  'demos/sheets-automation/index.html',
  'demos/sheets-automation/invoice_automation.gs',
  'demos/docs-sop/index.html',
  'profile-kit/UPWORK_PROFILE.md',
  'profile-kit/FIVERR_GIGS.md',
  'profile-kit/LAUNCH_CHECKLIST.md',
];

test('all required portfolio, demo, asset, and profile-kit files exist and are non-empty', () => {
  for (const rel of REQUIRED_FILES) {
    const full = path.join(ROOT, rel);
    assert.ok(fs.existsSync(full), `Missing required file: ${rel}`);
    const stats = fs.statSync(full);
    assert.ok(stats.size > 0, `File is empty: ${rel}`);
  }
});

test('all relative href/src references across HTML pages resolve to existing files', () => {
  const attrRegex = /\b(?:href|src)="([^"]+)"/g;
  for (const relPage of HTML_PAGES) {
    const fullPage = path.join(ROOT, relPage);
    const pageDir = path.dirname(fullPage);
    const html = fs.readFileSync(fullPage, 'utf8');
    let match;
    while ((match = attrRegex.exec(html)) !== null) {
      const target = match[1].trim();
      if (
        !target ||
        target.startsWith('#') ||
        target.startsWith('http://') ||
        target.startsWith('https://') ||
        target.startsWith('mailto:') ||
        target.startsWith('data:')
      ) {
        continue;
      }
      assert.ok(!target.startsWith('/'), `Avoid root-relative path "${target}" in ${relPage}`);
      const cleanTarget = target.split('#')[0].split('?')[0];
      const resolved = path.resolve(pageDir, cleanTarget);
      assert.ok(fs.existsSync(resolved), `Broken link "${target}" in ${relPage} (resolved: ${resolved})`);
    }
  }
});

test('HTML pages satisfy core semantic landmarks, accessibility, and privacy checks', () => {
  const forbiddenPhone = '7990155144';
  for (const relPage of HTML_PAGES) {
    const content = fs.readFileSync(path.join(ROOT, relPage), 'utf8');
    assert.match(content, /<main\b/i, `${relPage} missing <main> landmark`);
    assert.match(content, /<header\b/i, `${relPage} missing <header> landmark`);
    assert.ok(!content.includes(forbiddenPhone), `Personal phone number leaked in ${relPage}`);
  }

  const mainHtml = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  assert.match(mainHtml, /<footer\b/i, 'index.html missing <footer>');
  assert.match(mainHtml, /<details\b/i, 'index.html missing <details> FAQ/courses');
  assert.ok(
    mainHtml.includes('https://coursera.org/verify/professional-cert/XVETQ2LBROHG'),
    'index.html missing verified Coursera URL'
  );

  const landingHtml = fs.readFileSync(path.join(ROOT, 'demos/landing-page/index.html'), 'utf8');
  assert.match(landingHtml, /<dialog\b/i, 'landing-page missing native <dialog> modal');
  assert.match(landingHtml, /<details\b/i, 'landing-page missing <details> FAQ accordion');
});

test('python ETL audit metrics and inline SVG charts are valid', () => {
  const auditPath = path.join(ROOT, 'demos/data-sql-analytics/output/cleaning_audit.json');
  const audit = JSON.parse(fs.readFileSync(auditPath, 'utf8'));

  assert.ok(audit.raw_rows > audit.cleaned_rows, 'Expected raw_rows > cleaned_rows');
  assert.ok(audit.cleaned_rows > 100, 'Expected cleaned_rows > 100');
  assert.ok(audit.duplicates_removed > 0, 'Expected duplicates_removed > 0');
  assert.ok(audit.quarantined_rows > 0, 'Expected quarantined_rows > 0');
  assert.ok(audit.total_revenue > 0, 'Expected total_revenue > 0');

  const reportHtml = fs.readFileSync(path.join(ROOT, 'demos/data-sql-analytics/output/report.html'), 'utf8');
  const svgMatches = reportHtml.match(/<svg\b/gi) || [];
  assert.ok(svgMatches.length >= 3, `Expected at least 3 inline SVG charts in report.html, found ${svgMatches.length}`);
  assert.ok(!reportHtml.includes('cdn.jsdelivr.net'), 'report.html should not depend on external chart CDN');
});

test('privacy scan confirms no phone number in profile-kit markdown or README', () => {
  const docs = [
    'README.md',
    'profile-kit/UPWORK_PROFILE.md',
    'profile-kit/FIVERR_GIGS.md',
    'profile-kit/LAUNCH_CHECKLIST.md',
  ];
  for (const rel of docs) {
    const text = fs.readFileSync(path.join(ROOT, rel), 'utf8');
    assert.ok(!text.includes('7990155144'), `Personal phone number leaked in ${rel}`);
  }
});
