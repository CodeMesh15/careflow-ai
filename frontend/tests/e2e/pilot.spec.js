import { expect, test } from '@playwright/test';


const identity = {
  'X-Actor-Id': 'local-admin',
  'X-Actor-Role': 'admin',
  'X-Tenant-Id': 'demo-facility',
};

test.beforeEach(async ({ request }) => {
  const response = await request.post('/api/demo/reset', { headers: identity });
  expect(response.ok()).toBeTruthy();
});

test('renders truthful readiness and the seeded pilot lifecycle', async ({ page }, testInfo) => {
  await page.goto('/#/dashboard');

  await expect(page.locator('#runtime-status-label')).toContainText('ready');
  await expect(page.locator('[data-stage="capture"] strong')).toHaveText('4');
  await expect(page.locator('[data-stage="review"] strong')).toHaveText('3');
  await expect(page.locator('[data-stage="evidence"] strong')).toHaveText('1');
  await expect(page.locator('[data-stage="delivery"] strong')).toHaveText('1');
  await expect(page.locator('#exception-strip')).toContainText('1');
  await page.screenshot({ path: testInfo.outputPath('dashboard.png'), fullPage: true });

  await page.goto('/#/review-inbox');
  await expect(page.locator('.review-metrics > div')).toHaveCount(4);
  await expect(page.locator('body')).toContainText('SYN-104');
  await expect(page.locator('body')).toContainText('SYN-311');

  await page.goto('/#/integration-hub');
  await expect(page.locator('.delivery-status.delivered')).toHaveCount(1);
  await expect(page.locator('body')).toContainText('sandbox-fhir');
});

test('exposes adversarial evaluation limitations by slice', async ({ page }, testInfo) => {
  await page.goto('/#/clinical-lab');
  await page.locator('[data-lab-tab="benchmark"]').click();
  await expect(page.locator('#lab-dataset option[value="clinical-challenge-v1.0.0"]')).toHaveCount(1);
  await page.locator('#lab-dataset').selectOption('clinical-challenge-v1.0.0');
  await page.locator('#lab-benchmark').click();
  await expect(page.locator('.challenge-slices')).toBeVisible();
  await expect(page.locator('.challenge-slices > div:not(.panel-heading)')).toHaveCount(8);
  await expect(page.locator('.regression-banner.observed')).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath('challenge-evidence.png'), fullPage: true });
});

test('keeps API responses private and correlated', async ({ request }) => {
  const response = await request.get('/health/ready');
  expect(response.ok()).toBeTruthy();
  expect(response.headers()['cache-control']).toBe('no-store');
  expect(response.headers()['x-content-type-options']).toBe('nosniff');
  expect(response.headers()['x-request-id']).toBeTruthy();
  const body = await response.json();
  expect(body.status).toBe('ready');
  expect(body.schema.current).toBe(body.schema.expected[0]);
});

test('does not overflow the viewport', async ({ page }) => {
  await page.goto('/#/dashboard');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
  await expect(page.locator('#pilot-reset')).toBeVisible();
});
