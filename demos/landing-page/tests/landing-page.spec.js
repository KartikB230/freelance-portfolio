/**
 * Playwright E2E Test Suite — Apex Dental & Smile Studio Landing Page
 * Portfolio QA Demo by Kartik Basrani
 *
 * Run against a local server (e.g., `npx http-server . -p 8080`):
 *   npx playwright test demos/landing-page/tests/landing-page.spec.js
 */

import { test, expect } from '@playwright/test';

const PAGE_URL = process.env.DEMO_URL || 'http://127.0.0.1:8080/demos/landing-page/index.html';

test.describe('Apex Dental Landing Page', () => {
  test('renders core landmarks, hero CTA, and service cards', async ({ page }) => {
    await page.goto(PAGE_URL);

    await expect(page).toHaveTitle(/Apex Dental/i);
    await expect(page.getByRole('heading', { level: 1 })).toContainText(/Precision Dentistry/i);
    await expect(page.locator('.service-card')).toHaveCount(6);
    await expect(page.getByRole('link', { name: /Back to Portfolio/i })).toBeVisible();
  });

  test('toggles between Standard Visit and Annual Care Plan pricing', async ({ page }) => {
    await page.goto(PAGE_URL);

    const featuredPrice = page.locator('.price-card.featured .price-amount strong');
    await expect(featuredPrice).toHaveText('$249');

    await page.getByRole('button', { name: /Annual Care Plan/i }).click();
    await expect(featuredPrice).toHaveText('$199');
    await expect(page.getByRole('button', { name: /Annual Care Plan/i })).toHaveAttribute('aria-pressed', 'true');

    await page.getByRole('button', { name: /Standard Visit/i }).click();
    await expect(featuredPrice).toHaveText('$249');
  });

  test('opens native booking dialog, validates fields, and confirms request', async ({ page }) => {
    await page.goto(PAGE_URL);

    await page.getByRole('button', { name: /Book Whitening/i }).click();
    const dialog = page.locator('#booking-dialog');
    await expect(dialog).toBeVisible();
    await expect(page.locator('#bk-service')).toHaveValue('Teeth Whitening');

    // Validation error when submitting blank name/email
    await page.getByRole('button', { name: /Confirm Demo Request/i }).click();
    await expect(page.locator('#booking-error')).toBeVisible();

    // Valid submission
    await page.fill('#bk-name', 'Jordan Lee');
    await page.fill('#bk-email', 'jordan@example.com');
    await page.getByRole('button', { name: /Confirm Demo Request/i }).click();

    await expect(page.locator('#booking-success')).toBeVisible();
    await expect(page.locator('#success-summary')).toContainText('Jordan Lee');
    await expect(page.locator('#success-summary')).toContainText('Teeth Whitening');

    await page.getByRole('button', { name: /^Done$/i }).click();
    await expect(dialog).not.toBeVisible();
  });

  test('exclusive FAQ accordion switches open question', async ({ page }) => {
    await page.goto(PAGE_URL);

    const firstFaq = page.locator('.faq-item').nth(0);
    const secondFaq = page.locator('.faq-item').nth(1);

    await expect(firstFaq).toHaveAttribute('open', '');
    await secondFaq.locator('summary').click();
    await expect(secondFaq).toHaveAttribute('open', '');
  });

  test('renders mobile navigation drawer cleanly on narrow viewport', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(PAGE_URL);

    const toggle = page.getByRole('button', { name: /Toggle navigation menu/i });
    await expect(toggle).toBeVisible();
    await toggle.click();
    await expect(toggle).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator('#primary-nav')).toBeVisible();
  });
});
