import { Loader2, Settings as SettingsIcon } from 'lucide-react';
import { useState } from 'react';
import { useGetAdminSettingsQuery, useUpsertAdminSettingMutation } from '@/api/api';
import { EmptyState } from '@/components/EmptyState';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input, Label } from '@/components/ui/input';
import { Skeleton } from '@/components/ui/skeleton';
import type { PlatformSetting } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

function EditSettingForm({ setting }: { setting: PlatformSetting }) {
  const [update, { isLoading, error, isSuccess }] = useUpsertAdminSettingMutation();
  const [value, setValue] = useState(JSON.stringify(setting.value));

  return (
    <form
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        try {
          update({ key: setting.key, value: JSON.parse(value) });
        } catch {
          // invalid JSON is caught by the server too; the mutation error surfaces it
          update({ key: setting.key, value });
        }
      }}
    >
      {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
      {isSuccess && <Alert variant="info">Saved.</Alert>}
      <Label htmlFor={`setting-${setting.key}`}>Value (JSON)</Label>
      <Input
        id={`setting-${setting.key}`}
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      <Button type="submit" size="sm" disabled={isLoading}>
        {isLoading && <Loader2 className="animate-spin" />} Save
      </Button>
    </form>
  );
}

function AddSettingForm() {
  const [create, { isLoading, error }] = useUpsertAdminSettingMutation();
  const [key, setKey] = useState('');
  const [value, setValue] = useState('');
  const [description, setDescription] = useState('');

  async function submit() {
    let parsed: unknown = value;
    try {
      parsed = JSON.parse(value);
    } catch {
      // plain string value - sent as-is
    }
    const result = await create({
      key: key.trim(),
      value: parsed,
      description: description.trim(),
    });
    if (!('error' in result)) {
      setKey('');
      setValue('');
      setDescription('');
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Add a setting</CardTitle>
        <CardDescription>
          Creates a new admin-configurable value - lets a future feature be tuned without a code
          change.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {error && <Alert variant="destructive">{getErrorMessage(error)}</Alert>}
        <div className="flex flex-wrap gap-3">
          <Input
            aria-label="New setting key"
            placeholder="key (e.g. support_email)"
            className="w-56"
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
          <Input
            aria-label="New setting value"
            placeholder="value"
            className="w-56"
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
          <Input
            aria-label="New setting description"
            placeholder="description (optional)"
            className="w-64"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>
        <Button type="button" size="sm" disabled={isLoading || !key.trim()} onClick={submit}>
          {isLoading && <Loader2 className="animate-spin" />} Add setting
        </Button>
      </CardContent>
    </Card>
  );
}

/** Super Admin's generic platform settings console (Phase 13, FR-ADM-03).
 * GST and commission (D-02/D-04) keep their own typed form on the Payments &
 * commission page - this is for any other configurable value, so a new one
 * never needs a code change. Never store secrets here (the model's own
 * rule) - this is business-configurable values, not credentials. */
export default function PlatformSettingsPage() {
  const settings = useGetAdminSettingsQuery();

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Platform settings</h1>
        <p className="text-sm text-muted-foreground">
          GST and commission are managed on the Payments &amp; commission page. Anything else
          configurable lives here.
        </p>
      </div>

      {settings.isLoading && (
        <div className="space-y-2" aria-busy="true">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      )}
      {settings.isError && <Alert variant="destructive">{getErrorMessage(settings.error)}</Alert>}
      {settings.data && settings.data.length === 0 && (
        <EmptyState icon={SettingsIcon} title="No generic settings configured yet" />
      )}
      {settings.data?.map((setting) => (
        <Card key={setting.key}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>{setting.key}</CardTitle>
              {setting.is_public && <Badge variant="secondary">Public</Badge>}
            </div>
            {setting.description && <CardDescription>{setting.description}</CardDescription>}
          </CardHeader>
          <CardContent>
            <EditSettingForm setting={setting} />
          </CardContent>
        </Card>
      ))}

      <AddSettingForm />
    </div>
  );
}
