import { lazy, Suspense } from 'react';
import { createBrowserRouter, Navigate, RouterProvider } from 'react-router-dom';
import { ProtectedRoute } from './ProtectedRoute';
import { DashboardLayout } from '@/layouts/DashboardLayout';
import { PageLoader } from '@/components/ui/PageLoader';

// ── Lazy-loaded pages ────────────────────────────────────────────────
const LoginPage = lazy(() => import('@/pages/auth/LoginPage'));
const RegisterPage = lazy(() => import('@/pages/auth/RegisterPage'));
const ForgotPasswordPage = lazy(() => import('@/pages/auth/ForgotPasswordPage'));
const ResetPasswordPage = lazy(() => import('@/pages/auth/ResetPasswordPage'));
const UnauthorizedPage = lazy(() => import('@/pages/auth/UnauthorizedPage'));
const SessionExpiredPage = lazy(() => import('@/pages/auth/SessionExpiredPage'));

const DashboardPage = lazy(() => import('@/pages/dashboard/DashboardPage'));
const AttendancePage = lazy(() => import('@/pages/attendance/AttendancePage'));
const AttendanceDetailsPage = lazy(() => import('@/pages/attendance/AttendanceDetailsPage'));
const FaceRegistrationPage = lazy(() => import('@/pages/recognition/FaceRegistrationPage'));
const RecognitionLogsPage = lazy(() => import('@/pages/recognition/RecognitionLogsPage'));
const MonitoringPage = lazy(() => import('@/pages/recognition/MonitoringPage'));
const CamerasPage = lazy(() => import('@/pages/cameras/CamerasPage'));
const AnalyticsPage = lazy(() => import('@/pages/analytics/AnalyticsPage'));
const ReportsPage = lazy(() => import('@/pages/reports/ReportsPage'));
const ProfilePage = lazy(() => import('@/pages/profile/ProfilePage'));
const SettingsPage = lazy(() => import('@/pages/settings/SettingsPage'));

function SuspenseWrapper({ children }: { children: React.ReactNode }) {
  return <Suspense fallback={<PageLoader />}>{children}</Suspense>;
}

const router = createBrowserRouter([
  // ── Public routes ────────────────────────────────────────────────
  {
    path: '/login',
    element: <SuspenseWrapper><LoginPage /></SuspenseWrapper>,
  },
  {
    path: '/register',
    element: <SuspenseWrapper><RegisterPage /></SuspenseWrapper>,
  },
  {
    path: '/forgot-password',
    element: <SuspenseWrapper><ForgotPasswordPage /></SuspenseWrapper>,
  },
  {
    path: '/reset-password',
    element: <SuspenseWrapper><ResetPasswordPage /></SuspenseWrapper>,
  },
  {
    path: '/unauthorized',
    element: <SuspenseWrapper><UnauthorizedPage /></SuspenseWrapper>,
  },
  {
    path: '/session-expired',
    element: <SuspenseWrapper><SessionExpiredPage /></SuspenseWrapper>,
  },

  // ── Protected routes ─────────────────────────────────────────────
  {
    path: '/',
    element: (
      <ProtectedRoute>
        <DashboardLayout />
      </ProtectedRoute>
    ),
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      {
        path: 'dashboard',
        element: <SuspenseWrapper><DashboardPage /></SuspenseWrapper>,
      },
      {
        path: 'attendance',
        element: <SuspenseWrapper><AttendancePage /></SuspenseWrapper>,
      },
      {
        path: 'attendance/:id',
        element: <SuspenseWrapper><AttendanceDetailsPage /></SuspenseWrapper>,
      },
      {
        path: 'face-registration',
        element: <SuspenseWrapper><FaceRegistrationPage /></SuspenseWrapper>,
      },
      {
        path: 'recognition-logs',
        element: (
          <ProtectedRoute allowedRoles={['admin', 'teacher']}>
            <SuspenseWrapper><RecognitionLogsPage /></SuspenseWrapper>
          </ProtectedRoute>
        ),
      },
      {
        path: 'monitoring',
        element: (
          <ProtectedRoute allowedRoles={['admin', 'teacher']}>
            <SuspenseWrapper><MonitoringPage /></SuspenseWrapper>
          </ProtectedRoute>
        ),
      },
      {
        path: 'cameras',
        element: (
          <ProtectedRoute allowedRoles={['admin']}>
            <SuspenseWrapper><CamerasPage /></SuspenseWrapper>
          </ProtectedRoute>
        ),
      },
      {
        path: 'analytics',
        element: (
          <ProtectedRoute allowedRoles={['admin', 'teacher']}>
            <SuspenseWrapper><AnalyticsPage /></SuspenseWrapper>
          </ProtectedRoute>
        ),
      },
      {
        path: 'reports',
        element: (
          <ProtectedRoute allowedRoles={['admin', 'teacher']}>
            <SuspenseWrapper><ReportsPage /></SuspenseWrapper>
          </ProtectedRoute>
        ),
      },
      {
        path: 'profile',
        element: <SuspenseWrapper><ProfilePage /></SuspenseWrapper>,
      },
      {
        path: 'settings',
        element: <SuspenseWrapper><SettingsPage /></SuspenseWrapper>,
      },
    ],
  },

  // ── Catch-all ────────────────────────────────────────────────────
  {
    path: '*',
    element: <Navigate to="/dashboard" replace />,
  },
]);

export function AppRouter() {
  return <RouterProvider router={router} />;
}
