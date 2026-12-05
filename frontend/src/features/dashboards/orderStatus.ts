import type { OrderStatus } from '@/types/api';

/** Orders that are placed but not yet finished (completed or cancelled). */
export const ACTIVE_ORDER: OrderStatus[] = [
  'confirmed',
  'payment_pending',
  'payment_failed',
  'processing',
  'dispatched',
  'in_transit',
  'delivered',
  'delivery_failed',
];
