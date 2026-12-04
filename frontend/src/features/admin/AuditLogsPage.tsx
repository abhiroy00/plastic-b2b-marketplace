import type { ColumnDef } from '@tanstack/react-table';
import { ScrollText } from 'lucide-react';
import { useState } from 'react';
import { useGetAuditLogQuery } from '@/api/api';
import { DataTable } from '@/components/DataTable';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AuditLogEntry } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const columns: ColumnDef<AuditLogEntry, unknown>[] = [
  {
    header: 'When',
    accessorKey: 'created_at',
    cell: ({ getValue }) => new Date(String(getValue())).toLocaleString(),
  },
  { header: 'Action', accessorKey: 'action' },
  { header: 'Actor', accessorKey: 'actor_public_id' },
  { header: 'Target', accessorKey: 'target_type' },
  { header: 'Target ID', accessorKey: 'target_id' },
];

/** Super Admin's read-only view of the existing append-only audit log
 * (FR-ADM-02, built in Phase 1 - this adds the admin-facing page). D-05: no
 * raw user object is ever exposed, only ``actor_public_id``. */
export default function AuditLogsPage() {
  const [action, setAction] = useState('');
  const [targetType, setTargetType] = useState('');
  const log = useGetAuditLogQuery({
    action: action || undefined,
    target_type: targetType || undefined,
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Audit logs</h1>
        <p className="text-sm text-muted-foreground">
          Every sensitive action taken on the platform. Append-only, never edited or deleted.
        </p>
      </div>
      <div className="flex flex-wrap gap-3">
        <Input
          aria-label="Filter by action"
          placeholder="Filter by action (e.g. order.confirmed)"
          className="w-64"
          value={action}
          onChange={(e) => setAction(e.target.value)}
        />
        <Input
          aria-label="Filter by target type"
          placeholder="Filter by target type (e.g. order)"
          className="w-56"
          value={targetType}
          onChange={(e) => setTargetType(e.target.value)}
        />
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Entries</CardTitle>
          <CardDescription>{log.data?.count ?? 0} matching</CardDescription>
        </CardHeader>
        <CardContent className="px-0 pb-0">
          {log.isLoading && (
            <div className="space-y-2 p-5" aria-busy="true">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          )}
          {log.isError && (
            <div className="p-5">
              <Alert variant="destructive">{getErrorMessage(log.error)}</Alert>
            </div>
          )}
          {log.data && (
            <DataTable
              caption="Audit log entries"
              columns={columns}
              data={log.data.results}
              empty={<EmptyState icon={ScrollText} title="No matching audit log entries" />}
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
