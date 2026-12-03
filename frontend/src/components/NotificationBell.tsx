import { Bell, Check, CheckCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import {
  useGetMyNotificationsQuery,
  useGetMyUnreadNotificationCountQuery,
  useMarkAllNotificationsReadMutation,
  useMarkNotificationReadMutation,
} from '@/api/api';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { EmptyState } from '@/components/EmptyState';
import { cn } from '@/lib/utils';

/** Phase 11 (D-16): in-app notifications for the "key status change"
 * transitions - requirement assigned, quotation shared, order confirmed/
 * payment failed/dispatched/delivered/completed. Shared across all three
 * portals from the common header, since every role receives notifications. */
export function NotificationBell() {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  const { data: unread } = useGetMyUnreadNotificationCountQuery(undefined, {
    pollingInterval: 60_000,
  });
  const {
    data: notifications,
    isLoading,
    isError,
  } = useGetMyNotificationsQuery(undefined, {
    skip: !open,
  });
  const [markRead] = useMarkNotificationReadMutation();
  const [markAllRead, { isLoading: markingAll }] = useMarkAllNotificationsReadMutation();

  useEffect(() => {
    if (!open) return;
    function onClickOutside(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener('mousedown', onClickOutside);
    return () => document.removeEventListener('mousedown', onClickOutside);
  }, [open]);

  const unreadCount = unread?.unread_count ?? 0;

  return (
    <div className="relative" ref={ref}>
      <Button
        variant="ghost"
        size="icon"
        className="relative"
        onClick={() => setOpen((v) => !v)}
        aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount} unread)` : ''}`}
        aria-expanded={open}
        aria-haspopup="true"
      >
        <Bell />
        {unreadCount > 0 && (
          <Badge
            variant="default"
            className="absolute -top-1 -right-1 min-w-4 justify-center px-1 py-0 text-[10px]"
          >
            {unreadCount > 9 ? '9+' : unreadCount}
          </Badge>
        )}
      </Button>

      {open && (
        <div
          role="menu"
          aria-label="Notifications"
          className="absolute top-full right-0 z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-md border bg-card shadow-lg"
        >
          <div className="flex items-center justify-between border-b px-3 py-2">
            <p className="text-sm font-semibold">Notifications</p>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => markAllRead()}
              disabled={markingAll || unreadCount === 0}
            >
              <CheckCheck className="size-3.5" /> Mark all read
            </Button>
          </div>

          <div className="max-h-96 overflow-y-auto">
            {isLoading && <p className="p-4 text-sm text-muted-foreground">Loading…</p>}
            {isError && (
              <p className="p-4 text-sm text-destructive">Couldn't load notifications.</p>
            )}
            {!isLoading && !isError && notifications?.results.length === 0 && (
              <EmptyState title="No notifications yet" icon={Bell} />
            )}
            {notifications?.results.map((n) => (
              <div
                key={n.id}
                className={cn(
                  'flex gap-2 border-b px-3 py-2.5 last:border-b-0',
                  !n.is_read && 'bg-accent/40',
                )}
              >
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium">{n.title}</p>
                  <p className="text-xs text-muted-foreground">{n.body}</p>
                </div>
                {!n.is_read && (
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-6 shrink-0"
                    aria-label="Mark as read"
                    onClick={() => markRead(n.id)}
                  >
                    <Check className="size-3.5" />
                  </Button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
