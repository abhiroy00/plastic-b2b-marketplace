import {
  fetchBaseQuery,
  type BaseQueryApi,
  type BaseQueryFn,
  type FetchArgs,
  type FetchBaseQueryError,
} from '@reduxjs/toolkit/query/react';
import { CSRF_COOKIE, getCookie } from '@/lib/cookies';

// Same-origin absolute URL (Vite proxy in dev, Nginx in prod); cookies and CSRF need no CORS.
export const API_BASE = `${window.location.origin}/api/v1`;
const REQUEST_TIMEOUT_MS = 15_000;
const SAFE = new Set(['GET', 'HEAD', 'OPTIONS']);
// Calls that must never trigger a refresh-and-retry cycle.
const NO_REAUTH = ['/auth/login/', '/auth/refresh/', '/auth/logout/', '/auth/csrf/'];

const rawQuery = fetchBaseQuery({
  baseUrl: API_BASE,
  credentials: 'include', // HttpOnly cookies carry the session; no token is ever in JS
  timeout: REQUEST_TIMEOUT_MS,
  prepareHeaders: (headers) => {
    const csrf = getCookie(CSRF_COOKIE);
    if (csrf) headers.set('X-CSRFToken', csrf);
    return headers;
  },
});

type Extra = Parameters<typeof rawQuery>[2];

let refreshInFlight: Promise<boolean> | null = null;

async function ensureCsrf(api: BaseQueryApi, extra: Extra) {
  if (!getCookie(CSRF_COOKIE)) await rawQuery('/auth/csrf/', api, extra);
}

/** Single-flight session refresh: concurrent 401s share one refresh call. */
function refreshSession(api: BaseQueryApi, extra: Extra): Promise<boolean> {
  refreshInFlight ??= (async () => {
    await ensureCsrf(api, extra);
    const res = await rawQuery({ url: '/auth/refresh/', method: 'POST' }, api, extra);
    return !res.error;
  })().finally(() => {
    refreshInFlight = null;
  });
  return refreshInFlight;
}

export const baseQueryWithReauth: BaseQueryFn<
  string | FetchArgs,
  unknown,
  FetchBaseQueryError
> = async (args, api, extra) => {
  const req = typeof args === 'string' ? { url: args } : args;
  const method = ('method' in req && req.method ? req.method : 'GET').toUpperCase();
  if (!SAFE.has(method)) await ensureCsrf(api, extra);

  let result = await rawQuery(args, api, extra);
  if (result.error?.status === 401 && !NO_REAUTH.some((p) => req.url.startsWith(p))) {
    if (await refreshSession(api, extra)) {
      result = await rawQuery(args, api, extra);
    }
  }
  return result;
};
