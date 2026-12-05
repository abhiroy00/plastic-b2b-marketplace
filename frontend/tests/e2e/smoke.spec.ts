import { expect, test, type Page } from '@playwright/test';

const user = (role: 'customer' | 'seller' | 'super_admin', portal: string) => ({
  public_id: 'CU00001',
  email: `${role}@example.test`,
  full_name: 'Smoke Test User',
  role,
  portals: [portal],
  email_verified: false,
});

async function mockSession(page: Page, me: object | null) {
  await page.route('**/api/v1/auth/me/', (route) =>
    me
      ? route.fulfill({ json: me })
      : route.fulfill({
          status: 401,
          json: { error: { code: 'not_authenticated', message: 'x', details: null } },
        }),
  );
  await page.route('**/api/v1/auth/csrf/', (route) => route.fulfill({ json: { detail: 'ok' } }));
  await page.route(/\/api\/v1\/organizations\//, (route) =>
    route.fulfill({ json: { count: 0, next: null, previous: null, results: [] } }),
  );
}

test('anonymous visitors are sent to the login page', async ({ page }) => {
  await mockSession(page, null);
  await page.goto('/admin');
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
});

test('login form validates input', async ({ page }) => {
  await mockSession(page, null);
  await page.goto('/login');
  await page.getByRole('button', { name: /sign in/i }).click();
  await expect(page.getByText('Enter your email address')).toBeVisible();
});

test('customer sees the customer shell and is denied the admin portal', async ({ page }) => {
  await mockSession(page, user('customer', 'customer'));
  await page.goto('/customer');
  await expect(page.getByRole('heading', { name: /^Welcome back/ })).toBeVisible();
  await expect(page.getByLabel('Customer Portal navigation')).toBeVisible();
  await page.goto('/admin');
  await expect(page.getByRole('heading', { name: 'Access denied' })).toBeVisible();
});

test('unknown route shows the not-found page', async ({ page }) => {
  await mockSession(page, null);
  await page.goto('/no/such/page');
  await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible();
});

test('mobile layout exposes a navigation drawer', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await mockSession(page, user('seller', 'seller'));
  await page.goto('/seller');
  await page.getByRole('button', { name: 'Open menu' }).click();
  await expect(page.getByLabel('Seller Portal navigation')).toBeInViewport();
});

// --- Phase 14: additional cross-portal RBAC smoke coverage -------------------

test('seller is denied the admin portal and the customer portal', async ({ page }) => {
  await mockSession(page, user('seller', 'seller'));
  await page.goto('/admin');
  await expect(page.getByRole('heading', { name: 'Access denied' })).toBeVisible();
  await page.goto('/customer');
  await expect(page.getByRole('heading', { name: 'Access denied' })).toBeVisible();
});

test('admin reaches the admin shell and its analytics page', async ({ page }) => {
  await mockSession(page, user('super_admin', 'admin'));
  await page.route(/\/api\/v1\/analytics\/admin\/kpis\//, (route) =>
    route.fulfill({
      json: {
        total_orders: 0,
        total_revenue: '0.00',
        orders_by_status: {},
        monthly_revenue: [],
        active_sellers_count: 0,
        pending_rfqs_count: 0,
      },
    }),
  );
  await page.goto('/admin');
  await expect(page.getByRole('heading', { name: 'Marketplace overview' })).toBeVisible();
  await page.goto('/admin/analytics');
  await expect(page.getByText(/total orders/i)).toBeVisible();
});

test('anonymous visitors can browse the public storefront', async ({ page }) => {
  await mockSession(page, null);
  const empty = { count: 0, next: null, previous: null, results: [] };
  await page.route(/\/api\/v1\/auth\/refresh\//, (route) =>
    route.fulfill({
      status: 401,
      json: { error: { code: 'invalid_refresh', message: 'x', details: null } },
    }),
  );
  await page.route(/\/api\/v1\/storefront\/categories\//, (route) =>
    route.fulfill({ json: empty }),
  );
  await page.route(/\/api\/v1\/storefront\/grades\//, (route) => route.fulfill({ json: empty }));
  await page.route(/\/api\/v1\/storefront\/sellers\/top\//, (route) => route.fulfill({ json: [] }));
  await page.goto('/');
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { name: /buy plastic raw material/i })).toBeVisible();
  await page.getByRole('banner').getByRole('link', { name: 'Post Requirement' }).click();
  await expect(
    page.getByRole('heading', { name: /sign in as a buyer to post a requirement/i }),
  ).toBeVisible();
});
