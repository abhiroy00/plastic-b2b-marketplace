import type { ColumnDef } from '@tanstack/react-table';
import { Users } from 'lucide-react';
import { useGetAdminUsersQuery } from '@/api/api';
import { DataTable } from '@/components/DataTable';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminUser } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const columns: ColumnDef<AdminUser, unknown>[] = [
  { header: 'Public ID', accessorKey: 'public_id' },
  { header: 'Name', accessorKey: 'full_name' },
  { header: 'Email', accessorKey: 'email' },
  {
    header: 'Role',
    accessorKey: 'role',
    cell: ({ getValue }) => <span className="capitalize">{String(getValue())}</span>,
  },
  {
    header: 'Email verified',
    accessorKey: 'email_verified',
    cell: ({ getValue }) => (
      <Badge variant={getValue() ? 'secondary' : 'pending'}>
        {getValue() ? 'Verified' : 'Pending'}
      </Badge>
    ),
  },
  {
    header: 'Status',
    accessorKey: 'is_active',
    cell: ({ getValue }) => (
      <Badge variant={getValue() ? 'secondary' : 'outline'}>
        {getValue() ? 'Active' : 'Inactive'}
      </Badge>
    ),
  },
];

/** Read-only directory of customer/seller accounts (Phase 2). Approval, suspension and
 * KYC review arrive with seller onboarding (Phase 3). */
export default function CustomersPage() {
  const users = useGetAdminUsersQuery();

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Customers &amp; sellers</h1>
        <p className="text-sm text-muted-foreground">Every registered account on the platform.</p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Accounts</CardTitle>
          <CardDescription>{users.data?.count ?? 0} registered</CardDescription>
        </CardHeader>
        <CardContent className="px-0 pb-0">
          {users.isLoading && (
            <div className="space-y-2 p-5" aria-busy="true">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          )}
          {users.isError && (
            <div className="space-y-3 p-5">
              <Alert variant="destructive">{getErrorMessage(users.error)}</Alert>
              <Button variant="outline" size="sm" onClick={() => users.refetch()}>
                Try again
              </Button>
            </div>
          )}
          {users.data && (
            <DataTable
              caption="Customers and sellers"
              columns={columns}
              data={users.data.results}
              empty={
                <EmptyState
                  icon={Users}
                  title="No accounts yet"
                  description="Registered customers and sellers will appear here."
                />
              }
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
