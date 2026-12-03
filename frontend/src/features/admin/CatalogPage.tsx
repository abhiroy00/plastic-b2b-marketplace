import { FileText, Loader2, Package, Upload } from 'lucide-react';
import { useRef, useState } from 'react';
import {
  useApproveListingMutation,
  useCreateMaterialAttributeMutation,
  useCreateMaterialCategoryMutation,
  useCreateMaterialGradeMutation,
  useGetAdminListingsQuery,
  useGetMaterialAttributesQuery,
  useGetMaterialCategoriesQuery,
  useGetMaterialGradesQuery,
  useRejectListingMutation,
  useSetGradeSpecificationMutation,
  useUploadGradeDocumentsMutation,
} from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { AdminListing, ListingStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const LISTING_STATUS_LABELS: Record<ListingStatus, string> = {
  pending_approval: 'Pending approval',
  approved: 'Approved',
  rejected: 'Rejected',
};

function statusBadgeVariant(status: ListingStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected') return 'outline' as const;
  return 'pending' as const;
}

function NewCategoryForm() {
  const [create, { isLoading, error }] = useCreateMaterialCategoryMutation();
  const [name, setName] = useState('');

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await create({ name });
    if (!('error' in result)) setName('');
  }

  return (
    <form onSubmit={onSubmit} className="flex items-end gap-2">
      <div className="flex-1">
        <Label htmlFor="new-category">New category</Label>
        <Input
          id="new-category"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Polypropylene"
        />
      </div>
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} Add
      </Button>
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
    </form>
  );
}

function NewAttributeForm() {
  const categories = useGetMaterialCategoriesQuery();
  const [create, { isLoading, error }] = useCreateMaterialAttributeMutation();
  const [name, setName] = useState('');
  const [unit, setUnit] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [dataType, setDataType] = useState('number');

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await create({
      name,
      unit,
      category: categoryId || null,
      data_type: dataType,
    });
    if (!('error' in result)) {
      setName('');
      setUnit('');
    }
  }

  return (
    <form onSubmit={onSubmit} className="grid gap-2 sm:grid-cols-5 sm:items-end">
      <div className="sm:col-span-2">
        <Label htmlFor="attr-name">Attribute name</Label>
        <Input
          id="attr-name"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. MFI"
        />
      </div>
      <div>
        <Label htmlFor="attr-unit">Unit</Label>
        <Input
          id="attr-unit"
          value={unit}
          onChange={(e) => setUnit(e.target.value)}
          placeholder="g/10min"
        />
      </div>
      <div>
        <Label htmlFor="attr-category">Category</Label>
        <select
          id="attr-category"
          className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
        >
          <option value="">Global</option>
          {categories.data?.results.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
      <div>
        <Label htmlFor="attr-type">Type</Label>
        <select
          id="attr-type"
          className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          value={dataType}
          onChange={(e) => setDataType(e.target.value)}
        >
          <option value="number">Number</option>
          <option value="text">Text</option>
          <option value="choice">Choice</option>
        </select>
      </div>
      <div className="sm:col-span-5">
        <Button type="submit" size="sm" disabled={isLoading}>
          {isLoading && <Loader2 className="animate-spin" />} Add attribute
        </Button>
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      </div>
    </form>
  );
}

function NewGradeForm() {
  const categories = useGetMaterialCategoriesQuery();
  const [create, { isLoading, error }] = useCreateMaterialGradeMutation();
  const [categoryId, setCategoryId] = useState('');
  const [name, setName] = useState('');
  const [code, setCode] = useState('');

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const result = await create({ category: categoryId, name, code });
    if (!('error' in result)) {
      setName('');
      setCode('');
    }
  }

  return (
    <form onSubmit={onSubmit} className="grid gap-2 sm:grid-cols-4 sm:items-end">
      <div>
        <Label htmlFor="grade-category">Category</Label>
        <select
          id="grade-category"
          required
          className="w-full rounded-md border border-input bg-card px-3 py-2 text-sm"
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
        >
          <option value="">Select…</option>
          {categories.data?.results.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>
      <div>
        <Label htmlFor="grade-name">Grade name</Label>
        <Input
          id="grade-name"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. H030SG"
        />
      </div>
      <div>
        <Label htmlFor="grade-code">Code</Label>
        <Input id="grade-code" value={code} onChange={(e) => setCode(e.target.value)} />
      </div>
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} Add grade
      </Button>
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
    </form>
  );
}

function GradeRow({ gradeId }: { gradeId: string }) {
  const grades = useGetMaterialGradesQuery();
  const attributes = useGetMaterialAttributesQuery();
  const [setSpec, { isLoading: settingSpec }] = useSetGradeSpecificationMutation();
  const [uploadDocs, { isLoading: uploading }] = useUploadGradeDocumentsMutation();
  const [attributeId, setAttributeId] = useState('');
  const [value, setValue] = useState('');
  const tdsInput = useRef<HTMLInputElement>(null);
  const sdsInput = useRef<HTMLInputElement>(null);

  const grade = grades.data?.results.find((g) => g.id === gradeId);
  if (!grade) return null;

  async function onAddSpec(e: React.FormEvent) {
    e.preventDefault();
    await setSpec({ gradeId, attribute: attributeId, value });
    setValue('');
  }

  return (
    <li className="space-y-2 border-b py-3 last:border-0">
      <div className="flex items-center justify-between">
        <span className="font-medium">
          {grade.name} {grade.code && `(${grade.code})`}
        </span>
        <div className="flex gap-2">
          {grade.tds_url && (
            <a
              href={grade.tds_url}
              className="inline-flex items-center gap-1 text-sm text-secondary hover:underline"
            >
              <FileText className="size-4" /> TDS
            </a>
          )}
          {grade.sds_url && (
            <a
              href={grade.sds_url}
              className="inline-flex items-center gap-1 text-sm text-secondary hover:underline"
            >
              <FileText className="size-4" /> SDS
            </a>
          )}
        </div>
      </div>

      {grade.specifications.length > 0 && (
        <ul className="text-sm text-muted-foreground">
          {grade.specifications.map((s) => (
            <li key={s.id}>
              {s.attribute_name}: {s.value_number ?? s.value_text} {s.unit}
            </li>
          ))}
        </ul>
      )}

      <form onSubmit={onAddSpec} className="flex flex-wrap items-end gap-2">
        <select
          aria-label="Attribute"
          required
          className="rounded-md border border-input bg-card px-2 py-1.5 text-sm"
          value={attributeId}
          onChange={(e) => setAttributeId(e.target.value)}
        >
          <option value="">Attribute…</option>
          {attributes.data?.results.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
        <Input
          aria-label="Value"
          required
          className="w-28"
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
        <Button type="submit" size="sm" variant="outline" disabled={settingSpec}>
          {settingSpec && <Loader2 className="animate-spin" />} Set spec
        </Button>
      </form>

      <div className="flex items-center gap-2">
        <input
          ref={tdsInput}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void uploadDocs({ gradeId, tds_file: file });
          }}
        />
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={uploading}
          onClick={() => tdsInput.current?.click()}
        >
          <Upload className="size-4" /> Upload TDS
        </Button>
        <input
          ref={sdsInput}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) void uploadDocs({ gradeId, sds_file: file });
          }}
        />
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={uploading}
          onClick={() => sdsInput.current?.click()}
        >
          <Upload className="size-4" /> Upload SDS
        </Button>
      </div>
    </li>
  );
}

function ListingApprovalCard({ listing }: { listing: AdminListing }) {
  const [approve, { isLoading: approving }] = useApproveListingMutation();
  const [reject, { isLoading: rejecting }] = useRejectListingMutation();
  const [reason, setReason] = useState('');
  const [showReject, setShowReject] = useState(false);

  return (
    <li className="space-y-2 border-b py-3 last:border-0">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-medium">
            {listing.grade_name} - {listing.organization_name}
          </p>
          <p className="text-sm text-muted-foreground">
            ₹{listing.price_per_kg}/kg · MOQ {listing.moq_kg} kg
          </p>
        </div>
        <Badge variant={statusBadgeVariant(listing.status)}>
          {LISTING_STATUS_LABELS[listing.status]}
        </Badge>
      </div>
      {listing.status === 'pending_approval' && (
        <div className="flex flex-wrap items-center gap-2">
          <Button type="button" size="sm" disabled={approving} onClick={() => approve(listing.id)}>
            {approving && <Loader2 className="animate-spin" />} Approve
          </Button>
          {showReject ? (
            <>
              <Input
                aria-label="Rejection reason"
                className="w-56"
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Reason shown to seller"
              />
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={rejecting || !reason.trim()}
                onClick={() => reject({ id: listing.id, reason: reason.trim() })}
              >
                {rejecting && <Loader2 className="animate-spin" />} Confirm reject
              </Button>
            </>
          ) : (
            <Button type="button" size="sm" variant="outline" onClick={() => setShowReject(true)}>
              Reject
            </Button>
          )}
        </div>
      )}
    </li>
  );
}

/** Super Admin catalog management - categories/attributes/grades/TDS-SDS, and
 * listing approval (Phase 4). Catalog browse is gated to signed-in accounts
 * only (D-13); kg is the canonical stored unit (D-15). */
export default function CatalogPage() {
  const categories = useGetMaterialCategoriesQuery();
  const grades = useGetMaterialGradesQuery();
  const [listingStatusFilter, setListingStatusFilter] = useState('pending_approval');
  const listings = useGetAdminListingsQuery({ status: listingStatusFilter });

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Catalog</h1>
        <p className="text-sm text-muted-foreground">
          Manage the canonical material catalog and approve seller listings.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Categories</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <NewCategoryForm />
          {categories.isLoading && <Skeleton className="h-8 w-full" />}
          {categories.isError && (
            <Alert variant="destructive">{getErrorMessage(categories.error)}</Alert>
          )}
          {categories.data && (
            <div className="flex flex-wrap gap-2">
              {categories.data.results.map((c) => (
                <Badge key={c.id} variant="outline">
                  {c.name}
                </Badge>
              ))}
              {categories.data.results.length === 0 && (
                <p className="text-sm text-muted-foreground">No categories yet.</p>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Attributes</CardTitle>
          <CardDescription>
            Shared across grades; attributes are data, not hard-coded.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <NewAttributeForm />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Grades</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <NewGradeForm />
          {grades.isLoading && <Skeleton className="h-8 w-full" />}
          {grades.isError && <Alert variant="destructive">{getErrorMessage(grades.error)}</Alert>}
          {grades.data && grades.data.results.length === 0 && (
            <EmptyState
              icon={Package}
              title="No grades yet"
              description="Add a grade under a category to let sellers list it."
            />
          )}
          {grades.data && grades.data.results.length > 0 && (
            <ul>
              {grades.data.results.map((g) => (
                <GradeRow key={g.id} gradeId={g.id} />
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Listing approval</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap gap-2">
            {(['pending_approval', 'approved', 'rejected'] as const).map((s) => (
              <Button
                key={s}
                type="button"
                size="sm"
                variant={listingStatusFilter === s ? 'default' : 'outline'}
                onClick={() => setListingStatusFilter(s)}
              >
                {LISTING_STATUS_LABELS[s]}
              </Button>
            ))}
          </div>
          {listings.isLoading && <Skeleton className="h-16 w-full" />}
          {listings.isError && (
            <Alert variant="destructive">{getErrorMessage(listings.error)}</Alert>
          )}
          {listings.data && listings.data.results.length === 0 && (
            <p className="text-sm text-muted-foreground">No listings in this state.</p>
          )}
          {listings.data && listings.data.results.length > 0 && (
            <ul>
              {listings.data.results.map((l) => (
                <ListingApprovalCard key={l.id} listing={l} />
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
