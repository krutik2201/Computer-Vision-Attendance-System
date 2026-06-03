import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSidebarStore } from '@/store/sidebarStore';
import { useAuthStore } from '@/store/authStore';
import { useThemeStore } from '@/store/themeStore';
import { useNotificationStore } from '@/store/notificationStore';
import { getInitials, getRelativeTime, cn } from '@/utils';
import {
  Search,
  Bell,
  Sun,
  Moon,
  Menu,
  LogOut,
  User,
  ChevronDown,
  Check,
  X,
} from 'lucide-react';

export function Navbar() {
  const { toggleMobile } = useSidebarStore();
  const { user, logout } = useAuthStore();
  const { resolvedTheme, toggleTheme } = useThemeStore();
  const { notifications, unreadCount, markAsRead, markAllAsRead, isOpen, toggleDrawer, setOpen } = useNotificationStore();
  const navigate = useNavigate();

  const [showProfile, setShowProfile] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const profileRef = useRef<HTMLDivElement>(null);
  const notifRef = useRef<HTMLDivElement>(null);

  // Close dropdowns on outside click
  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) {
        setShowProfile(false);
      }
      if (notifRef.current && !notifRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, [setOpen]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="h-[var(--navbar-height)] bg-white/80 dark:bg-surface-900/80 backdrop-blur-xl border-b border-surface-200 dark:border-surface-800 sticky top-0 z-30">
      <div className="h-full flex items-center justify-between px-4 lg:px-6">
        {/* Left: Mobile menu + Search */}
        <div className="flex items-center gap-3">
          <button
            onClick={toggleMobile}
            className="lg:hidden p-2 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors"
            aria-label="Toggle menu"
          >
            <Menu className="w-5 h-5 text-surface-600 dark:text-surface-400" />
          </button>

          <div className="hidden sm:flex items-center gap-2 bg-surface-100 dark:bg-surface-800 rounded-lg px-3 py-2 w-64 lg:w-80 transition-all focus-within:ring-2 focus-within:ring-primary-500/30 focus-within:bg-white dark:focus-within:bg-surface-700">
            <Search className="w-4 h-4 text-surface-400" />
            <input
              type="text"
              placeholder="Search..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="bg-transparent border-none outline-none text-sm text-surface-900 dark:text-surface-100 placeholder:text-surface-400 w-full"
              aria-label="Search"
            />
          </div>
        </div>

        {/* Right: Actions */}
        <div className="flex items-center gap-2">
          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="p-2.5 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800 transition-all duration-200 group"
            aria-label="Toggle theme"
          >
            {resolvedTheme === 'dark' ? (
              <Sun className="w-5 h-5 text-surface-400 group-hover:text-warning-500 transition-colors" />
            ) : (
              <Moon className="w-5 h-5 text-surface-400 group-hover:text-primary-500 transition-colors" />
            )}
          </button>

          {/* Notifications */}
          <div className="relative" ref={notifRef}>
            <button
              onClick={toggleDrawer}
              className="p-2.5 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors relative"
              aria-label="Notifications"
            >
              <Bell className="w-5 h-5 text-surface-400" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-4.5 h-4.5 bg-danger-500 text-white text-[10px] font-bold rounded-full flex items-center justify-center animate-scale-in">
                  {unreadCount > 9 ? '9+' : unreadCount}
                </span>
              )}
            </button>

            {isOpen && (
              <div className="absolute right-0 top-full mt-2 w-80 sm:w-96 card shadow-xl overflow-hidden animate-scale-in z-50">
                <div className="p-4 border-b border-surface-200 dark:border-surface-700 flex items-center justify-between">
                  <h3 className="font-semibold text-surface-900 dark:text-white">Notifications</h3>
                  {unreadCount > 0 && (
                    <button
                      onClick={markAllAsRead}
                      className="text-xs text-primary-600 dark:text-primary-400 hover:underline font-medium"
                    >
                      Mark all read
                    </button>
                  )}
                </div>
                <div className="max-h-80 overflow-y-auto divide-y divide-surface-100 dark:divide-surface-800">
                  {notifications.length === 0 ? (
                    <div className="p-8 text-center">
                      <Bell className="w-8 h-8 text-surface-300 mx-auto mb-2" />
                      <p className="text-sm text-surface-400">No notifications yet</p>
                    </div>
                  ) : (
                    notifications.slice(0, 10).map((notif) => (
                      <div
                        key={notif.id}
                        className={cn(
                          'p-3 flex items-start gap-3 hover:bg-surface-50 dark:hover:bg-surface-800/50 transition-colors cursor-pointer',
                          !notif.is_read && 'bg-primary-50/50 dark:bg-primary-500/5'
                        )}
                        onClick={() => markAsRead(notif.id)}
                      >
                        <div className={cn(
                          'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5',
                          notif.type === 'attendance' && 'bg-success-500/10 text-success-500',
                          notif.type === 'recognition' && 'bg-primary-500/10 text-primary-500',
                          notif.type === 'unknown_face' && 'bg-danger-500/10 text-danger-500',
                          notif.type === 'system' && 'bg-surface-500/10 text-surface-500',
                        )}>
                          {notif.type === 'attendance' && <Check className="w-4 h-4" />}
                          {notif.type === 'recognition' && <User className="w-4 h-4" />}
                          {notif.type === 'unknown_face' && <X className="w-4 h-4" />}
                          {notif.type === 'system' && <Bell className="w-4 h-4" />}
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium text-surface-900 dark:text-surface-100 truncate">
                            {notif.title}
                          </p>
                          <p className="text-xs text-surface-500 mt-0.5 truncate">{notif.message}</p>
                          <p className="text-[10px] text-surface-400 mt-1">{getRelativeTime(notif.created_at)}</p>
                        </div>
                        {!notif.is_read && (
                          <div className="w-2 h-2 bg-primary-500 rounded-full flex-shrink-0 mt-2" />
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>

          {/* User Profile */}
          <div className="relative" ref={profileRef}>
            <button
              onClick={() => setShowProfile(!showProfile)}
              className="flex items-center gap-2.5 px-2 py-1.5 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors"
              aria-label="User menu"
            >
              <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary-500 to-accent-600 flex items-center justify-center text-white text-xs font-bold shadow-sm">
                {user ? getInitials(user.full_name) : '??'}
              </div>
              <div className="hidden md:block text-left">
                <p className="text-sm font-medium text-surface-900 dark:text-surface-100 leading-tight">
                  {user?.full_name || 'User'}
                </p>
                <p className="text-[10px] text-surface-400 capitalize">{user?.role?.display_name || 'User'}</p>
              </div>
              <ChevronDown className="w-4 h-4 text-surface-400 hidden md:block" />
            </button>

            {showProfile && (
              <div className="absolute right-0 top-full mt-2 w-56 card shadow-xl overflow-hidden animate-scale-in z-50">
                <div className="p-3 border-b border-surface-200 dark:border-surface-700">
                  <p className="text-sm font-semibold text-surface-900 dark:text-white">{user?.full_name}</p>
                  <p className="text-xs text-surface-400 truncate">{user?.email}</p>
                </div>
                <div className="p-1">
                  <button
                    onClick={() => { setShowProfile(false); navigate('/profile'); }}
                    className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-surface-700 dark:text-surface-300 hover:bg-surface-100 dark:hover:bg-surface-800 rounded-lg transition-colors"
                  >
                    <User className="w-4 h-4" /> Profile
                  </button>
                  <button
                    onClick={() => { setShowProfile(false); handleLogout(); }}
                    className="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-danger-600 hover:bg-danger-50 dark:hover:bg-danger-500/10 rounded-lg transition-colors"
                  >
                    <LogOut className="w-4 h-4" /> Logout
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
