/** Read a non-HttpOnly cookie. Only the CSRF token is readable; auth tokens are HttpOnly. */
export function getCookie(name: string): string | null {
  const match = document.cookie.split('; ').find((part) => part.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.slice(name.length + 1)) : null;
}

export const CSRF_COOKIE = 'pcm_csrf';
