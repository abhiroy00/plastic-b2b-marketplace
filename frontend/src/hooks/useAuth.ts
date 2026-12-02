import { useGetMeQuery } from '@/api/api';
import type { User } from '@/types/api';

export type AuthState =
  | { status: 'loading'; user: null }
  | { status: 'anonymous'; user: null }
  | { status: 'error'; user: null }
  | { status: 'authenticated'; user: User };

/** Derives session state from GET /auth/me/. It is the only source of truth; nothing is persisted. */
export function useAuth(): AuthState {
  const { data, error, isLoading } = useGetMeQuery();
  if (data) return { status: 'authenticated', user: data };
  if (isLoading) return { status: 'loading', user: null };
  if (error && 'status' in error && error.status === 401) {
    return { status: 'anonymous', user: null };
  }
  return { status: 'error', user: null };
}
