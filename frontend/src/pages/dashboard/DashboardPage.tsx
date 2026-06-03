import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Users, UserCheck, UserX, Camera, Activity, Clock,
  TrendingUp, ArrowRight, ScanFace, FileText, BarChart3,
} from 'lucide-react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell,
} from 'recharts';
import { StatCard } from '@/components/ui/StatCard';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SkeletonCard } from '@/components/ui/PageLoader';
import { useAuthStore } from '@/store/authStore';
import { analyticsAPI, attendanceAPI, camerasAPI } from '@/api/endpoints';
import { formatTime, getRelativeTime, cn } from '@/utils';
import type { DashboardStats, DailyStats, AttendanceRecord, Camera as CameraType } from '@/types';

const CHART_COLORS = ['#3b82f6', '#22c55e', '#eab308', '#ef4444'];
const PIE_COLORS = ['#22c55e', '#ef4444', '#eab308'];

export default function DashboardPage() {
  const { user, hasRole } = useAuthStore();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [dailyData, setDailyData] = useState<DailyStats[]>([]);
  const [recentAttendance, setRecentAttendance] = useState<AttendanceRecord[]>([]);
  const [cameras, setCameras] = useState<CameraType[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [statsData, daily] = await Promise.all([
          hasRole('admin', 'teacher') ? analyticsAPI.getDashboard() : null,
          hasRole('admin', 'teacher') ? analyticsAPI.getDailyStats(14) : null,
        ]);
        
        if (statsData) setStats(statsData);
        if (daily) setDailyData(daily);

        // Fetch recent attendance
        try {
          const attendance = hasRole('admin', 'teacher')
            ? await attendanceAPI.listAttendance({ page: 1, size: 5 })
            : await attendanceAPI.getMyHistory({ page: 1, size: 5 });
          setRecentAttendance(attendance.items);
        } catch { /* ignore */ }

        // Fetch cameras
        try {
          const cams = await camerasAPI.listCameras();
          setCameras(cams);
        } catch { /* ignore */ }
      } catch (err) {
        console.error('Dashboard fetch error:', err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [hasRole]);

  const pieData = stats ? [
    { name: 'Present', value: stats.present_today },
    { name: 'Absent', value: stats.absent_today },
    { name: 'Late', value: stats.late_today },
  ] : [];

  if (loading) {
    return (
      <div className="space-y-6 animate-fade-in">
        <div><div className="skeleton h-8 w-48 mb-2" /><div className="skeleton h-4 w-72" /></div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white">
          Welcome back, {user?.full_name?.split(' ')[0]} 👋
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">
          Here's what's happening today with your attendance system.
        </p>
      </div>

      {/* Stats Grid */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Present Today"
            value={stats.present_today}
            change={`${(stats.attendance_rate * 100).toFixed(1)}% rate`}
            changeType="positive"
            icon={<UserCheck className="w-6 h-6" />}
            iconBg="bg-success-500/10 text-success-600 dark:text-success-400"
          />
          <StatCard
            title="Absent Today"
            value={stats.absent_today}
            icon={<UserX className="w-6 h-6" />}
            iconBg="bg-danger-500/10 text-danger-600 dark:text-danger-400"
          />
          <StatCard
            title="Total Users"
            value={stats.total_users}
            change={`${stats.total_students} students`}
            changeType="neutral"
            icon={<Users className="w-6 h-6" />}
            iconBg="bg-primary-500/10 text-primary-600 dark:text-primary-400"
          />
          <StatCard
            title="Cameras Online"
            value={stats.cameras_online}
            change={`${stats.late_today} late today`}
            changeType={stats.late_today > 0 ? 'negative' : 'neutral'}
            icon={<Camera className="w-6 h-6" />}
            iconBg="bg-accent-500/10 text-accent-600 dark:text-accent-400"
          />
        </div>
      )}

      {/* Quick Actions (Student) */}
      {hasRole('student') && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Link to="/face-registration" className="card-hover p-6 flex items-center gap-4 group">
            <div className="w-12 h-12 rounded-xl bg-primary-500/10 flex items-center justify-center group-hover:bg-primary-500/20 transition-colors">
              <ScanFace className="w-6 h-6 text-primary-500" />
            </div>
            <div>
              <h3 className="font-semibold text-surface-900 dark:text-white">Register Face</h3>
              <p className="text-xs text-surface-400">Enroll your face for attendance</p>
            </div>
          </Link>
          <Link to="/attendance" className="card-hover p-6 flex items-center gap-4 group">
            <div className="w-12 h-12 rounded-xl bg-success-500/10 flex items-center justify-center group-hover:bg-success-500/20 transition-colors">
              <Clock className="w-6 h-6 text-success-500" />
            </div>
            <div>
              <h3 className="font-semibold text-surface-900 dark:text-white">My Attendance</h3>
              <p className="text-xs text-surface-400">View your attendance history</p>
            </div>
          </Link>
          <Link to="/profile" className="card-hover p-6 flex items-center gap-4 group">
            <div className="w-12 h-12 rounded-xl bg-accent-500/10 flex items-center justify-center group-hover:bg-accent-500/20 transition-colors">
              <Users className="w-6 h-6 text-accent-500" />
            </div>
            <div>
              <h3 className="font-semibold text-surface-900 dark:text-white">My Profile</h3>
              <p className="text-xs text-surface-400">Manage your account</p>
            </div>
          </Link>
        </div>
      )}

      {/* Charts Row */}
      {hasRole('admin', 'teacher') && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Attendance Trend Chart */}
          <div className="lg:col-span-2 card p-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h3 className="font-semibold text-surface-900 dark:text-white">Attendance Trend</h3>
                <p className="text-xs text-surface-400 mt-0.5">Last 14 days overview</p>
              </div>
              <Link to="/analytics" className="text-xs text-primary-600 dark:text-primary-400 hover:underline flex items-center gap-1 font-medium">
                View Analytics <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={dailyData}>
                  <defs>
                    <linearGradient id="colorPresent" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorAbsent" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-200)" />
                  <XAxis
                    dataKey="date"
                    tick={{ fontSize: 11, fill: 'var(--color-surface-400)' }}
                    tickFormatter={(v) => new Date(v).toLocaleDateString('en', { month: 'short', day: 'numeric' })}
                  />
                  <YAxis tick={{ fontSize: 11, fill: 'var(--color-surface-400)' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--color-surface-900)',
                      border: 'none',
                      borderRadius: '8px',
                      color: 'white',
                      fontSize: '12px',
                    }}
                  />
                  <Area type="monotone" dataKey="present" stroke="#22c55e" fill="url(#colorPresent)" strokeWidth={2} />
                  <Area type="monotone" dataKey="absent" stroke="#ef4444" fill="url(#colorAbsent)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Pie Chart */}
          <div className="card p-6">
            <h3 className="font-semibold text-surface-900 dark:text-white mb-2">Today's Summary</h3>
            <p className="text-xs text-surface-400 mb-6">Attendance distribution</p>
            <div className="h-48 flex items-center justify-center">
              {pieData.some(d => d.value > 0) ? (
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={pieData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={75}
                      paddingAngle={4}
                      dataKey="value"
                    >
                      {pieData.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <p className="text-sm text-surface-400">No data yet</p>
              )}
            </div>
            <div className="mt-4 space-y-2">
              {pieData.map((item, i) => (
                <div key={item.name} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: PIE_COLORS[i] }} />
                    <span className="text-surface-600 dark:text-surface-400">{item.name}</span>
                  </div>
                  <span className="font-semibold text-surface-900 dark:text-white">{item.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Bottom Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Attendance */}
        <div className="card overflow-hidden">
          <div className="p-4 border-b border-surface-200 dark:border-surface-700 flex items-center justify-between">
            <h3 className="font-semibold text-surface-900 dark:text-white">Recent Attendance</h3>
            <Link to="/attendance" className="text-xs text-primary-600 dark:text-primary-400 hover:underline font-medium flex items-center gap-1">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {recentAttendance.length === 0 ? (
            <div className="p-8 text-center text-sm text-surface-400">No attendance records yet</div>
          ) : (
            <div className="divide-y divide-surface-100 dark:divide-surface-800">
              {recentAttendance.map((record) => (
                <div key={record.id} className="px-4 py-3 flex items-center justify-between hover:bg-surface-50 dark:hover:bg-surface-800/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="w-9 h-9 rounded-lg bg-surface-100 dark:bg-surface-800 flex items-center justify-center">
                      <Activity className="w-4 h-4 text-surface-400" />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-surface-900 dark:text-white">
                        {record.check_in_time ? formatTime(record.check_in_time) : 'N/A'}
                      </p>
                      <p className="text-xs text-surface-400">
                        {new Date(record.date).toLocaleDateString('en', { month: 'short', day: 'numeric' })}
                      </p>
                    </div>
                  </div>
                  <StatusBadge status={record.status} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Camera Status (Admin/Teacher) */}
        {hasRole('admin', 'teacher') && (
          <div className="card overflow-hidden">
            <div className="p-4 border-b border-surface-200 dark:border-surface-700 flex items-center justify-between">
              <h3 className="font-semibold text-surface-900 dark:text-white">Camera Status</h3>
              <Link to="/cameras" className="text-xs text-primary-600 dark:text-primary-400 hover:underline font-medium flex items-center gap-1">
                Manage <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
            {cameras.length === 0 ? (
              <div className="p-8 text-center text-sm text-surface-400">No cameras configured</div>
            ) : (
              <div className="divide-y divide-surface-100 dark:divide-surface-800">
                {cameras.slice(0, 5).map((cam) => (
                  <div key={cam.id} className="px-4 py-3 flex items-center justify-between hover:bg-surface-50 dark:hover:bg-surface-800/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className={cn(
                        'w-9 h-9 rounded-lg flex items-center justify-center',
                        cam.status === 'online' ? 'bg-success-500/10' : 'bg-surface-100 dark:bg-surface-800'
                      )}>
                        <Camera className={cn(
                          'w-4 h-4',
                          cam.status === 'online' ? 'text-success-500' : 'text-surface-400'
                        )} />
                      </div>
                      <div>
                        <p className="text-sm font-medium text-surface-900 dark:text-white">{cam.name}</p>
                        <p className="text-xs text-surface-400">{cam.location || 'No location'}</p>
                      </div>
                    </div>
                    <StatusBadge status={cam.status} />
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Quick Actions (Admin/Teacher) */}
        {hasRole('admin', 'teacher') && (
          <div className="card p-6">
            <h3 className="font-semibold text-surface-900 dark:text-white mb-4">Quick Actions</h3>
            <div className="grid grid-cols-2 gap-3">
              {[
                { label: 'Analytics', icon: BarChart3, href: '/analytics', color: 'bg-primary-500/10 text-primary-500' },
                { label: 'Reports', icon: FileText, href: '/reports', color: 'bg-accent-500/10 text-accent-500' },
                { label: 'Monitoring', icon: Activity, href: '/monitoring', color: 'bg-success-500/10 text-success-500' },
                { label: 'Cameras', icon: Camera, href: '/cameras', color: 'bg-warning-500/10 text-warning-500' },
              ].map((action) => (
                <Link
                  key={action.label}
                  to={action.href}
                  className="flex items-center gap-3 p-3 rounded-lg border border-surface-200 dark:border-surface-700 hover:border-primary-300 dark:hover:border-primary-700 hover:shadow-sm transition-all"
                >
                  <div className={cn('w-9 h-9 rounded-lg flex items-center justify-center', action.color)}>
                    <action.icon className="w-4 h-4" />
                  </div>
                  <span className="text-sm font-medium text-surface-700 dark:text-surface-300">{action.label}</span>
                </Link>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
