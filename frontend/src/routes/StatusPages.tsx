import { Compass, ShieldOff } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/hooks/useAuth';
import { homePathFor } from '@/portals/config';

function StatusPage({
  icon: Icon,
  code,
  title,
  text,
}: {
  icon: typeof Compass;
  code: string;
  title: string;
  text: string;
}) {
  const auth = useAuth();
  const target = auth.user ? homePathFor(auth.user.portals) : '/login';
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 p-6 text-center">
      <Icon className="size-12 text-muted-foreground" aria-hidden="true" />
      <p className="text-sm font-medium text-muted-foreground">{code}</p>
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="max-w-sm text-sm text-muted-foreground">{text}</p>
      <Button asChild className="mt-2">
        <Link to={target}>{auth.user ? 'Go to my portal' : 'Go to sign in'}</Link>
      </Button>
    </div>
  );
}

export function NotFoundPage() {
  return (
    <StatusPage
      icon={Compass}
      code="404"
      title="Page not found"
      text="The page you are looking for does not exist or has moved."
    />
  );
}

export function UnauthorizedPage() {
  return (
    <StatusPage
      icon={ShieldOff}
      code="403"
      title="Access denied"
      text="Your account does not have permission to open this portal."
    />
  );
}
