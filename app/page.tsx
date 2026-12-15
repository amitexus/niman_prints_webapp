import { AppShell } from '@/components/app-shell';
import {
  Dashboard,
  type DashboardData,
} from '@/components/dashboard';
import {
  serverApi,
  ServerApiError,
} from '@/lib/server-api';

export const dynamic = 'force-dynamic';

export default async function Home() {
  let initialData: DashboardData | null = null;
  let loadError: string | null = null;

  try {
    initialData = (await serverApi(
      '/dashboard?days=30'
    )) as DashboardData;
  } catch (error) {
    console.error('Dashboard data request failed:', error);

    loadError =
      error instanceof ServerApiError && error.status === 401
        ? 'Your session has expired. Please sign in again.'
        : 'Dashboard data could not be loaded. Please try again.';
  }

  return (
    <AppShell>
      <Dashboard
        initialData={initialData}
        loadError={loadError}
      />
    </AppShell>
  );
}