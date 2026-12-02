export type Role = 'customer' | 'seller' | 'super_admin';
export type PortalKey = 'customer' | 'seller' | 'admin';

export interface User {
  public_id: string;
  email: string;
  full_name: string;
  role: Role;
  portals: PortalKey[];
  email_verified: boolean;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, string[]> | null;
    request_id?: string;
  };
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Organization {
  id: string;
  name: string;
  org_type: 'customer' | 'seller';
  is_active: boolean;
  my_role: 'owner' | 'member' | null;
  created_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}
