import type { SerializedError } from '@reduxjs/toolkit';
import type { FetchBaseQueryError } from '@reduxjs/toolkit/query';
import type { ApiErrorBody } from '@/types/api';

type AnyError = FetchBaseQueryError | SerializedError | undefined;

export function getErrorMessage(
  error: AnyError,
  fallback = 'Something went wrong. Please try again.',
): string {
  if (!error) return fallback;
  if ('status' in error) {
    if (error.status === 'FETCH_ERROR') return 'Cannot reach the server. Check your connection.';
    if (error.status === 'TIMEOUT_ERROR') return 'The server took too long to respond.';
    const body = error.data as Partial<ApiErrorBody> | undefined;
    if (body?.error?.message) return body.error.message;
  }
  return fallback;
}

export function getErrorCode(error: AnyError): string | undefined {
  if (error && 'status' in error) {
    return (error.data as Partial<ApiErrorBody> | undefined)?.error?.code;
  }
  return undefined;
}
