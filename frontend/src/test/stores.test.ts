import { describe, it, expect } from 'vitest';
import { useAuthStore } from '@/store/authStore';
import { useThemeStore } from '@/store/themeStore';
import { useNotificationStore } from '@/store/notificationStore';
import { useSidebarStore } from '@/store/sidebarStore';

describe('useAuthStore', () => {
  it('starts with no authentication', () => {
    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.accessToken).toBeNull();
    expect(state.user).toBeNull();
  });

  it('logs out correctly', () => {
    const store = useAuthStore.getState();
    store.logout();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(useAuthStore.getState().accessToken).toBeNull();
  });

  it('detects expired token when no token exists', () => {
    const state = useAuthStore.getState();
    expect(state.isTokenExpired()).toBe(true);
  });

  it('hasRole returns false when not authenticated', () => {
    const state = useAuthStore.getState();
    expect(state.hasRole('admin')).toBe(false);
    expect(state.hasRole('student', 'teacher')).toBe(false);
  });
});

describe('useNotificationStore', () => {
  it('starts with empty notifications', () => {
    const state = useNotificationStore.getState();
    expect(state.notifications).toHaveLength(0);
    expect(state.unreadCount).toBe(0);
  });

  it('adds notification and increments count', () => {
    const store = useNotificationStore.getState();
    store.addNotification({
      id: 'test-1',
      type: 'attendance',
      title: 'Test',
      message: 'Test message',
      is_read: false,
      created_at: new Date().toISOString(),
    });
    const state = useNotificationStore.getState();
    expect(state.notifications).toHaveLength(1);
    expect(state.unreadCount).toBe(1);
  });

  it('marks notification as read', () => {
    const store = useNotificationStore.getState();
    store.markAsRead('test-1');
    expect(useNotificationStore.getState().unreadCount).toBe(0);
  });

  it('clears all notifications', () => {
    const store = useNotificationStore.getState();
    store.clearAll();
    expect(useNotificationStore.getState().notifications).toHaveLength(0);
  });
});

describe('useSidebarStore', () => {
  it('starts expanded', () => {
    const state = useSidebarStore.getState();
    expect(state.isCollapsed).toBe(false);
  });

  it('toggles collapsed state', () => {
    const store = useSidebarStore.getState();
    store.toggle();
    expect(useSidebarStore.getState().isCollapsed).toBe(true);
    store.toggle();
    expect(useSidebarStore.getState().isCollapsed).toBe(false);
  });

  it('manages mobile state', () => {
    const store = useSidebarStore.getState();
    store.toggleMobile();
    expect(useSidebarStore.getState().isMobileOpen).toBe(true);
    store.closeMobile();
    expect(useSidebarStore.getState().isMobileOpen).toBe(false);
  });
});
