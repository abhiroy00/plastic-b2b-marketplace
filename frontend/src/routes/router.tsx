import { createElement, lazy, Suspense, type ComponentType } from 'react';
import { createBrowserRouter, createMemoryRouter, type RouteObject } from 'react-router-dom';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { PageLoader } from '@/components/PageLoader';
import { AuthLayout } from '@/layouts/AuthLayout';
import { PortalLayout } from '@/layouts/PortalLayout';
import { StoreLayout } from '@/features/storefront/StoreLayout';
import { PORTAL_KEYS } from '@/portals/config';
import type { PortalKey } from '@/types/api';
import { RequirePortal } from './guards';
import { NotFoundPage, UnauthorizedPage } from './StatusPages';

// Route-level code splitting: each page ships in its own chunk.
const LoginPage = lazy(() => import('@/features/auth/LoginPage'));
const RegisterPage = lazy(() => import('@/features/auth/RegisterPage'));
const ForgotPasswordPage = lazy(() => import('@/features/auth/ForgotPasswordPage'));
const ResetPasswordPage = lazy(() => import('@/features/auth/ResetPasswordPage'));
const HomePage = lazy(() => import('@/features/storefront/HomePage'));
const StoreCatalogPage = lazy(() => import('@/features/storefront/CatalogPage'));
const GradeDetailPage = lazy(() => import('@/features/storefront/GradeDetailPage'));
const PostRequirementPage = lazy(() => import('@/features/storefront/PostRequirementPage'));
const BuyerDashboard = lazy(() => import('@/features/dashboards/BuyerDashboard'));
const SellerDashboard = lazy(() => import('@/features/dashboards/SellerDashboard'));
const AdminOverview = lazy(() => import('@/features/dashboards/AdminOverview'));

const DASHBOARDS: Record<PortalKey, ComponentType> = {
  customer: BuyerDashboard,
  seller: SellerDashboard,
  admin: AdminOverview,
};
const AccountPage = lazy(() => import('@/features/account/AccountPage'));
const CustomersPage = lazy(() => import('@/features/admin/CustomersPage'));
const SellersPage = lazy(() => import('@/features/admin/SellersPage'));
const VerificationPage = lazy(() => import('@/features/seller/VerificationPage'));
const ProductListingsPage = lazy(() => import('@/features/seller/ProductListingsPage'));
const CatalogPage = lazy(() => import('@/features/admin/CatalogPage'));
const MaterialsSellersPage = lazy(() => import('@/features/customer/MaterialsSellersPage'));
const MyRfqsPage = lazy(() => import('@/features/customer/MyRfqsPage'));
const CustomerRequestsPage = lazy(() => import('@/features/seller/CustomerRequestsPage'));
const RfqAssignmentPage = lazy(() => import('@/features/admin/RfqAssignmentPage'));
const QuotationsPage = lazy(() => import('@/features/customer/QuotationsPage'));
const SellerQuotesPage = lazy(() => import('@/features/seller/SellerQuotesPage'));
const QuotationReviewPage = lazy(() => import('@/features/admin/QuotationReviewPage'));
const MyOrdersPage = lazy(() => import('@/features/customer/MyOrdersPage'));
const SellerOrdersPage = lazy(() => import('@/features/seller/SellerOrdersPage'));
const AdminOrdersPage = lazy(() => import('@/features/admin/OrdersPage'));
const CustomerPaymentsPage = lazy(() => import('@/features/customer/PaymentsPage'));
const AdminPaymentsPage = lazy(() => import('@/features/admin/PaymentsPage'));
const SupportReviewsPage = lazy(() => import('@/features/customer/SupportReviewsPage'));
const ComplaintsDisputesPage = lazy(() => import('@/features/admin/ComplaintsDisputesPage'));
const SalesReportsPage = lazy(() => import('@/features/seller/SalesReportsPage'));
const AnalyticsPage = lazy(() => import('@/features/admin/AnalyticsPage'));
const AuditLogsPage = lazy(() => import('@/features/admin/AuditLogsPage'));
const PlatformSettingsPage = lazy(() => import('@/features/admin/PlatformSettingsPage'));

function authPage(Element: ComponentType): RouteObject['element'] {
  return (
    <AuthLayout>
      <ErrorBoundary>
        <Suspense fallback={<PageLoader />}>
          <Element />
        </Suspense>
      </ErrorBoundary>
    </AuthLayout>
  );
}

const PORTAL_EXTRA_ROUTES: Partial<Record<PortalKey, RouteObject[]>> = {
  customer: [
    { path: 'profile', element: <AccountPage /> },
    { path: 'materials-sellers', element: <MaterialsSellersPage /> },
    { path: 'my-rfqs', element: <MyRfqsPage /> },
    { path: 'quotations', element: <QuotationsPage /> },
    { path: 'orders', element: <MyOrdersPage /> },
    { path: 'payments-invoices', element: <CustomerPaymentsPage /> },
    { path: 'support-reviews', element: <SupportReviewsPage /> },
  ],
  seller: [
    { path: 'profile', element: <AccountPage /> },
    { path: 'business-verification', element: <VerificationPage /> },
    { path: 'product-listings', element: <ProductListingsPage /> },
    { path: 'customer-requests', element: <CustomerRequestsPage /> },
    { path: 'quotations', element: <SellerQuotesPage /> },
    { path: 'orders', element: <SellerOrdersPage /> },
    { path: 'sales-reports', element: <SalesReportsPage /> },
  ],
  admin: [
    { path: 'customers', element: <CustomersPage /> },
    { path: 'sellers-kyc', element: <SellersPage /> },
    { path: 'catalog', element: <CatalogPage /> },
    { path: 'rfqs-assignment', element: <RfqAssignmentPage /> },
    { path: 'quotations', element: <QuotationReviewPage /> },
    { path: 'orders', element: <AdminOrdersPage /> },
    { path: 'payments-commission', element: <AdminPaymentsPage /> },
    { path: 'complaints-disputes', element: <ComplaintsDisputesPage /> },
    { path: 'analytics', element: <AnalyticsPage /> },
    { path: 'audit-logs', element: <AuditLogsPage /> },
    { path: 'platform-settings', element: <PlatformSettingsPage /> },
  ],
};

export const routes: RouteObject[] = [
  // Public storefront (D-13 revised): browsable without signing in.
  {
    path: '/',
    element: <StoreLayout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'materials', element: <StoreCatalogPage /> },
      { path: 'materials/:slug', element: <StoreCatalogPage /> },
      { path: 'grades/:id', element: <GradeDetailPage /> },
      { path: 'post-requirement', element: <PostRequirementPage /> },
    ],
  },
  {
    path: '/login',
    element: (
      <ErrorBoundary>
        <Suspense fallback={<PageLoader />}>
          <LoginPage />
        </Suspense>
      </ErrorBoundary>
    ),
  },
  { path: '/register', element: authPage(RegisterPage) },
  { path: '/forgot-password', element: authPage(ForgotPasswordPage) },
  { path: '/reset-password', element: authPage(ResetPasswordPage) },
  ...PORTAL_KEYS.map((portal): RouteObject => ({
    path: `/${portal}`,
    element: <RequirePortal portal={portal} />,
    children: [
      {
        element: <PortalLayout portal={portal} />,
        children: [
          { index: true, element: createElement(DASHBOARDS[portal]) },
          ...(PORTAL_EXTRA_ROUTES[portal] ?? []),
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  })),
  { path: '/unauthorized', element: <UnauthorizedPage /> },
  { path: '*', element: <NotFoundPage /> },
];

export const createAppRouter = () => createBrowserRouter(routes);
export const createTestRouter = (initialEntries: string[]) =>
  createMemoryRouter(routes, { initialEntries });
