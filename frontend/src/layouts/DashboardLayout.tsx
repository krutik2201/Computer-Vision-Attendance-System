import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Navbar } from './Navbar';
import { useSidebarStore } from '@/store/sidebarStore';
import { cn } from '@/utils';

export function DashboardLayout() {
  const { isCollapsed } = useSidebarStore();

  return (
    <div className="min-h-screen bg-surface-50 dark:bg-surface-950">
      <Sidebar />
      <div
        className={cn(
          'transition-all duration-300',
          'lg:ml-[var(--sidebar-width)]',
          isCollapsed && 'lg:ml-[var(--sidebar-collapsed-width)]',
        )}
      >
        <Navbar />
        <main className="p-4 lg:p-6 max-w-[1600px] mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
