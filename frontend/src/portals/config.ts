import {
  BarChart3,
  Bell,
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

export const PORTALS: Record<PortalKey, PortalConfig> = {
  customer: {
    key: 'customer',
    role: 'customer',
    label: 'Customer Portal',
    basePath: '/customer',
    tagline: 'Source plastic raw materials from verified sellers',
    nav: [
      dash,
      pending('Profile & company', Building2, 2),
      pending('Materials & sellers', PackageSearch, 4),
      pending('My RFQs', ClipboardList, 5),
      pending('Quotations', FileText, 7),
      pending('Orders', ShoppingCart, 8),
      pending('Payments & invoices', Receipt, 9),
      pending('Notifications', Bell, 11),
      pending('Support & reviews', LifeBuoy, 12),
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
      pending('Business verification', ShieldCheck, 3),
      pending('Product listings', Package, 4),
      pending('Customer requests', ClipboardList, 5),
      pending('Quotations', FileText, 7),
      pending('Orders & dispatch', Truck, 8),
      pending('Notifications', Bell, 11),
      pending('Sales reports', BarChart3, 13),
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
      pending('Customers', Users, 2),
      pending('Sellers & KYC', Store, 3),
      pending('Catalog', Package, 4),
      pending('RFQs & assignment', ClipboardList, 5),
      pending('Quotations', FileText, 7),
      pending('Orders', ShoppingCart, 8),
      pending('Payments & commission', CreditCard, 9),
      pending('Complaints & disputes', LifeBuoy, 12),
      pending('Analytics', BarChart3, 13),
      pending('Roles & permissions', UserCog, 2),
      pending('Audit logs', ScrollText, 13),
      pending('Platform settings', Settings, 13),
    ],
  },
};

export const PORTAL_KEYS = Object.keys(PORTALS) as PortalKey[];

export function homePathFor(portals: PortalKey[]): string {
  const first = portals[0];
  return first ? PORTALS[first].basePath : '/unauthorized';
}
