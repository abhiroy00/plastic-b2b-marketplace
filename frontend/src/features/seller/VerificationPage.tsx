import { CheckCircle2, Loader2, ShieldCheck, Upload } from 'lucide-react';
import { useRef } from 'react';
import { useGetSellerProfileQuery, useUploadKycDocumentMutation } from '@/api/api';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import type { KycDocument, KycDocumentType, SellerVerificationStatus } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const DOCUMENT_LABELS: Record<KycDocumentType, string> = {
  pan: 'PAN card',
  gst_certificate: 'GST registration certificate',
  business_registration: 'Business registration proof',
};

const REQUIRED_DOCUMENT_TYPES = Object.keys(DOCUMENT_LABELS) as KycDocumentType[];

const STATUS_LABELS: Record<SellerVerificationStatus, string> = {
  pending_submission: 'Not submitted',
  under_review: 'Under review',
  approved: 'Approved',
  rejected: 'Rejected',
  resubmission_required: 'Resubmission required',
  suspended: 'Suspended',
};

function statusBadgeVariant(status: SellerVerificationStatus) {
  if (status === 'approved') return 'secondary' as const;
  if (status === 'rejected' || status === 'suspended') return 'outline' as const;
  return 'pending' as const;
}

const UPLOADABLE_STATUSES: SellerVerificationStatus[] = [
  'pending_submission',
  'resubmission_required',
];

function DocumentRow({
  documentType,
  existing,
  canUpload,
}: {
  documentType: KycDocumentType;
  existing?: KycDocument;
  canUpload: boolean;
}) {
  const [upload, { isLoading, error }] = useUploadKycDocumentMutation();
  const inputRef = useRef<HTMLInputElement>(null);

  async function onFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    await upload({ document_type: documentType, file });
    if (inputRef.current) inputRef.current.value = '';
  }

  return (
    <div className="flex flex-col gap-2 border-b py-3 last:border-0 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="font-medium">{DOCUMENT_LABELS[documentType]}</p>
        {existing ? (
          <p className="text-sm text-muted-foreground">
            Uploaded {new Date(existing.updated_at).toLocaleString('en-IN')}
          </p>
        ) : (
          <p className="text-sm text-muted-foreground">Not uploaded yet</p>
        )}
      </div>
      <div className="flex items-center gap-2">
        {existing && (
          <Badge variant="secondary" className="gap-1">
            <CheckCircle2 className="size-3" /> Uploaded
          </Badge>
        )}
        {canUpload && (
          <>
            <input
              ref={inputRef}
              type="file"
              accept="application/pdf,image/jpeg,image/png"
              className="hidden"
              id={`file-${documentType}`}
              onChange={onFileChange}
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={isLoading}
              onClick={() => inputRef.current?.click()}
            >
              {isLoading ? <Loader2 className="animate-spin" /> : <Upload />}
              {existing ? 'Replace' : 'Upload'}
            </Button>
          </>
        )}
      </div>
      {error && (
        <div className="sm:basis-full">
          <Alert variant="destructive">{getErrorMessage(error)}</Alert>
        </div>
      )}
    </div>
  );
}

/** Seller KYC upload and verification status (Phase 3). Approval is manual Super
 * Admin review; see docs/requirements/open-business-decisions.md (D-10). */
export default function VerificationPage() {
  const profile = useGetSellerProfileQuery();

  if (profile.isLoading) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (profile.isError) {
    return (
      <div className="mx-auto max-w-3xl">
        <Alert variant="destructive">{getErrorMessage(profile.error)}</Alert>
      </div>
    );
  }

  const data = profile.data;
  if (!data) return null;

  const canUpload = UPLOADABLE_STATUSES.includes(data.status);
  const byType = new Map(data.documents.map((d) => [d.document_type, d]));

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Business verification</h1>
        <p className="text-sm text-muted-foreground">
          Upload your KYC documents so the Super Admin can verify your business.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="size-5" /> Verification status
            </CardTitle>
            <Badge variant={statusBadgeVariant(data.status)}>{STATUS_LABELS[data.status]}</Badge>
          </div>
          <CardDescription>
            {data.status === 'approved' &&
              'Your business is verified. You can now manage product listings once Phase 4 is available.'}
            {data.status === 'under_review' &&
              'Your documents are with the Super Admin for review.'}
            {data.status === 'pending_submission' &&
              'Upload all three documents below to submit for review.'}
            {data.status === 'rejected' && 'Your verification was rejected.'}
            {data.status === 'resubmission_required' &&
              'Please review the note below and re-upload the requested document(s).'}
            {data.status === 'suspended' && 'Your seller account is currently suspended.'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {(data.status === 'rejected' || data.status === 'resubmission_required') &&
            data.rejection_reason && <Alert variant="destructive">{data.rejection_reason}</Alert>}
          {data.status === 'suspended' && data.suspended_reason && (
            <Alert variant="destructive">{data.suspended_reason}</Alert>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Documents</CardTitle>
          <CardDescription>PDF, JPG or PNG, up to 10&nbsp;MB each.</CardDescription>
        </CardHeader>
        <CardContent>
          {REQUIRED_DOCUMENT_TYPES.map((type) => (
            <DocumentRow
              key={type}
              documentType={type}
              existing={byType.get(type)}
              canUpload={canUpload}
            />
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
