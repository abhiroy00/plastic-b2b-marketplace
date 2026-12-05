import { Loader2, MessageSquare } from 'lucide-react';
import { useState } from 'react';
import {
  useGetAdminMessagesQuery,
  useGetMyMessagesQuery,
  useGetSellerMessagesQuery,
  usePostAdminMessageMutation,
  usePostMyMessageMutation,
  usePostSellerMessageMutation,
} from '@/api/api';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import type { AdminMessage, Message, MessageAudience } from '@/types/api';
import { getErrorMessage } from '@/utils/errors';

const SENDER_LABEL: Record<Message['sender_role'], string> = {
  customer: 'You',
  seller: 'You',
  admin: 'Super Admin',
};

const AUDIENCE_OPTIONS: { value: MessageAudience; label: string }[] = [
  { value: 'customer', label: 'Relay to customer' },
  { value: 'seller', label: 'Relay to seller' },
  { value: 'both', label: 'Relay to both' },
  { value: 'internal', label: 'Internal note only' },
];

function MessageList({
  messages,
  selfRole,
}: {
  messages: Message[];
  selfRole: Message['sender_role'];
}) {
  if (messages.length === 0) {
    return <p className="text-sm text-muted-foreground">No messages yet.</p>;
  }
  return (
    <ul className="max-h-64 space-y-2 overflow-y-auto">
      {messages.map((m) => (
        <li
          key={m.id}
          className={
            m.sender_role === selfRole
              ? 'ml-auto max-w-[80%] rounded-md bg-primary/10 px-3 py-2 text-sm'
              : 'max-w-[80%] rounded-md bg-muted px-3 py-2 text-sm'
          }
        >
          <p className="text-xs font-medium text-muted-foreground">
            {SENDER_LABEL[m.sender_role]}
            {'audience' in m && (m as AdminMessage).audience === 'internal' && ' (internal note)'}
          </p>
          <p>{m.body}</p>
        </li>
      ))}
    </ul>
  );
}

/** Phase 11 (communications half, D-05): admin-mediated messaging per
 * requirement assignment. A customer or seller only ever sees their own
 * side's messages (and Super Admin's relays) - never the other party's raw
 * message, since customer and seller must never communicate directly. */
export function MessageThread({
  role,
  assignmentId,
}: {
  role: 'customer' | 'seller' | 'admin';
  assignmentId: string;
}) {
  const [open, setOpen] = useState(false);
  const [body, setBody] = useState('');
  const [audience, setAudience] = useState<MessageAudience>('customer');

  const myMessages = useGetMyMessagesQuery(assignmentId, { skip: !open || role !== 'customer' });
  const sellerMessages = useGetSellerMessagesQuery(assignmentId, {
    skip: !open || role !== 'seller',
  });
  const adminMessages = useGetAdminMessagesQuery(assignmentId, {
    skip: !open || role !== 'admin',
  });
  const [postMy, postMyState] = usePostMyMessageMutation();
  const [postSeller, postSellerState] = usePostSellerMessageMutation();
  const [postAdmin, postAdminState] = usePostAdminMessageMutation();

  const query =
    role === 'customer' ? myMessages : role === 'seller' ? sellerMessages : adminMessages;
  const posting =
    role === 'customer'
      ? postMyState.isLoading
      : role === 'seller'
        ? postSellerState.isLoading
        : postAdminState.isLoading;
  const postError =
    role === 'customer'
      ? postMyState.error
      : role === 'seller'
        ? postSellerState.error
        : postAdminState.error;

  if (!open) {
    return (
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen(true)}>
        <MessageSquare /> Messages
      </Button>
    );
  }

  async function send() {
    const trimmed = body.trim();
    if (!trimmed) return;
    const result =
      role === 'customer'
        ? await postMy({ assignmentId, body: trimmed })
        : role === 'seller'
          ? await postSeller({ assignmentId, body: trimmed })
          : await postAdmin({ assignmentId, body: trimmed, audience });
    if (!('error' in result)) setBody('');
  }

  return (
    <div className="space-y-2 rounded-md border p-3">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium">Messages</p>
        <Button type="button" variant="ghost" size="sm" onClick={() => setOpen(false)}>
          Hide
        </Button>
      </div>

      {query.isLoading && <p className="text-sm text-muted-foreground">Loading…</p>}
      {query.isError && <Alert variant="destructive">{getErrorMessage(query.error)}</Alert>}
      {query.data && <MessageList messages={query.data} selfRole={role} />}

      {postError && <Alert variant="destructive">{getErrorMessage(postError)}</Alert>}
      <div className="flex flex-wrap items-center gap-2">
        {role === 'admin' && (
          <select
            aria-label="Relay to"
            className="rounded-md border border-input bg-card px-2 py-1.5 text-sm"
            value={audience}
            onChange={(e) => setAudience(e.target.value as MessageAudience)}
          >
            {AUDIENCE_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        )}
        <input
          aria-label="Message"
          className="min-w-0 flex-1 rounded-md border border-input bg-card px-3 py-1.5 text-sm"
          value={body}
          onChange={(e) => setBody(e.target.value)}
          placeholder="Write a message…"
        />
        <Button type="button" size="sm" disabled={posting || !body.trim()} onClick={send}>
          {posting && <Loader2 className="animate-spin" />} Send
        </Button>
      </div>
    </div>
  );
}
