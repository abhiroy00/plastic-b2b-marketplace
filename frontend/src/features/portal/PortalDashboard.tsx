import type { ColumnDef } from '@tanstack/react-table';
import { Building2 } from 'lucide-react';
import { useGetOrganizationsQuery } from '@/api/api';
import { DataTable } from '@/components/DataTable';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { useAuth } from '@/hooks/useAuth';
import { PORTALS } from '@/portals/config';
import type { Organization, PortalKey } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const columns: ColumnDef<Organization, unknown>[] = [
  { header: 'Organisation', accessorKey: 'name' },
  {
    header: 'Type',
    accessorKey: 'org_type',
    cell: ({ getValue }) => <span className="capitalize">{String(getValue())}</span>,
  },
  {
    header: 'Your role',
    accessorKey: 'my_role',
    cell: ({ getValue }) => (getValue() as string | null) ?? '—',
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

/** Phase 1 portal home: real session + organisation data, and an honest list of what is pending. */
export default function PortalDashboard({ portal }: { portal: PortalKey }) {
  const config = PORTALS[portal];
  const { user } = useAuth();
  const orgs = useGetOrganizationsQuery();
  const pendingItems = config.nav.filter((n) => n.status === 'pending');

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">{config.label}</h1>
        <p className="text-sm text-muted-foreground">
          Foundation release. Marketplace features are delivered phase by phase and are marked
          pending below.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Your account</CardTitle>
            <CardDescription>Signed in with a secure session.</CardDescription>
          </CardHeader>
          <CardContent>
            {user ? (
              <dl className="grid grid-cols-[7rem_1fr] gap-y-2 text-sm">
                <dt className="text-muted-foreground">Platform ID</dt>
                <dd className="font-medium">{user.public_id}</dd>
                <dt className="text-muted-foreground">Name</dt>
                <dd>{user.full_name || '—'}</dd>
                <dt className="text-muted-foreground">Email</dt>
                <dd className="break-all">{user.email}</dd>
                <dt className="text-muted-foreground">Email verified</dt>
                <dd>{user.email_verified ? 'Yes' : 'Not yet (verification arrives in Phase 2)'}</dd>
              </dl>
            ) : (
              <Skeleton className="h-24 w-full" />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Pending modules</CardTitle>
            <CardDescription>Not yet built. Shown so the roadmap is visible.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-wrap gap-2">
              {pendingItems.map((item) => (
                <li key={item.label}>
                  <Badge variant="pending">
                    {item.label} · Phase {item.phase}
                  </Badge>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Organisations</CardTitle>
          <CardDescription>
            {portal === 'admin'
              ? 'All organisations on the platform.'
              : 'Organisations you belong to.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="px-0 pb-0">
          {orgs.isLoading && (
            <div className="space-y-2 p-5" aria-busy="true">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          )}
          {orgs.isError && (
            <div className="space-y-3 p-5">
              <Alert variant="destructive">{getErrorMessage(orgs.error)}</Alert>
              <Button variant="outline" size="sm" onClick={() => orgs.refetch()}>
                Try again
              </Button>
            </div>
          )}
          {orgs.data && (
            <DataTable
              caption="Organisations"
              columns={columns}
              data={orgs.data.results}
              empty={
                <EmptyState
                  icon={Building2}
                  title="No organisations yet"
                  description="Organisation and company profile management arrives in Phase 2."
                />
              }
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
