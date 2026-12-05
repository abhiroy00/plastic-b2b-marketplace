import {
  BarChart3,
  Building2,
  ClipboardList,
  CreditCard,
  FileText,
  LayoutDashboard,
  LifeBuoy,
  Package,
  PackageSearch,
  Receipt,
  ScrollText,
  Settings,
  ShieldCheck,
  ShoppingCart,
  Store,
  Truck,
  UserCog,
  Users,
  type LucideIcon,
} from 'lucide-react';
import type { PortalKey, Role } from '@/types/api';

export interface NavItem {
  label: string;
  /** Relative to the portal base path; '' is the dashboard. */
  path: string;
  icon: LucideIcon;
  /** 'pending' items are shown but not navigable; `phase` is the roadmap phase that delivers them. */
  status: 'available' | 'pending';
  phase?: number;
}

export interface PortalConfig {
  key: PortalKey;
  role: Role;
  label: string;
  basePath: string;
  tagline: string;
  nav: NavItem[];
}

const dash: NavItem = {
  label: 'Dashboard',
  path: '',
  icon: LayoutDashboard,
  status: 'available',
};
const pending = (label: string, icon: LucideIcon, phase: number): NavItem => ({
  label,
  path: label.toLowerCase().replace(/[^a-z]+/g, '-'),
  icon,
  status: 'pending',
  phase,
});
const available = (label: string, icon: LucideIcon, path: string): NavItem => ({
  label,
  path,
  icon,
  status: 'available',
});

export const PORTALS: Record<PortalKey, PortalConfig> = {
  customer: {
    key: 'customer',
    role: 'customer',
    label: 'Customer Portal',
    basePath: '/customer',
    tagline: 'Source plastic raw materials from verified sellers',
    nav: [
      dash,
      available('Profile & company', Building2, 'profile'),
      available('Materials & sellers', PackageSearch, 'materials-sellers'),
      available('My RFQs', ClipboardList, 'my-rfqs'),
      available('Quotations', FileText, 'quotations'),
      available('Orders', ShoppingCart, 'orders'),
      available('Payments & invoices', Receipt, 'payments-invoices'),
      available('Support & reviews', LifeBuoy, 'support-reviews'),
    ],
  },
  seller: {
    key: 'seller',
    role: 'seller',
    label: 'Seller Portal',
    basePath: '/seller',
    tagline: 'Manage listings, requests, quotations and orders',
    nav: [
      dash,
      available('Business profile', Building2, 'profile'),
      available('Business verification', ShieldCheck, 'business-verification'),
      available('Product listings', Package, 'product-listings'),
      available('Customer requests', ClipboardList, 'customer-requests'),
      available('Quotations', FileText, 'quotations'),
      available('Orders & dispatch', Truck, 'orders'),
      available('Sales reports', BarChart3, 'sales-reports'),
    ],
  },
  admin: {
    key: 'admin',
    role: 'super_admin',
    label: 'Super Admin Portal',
    basePath: '/admin',
    tagline: 'Central control of the marketplace',
    nav: [
      dash,
      available('Customers', Users, 'customers'),
      available('Sellers & KYC', Store, 'sellers-kyc'),
      available('Catalog', Package, 'catalog'),
      available('RFQs & assignment', ClipboardList, 'rfqs-assignment'),
      available('Quotations', FileText, 'quotations'),
      available('Orders', ShoppingCart, 'orders'),
      available('Payments & commission', CreditCard, 'payments-commission'),
      available('Complaints & disputes', LifeBuoy, 'complaints-disputes'),
      available('Analytics', BarChart3, 'analytics'),
      // Deferred per open decision D-12: a single super_admin role is used until a
      // second admin role is actually needed.
      pending('Roles & permissions', UserCog, 13),
      available('Audit logs', ScrollText, 'audit-logs'),
      available('Platform settings', Settings, 'platform-settings'),
    ],
  },
};

export const PORTAL_KEYS = Object.keys(PORTALS) as PortalKey[];

export function homePathFor(portals: PortalKey[]): string {
  const first = portals[0];
  return first ? PORTALS[first].basePath : '/unauthorized';
}
