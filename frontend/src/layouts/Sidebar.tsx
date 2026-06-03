import { NavLink, useLocation } from 'react-router-dom';
import { useSidebarStore } from '@/store/sidebarStore';
import { useAuthStore } from '@/store/authStore';
import { cn } from '@/utils';
import {
  LayoutDashboard,
  ClipboardCheck,
  ScanFace,
  ScrollText,
  Camera,
  BarChart3,
  FileText,
  Settings,
  ChevronLeft,
  Activity,
  X,
  ScanLine,
} from 'lucide-react';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, roles: ['admin', 'teacher', 'student'] },
  { name: 'Attendance', href: '/attendance', icon: ClipboardCheck, roles: ['admin', 'teacher', 'student'] },
  { name: 'Face Registration', href: '/face-registration', icon: ScanFace, roles: ['admin', 'teacher', 'student'] },
  { name: 'Recognition Logs', href: '/recognition-logs', icon: ScrollText, roles: ['admin', 'teacher'] },
  { name: 'Live Monitoring', href: '/monitoring', icon: Activity, roles: ['admin', 'teacher'] },
  { name: 'Cameras', href: '/cameras', icon: Camera, roles: ['admin'] },
  { name: 'Analytics', href: '/analytics', icon: BarChart3, roles: ['admin', 'teacher'] },
  { name: 'Reports', href: '/reports', icon: FileText, roles: ['admin', 'teacher'] },
  { name: 'Settings', href: '/settings', icon: Settings, roles: ['admin', 'teacher', 'student'] },
];

export function Sidebar() {
  const { isCollapsed, toggle, isMobileOpen, closeMobile } = useSidebarStore();
  const { role } = useAuthStore();
  const location = useLocation();

  const filteredNav = navigation.filter((item) => role && item.roles.includes(role));

  return (
    <>
      {/* Mobile Overlay */}
      {isMobileOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden backdrop-blur-sm"
          onClick={closeMobile}
        />
      )}

      <aside
        className={cn(
          'fixed top-0 left-0 h-full z-50 flex flex-col',
          'bg-white dark:bg-surface-900 border-r border-surface-200 dark:border-surface-800',
          'transition-all duration-300 ease-in-out',
          // Desktop
          'hidden lg:flex',
          isCollapsed ? 'w-[var(--sidebar-collapsed-width)]' : 'w-[var(--sidebar-width)]',
        )}
      >
        {/* Logo */}
        <div className="h-[var(--navbar-height)] flex items-center px-4 border-b border-surface-200 dark:border-surface-800">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-500 to-accent-600 flex items-center justify-center flex-shrink-0 shadow-lg shadow-primary-500/25">
              <ScanLine className="w-5 h-5 text-white" />
            </div>
            {!isCollapsed && (
              <div className="animate-fade-in">
                <h1 className="text-sm font-bold text-surface-900 dark:text-white leading-tight">
                  CV Attendance
                </h1>
                <p className="text-[10px] text-surface-400 font-medium">Smart Recognition</p>
              </div>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {filteredNav.map((item) => {
            const isActive = location.pathname === item.href || location.pathname.startsWith(item.href + '/');
            return (
              <NavLink
                key={item.href}
                to={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium',
                  'transition-all duration-200 group relative',
                  isActive
                    ? 'bg-primary-50 dark:bg-primary-500/10 text-primary-600 dark:text-primary-400'
                    : 'text-surface-600 dark:text-surface-400 hover:bg-surface-100 dark:hover:bg-surface-800 hover:text-surface-900 dark:hover:text-surface-100',
                )}
                title={isCollapsed ? item.name : undefined}
              >
                {isActive && (
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-primary-500 rounded-r-full" />
                )}
                <item.icon className={cn(
                  'w-5 h-5 flex-shrink-0',
                  isActive ? 'text-primary-600 dark:text-primary-400' : 'text-surface-400 group-hover:text-surface-600 dark:group-hover:text-surface-300'
                )} />
                {!isCollapsed && <span>{item.name}</span>}
              </NavLink>
            );
          })}
        </nav>

        {/* Collapse Toggle */}
        <div className="p-3 border-t border-surface-200 dark:border-surface-800">
          <button
            onClick={toggle}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-sm text-surface-500 dark:text-surface-400 hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors"
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <ChevronLeft className={cn(
              'w-4 h-4 transition-transform duration-300',
              isCollapsed && 'rotate-180'
            )} />
            {!isCollapsed && <span>Collapse</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Sidebar */}
      <aside
        className={cn(
          'fixed top-0 left-0 h-full z-50 w-[280px] flex flex-col lg:hidden',
          'bg-white dark:bg-surface-900 border-r border-surface-200 dark:border-surface-800',
          'transition-transform duration-300 ease-in-out',
          isMobileOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="h-[var(--navbar-height)] flex items-center justify-between px-4 border-b border-surface-200 dark:border-surface-800">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-500 to-accent-600 flex items-center justify-center shadow-lg shadow-primary-500/25">
              <ScanLine className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-surface-900 dark:text-white">CV Attendance</h1>
              <p className="text-[10px] text-surface-400 font-medium">Smart Recognition</p>
            </div>
          </div>
          <button onClick={closeMobile} className="p-1.5 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800" aria-label="Close sidebar">
            <X className="w-5 h-5 text-surface-500" />
          </button>
        </div>
        <nav className="flex-1 overflow-y-auto py-4 px-3 space-y-1">
          {filteredNav.map((item) => {
            const isActive = location.pathname === item.href;
            return (
              <NavLink
                key={item.href}
                to={item.href}
                onClick={closeMobile}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200',
                  isActive
                    ? 'bg-primary-50 dark:bg-primary-500/10 text-primary-600 dark:text-primary-400'
                    : 'text-surface-600 dark:text-surface-400 hover:bg-surface-100 dark:hover:bg-surface-800',
                )}
              >
                <item.icon className="w-5 h-5" />
                <span>{item.name}</span>
              </NavLink>
            );
          })}
        </nav>
      </aside>
    </>
  );
}
