import { useState, useEffect } from 'react';
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts';
import { analyticsAPI } from '@/api/endpoints';
import { StatCard } from '@/components/ui/StatCard';
import { SkeletonCard } from '@/components/ui/PageLoader';
import type { DashboardStats, DailyStats, MonthlyStats } from '@/types';
import { BarChart3, TrendingUp, Users, UserCheck, UserX, Clock, Calendar } from 'lucide-react';
import { cn } from '@/utils';

const COLORS = ['#3b82f6', '#22c55e', '#eab308', '#ef4444', '#8b5cf6'];

export default function AnalyticsPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [dailyData, setDailyData] = useState<DailyStats[]>([]);
  const [monthly, setMonthly] = useState<MonthlyStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [days, setDays] = useState(30);

  useEffect(() => {
    async function fetch() {
      try {
        const now = new Date();
        const [s, d, m] = await Promise.all([
          analyticsAPI.getDashboard(),
          analyticsAPI.getDailyStats(days),
          analyticsAPI.getMonthlyStats(now.getFullYear(), now.getMonth() + 1),
        ]);
        setStats(s);
        setDailyData(d);
        setMonthly(m);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetch();
  }, [days]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div><div className="skeleton h-8 w-48 mb-2" /><div className="skeleton h-4 w-72" /></div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => <SkeletonCard key={i} />)}
        </div>
      </div>
    );
  }

  const pieData = stats ? [
    { name: 'Present', value: stats.present_today },
    { name: 'Absent', value: stats.absent_today },
    { name: 'Late', value: stats.late_today },
  ] : [];

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
          <BarChart3 className="w-7 h-7 text-primary-500" /> Analytics
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">Comprehensive attendance analytics and insights</p>
      </div>

      {/* KPI Cards */}
      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Attendance Rate" value={`${(stats.attendance_rate * 100).toFixed(1)}%`} icon={<TrendingUp className="w-6 h-6" />} iconBg="bg-primary-500/10 text-primary-600 dark:text-primary-400" change="Today's rate" changeType="neutral" />
          <StatCard title="Present Today" value={stats.present_today} icon={<UserCheck className="w-6 h-6" />} iconBg="bg-success-500/10 text-success-600 dark:text-success-400" />
          <StatCard title="Absent Today" value={stats.absent_today} icon={<UserX className="w-6 h-6" />} iconBg="bg-danger-500/10 text-danger-600 dark:text-danger-400" />
          <StatCard title="Late Today" value={stats.late_today} icon={<Clock className="w-6 h-6" />} iconBg="bg-warning-500/10 text-warning-600 dark:text-warning-400" />
        </div>
      )}

      {/* Date Range Toggle */}
      <div className="flex items-center gap-2">
        {[7, 14, 30, 90].map((d) => (
          <button
            key={d}
            onClick={() => setDays(d)}
            className={cn(
              'px-3 py-1.5 rounded-lg text-xs font-medium transition-all',
              days === d ? 'bg-primary-500 text-white' : 'bg-surface-100 dark:bg-surface-800 text-surface-600 dark:text-surface-400 hover:bg-surface-200 dark:hover:bg-surface-700'
            )}
          >
            {d}D
          </button>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Area Chart */}
        <div className="card p-6">
          <h3 className="font-semibold text-surface-900 dark:text-white mb-1">Attendance Trend</h3>
          <p className="text-xs text-surface-400 mb-4">Daily present vs absent count</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dailyData}>
                <defs>
                  <linearGradient id="gPresent" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#22c55e" stopOpacity={0.3} /><stop offset="95%" stopColor="#22c55e" stopOpacity={0} /></linearGradient>
                  <linearGradient id="gAbsent" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} /><stop offset="95%" stopColor="#ef4444" stopOpacity={0} /></linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-200)" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} tickFormatter={(v) => new Date(v).toLocaleDateString('en', { month: 'short', day: 'numeric' })} />
                <YAxis tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface-900)', border: 'none', borderRadius: 8, color: 'white', fontSize: 12 }} />
                <Legend />
                <Area type="monotone" dataKey="present" stroke="#22c55e" fill="url(#gPresent)" strokeWidth={2} />
                <Area type="monotone" dataKey="absent" stroke="#ef4444" fill="url(#gAbsent)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Bar Chart - Rate */}
        <div className="card p-6">
          <h3 className="font-semibold text-surface-900 dark:text-white mb-1">Attendance Rate</h3>
          <p className="text-xs text-surface-400 mb-4">Daily attendance percentage</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dailyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-200)" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} tickFormatter={(v) => new Date(v).toLocaleDateString('en', { day: 'numeric' })} />
                <YAxis tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} domain={[0, 1]} tickFormatter={(v: number) => `${(v * 100).toFixed(0)}%`} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface-900)', border: 'none', borderRadius: 8, color: 'white', fontSize: 12 }} formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} />
                <Bar dataKey="rate" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Late Trend */}
        <div className="card p-6">
          <h3 className="font-semibold text-surface-900 dark:text-white mb-1">Late Arrivals</h3>
          <p className="text-xs text-surface-400 mb-4">Daily late arrival count</p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={dailyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-200)" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} tickFormatter={(v) => new Date(v).toLocaleDateString('en', { day: 'numeric' })} />
                <YAxis tick={{ fontSize: 10, fill: 'var(--color-surface-400)' }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--color-surface-900)', border: 'none', borderRadius: 8, color: 'white', fontSize: 12 }} />
                <Line type="monotone" dataKey="late" stroke="#eab308" strokeWidth={2} dot={{ fill: '#eab308', r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Pie Chart */}
        <div className="card p-6">
          <h3 className="font-semibold text-surface-900 dark:text-white mb-1">Today's Distribution</h3>
          <p className="text-xs text-surface-400 mb-4">Present / Absent / Late breakdown</p>
          <div className="h-72 flex items-center justify-center">
            {pieData.some((d) => d.value > 0) ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={4} dataKey="value" label={({ name, percent }) => `${name} ${((percent ?? 0) * 100).toFixed(0)}%`}>
                    {pieData.map((_, i) => <Cell key={i} fill={['#22c55e', '#ef4444', '#eab308'][i]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-surface-400">No data available</p>
            )}
          </div>
        </div>
      </div>

      {/* Monthly Summary */}
      {monthly && (
        <div className="card p-6">
          <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
            <Calendar className="w-5 h-5 text-primary-500" /> Monthly Summary — {monthly.month}
          </h3>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-surface-50 dark:bg-surface-800/50 rounded-xl p-4">
              <p className="text-xs text-surface-400">Working Days</p>
              <p className="text-2xl font-bold text-surface-900 dark:text-white mt-1">{monthly.total_days}</p>
            </div>
            <div className="bg-surface-50 dark:bg-surface-800/50 rounded-xl p-4">
              <p className="text-xs text-surface-400">Avg. Present</p>
              <p className="text-2xl font-bold text-success-500 mt-1">{monthly.avg_present.toFixed(1)}</p>
            </div>
            <div className="bg-surface-50 dark:bg-surface-800/50 rounded-xl p-4">
              <p className="text-xs text-surface-400">Avg. Absent</p>
              <p className="text-2xl font-bold text-danger-500 mt-1">{monthly.avg_absent.toFixed(1)}</p>
            </div>
            <div className="bg-surface-50 dark:bg-surface-800/50 rounded-xl p-4">
              <p className="text-xs text-surface-400">Avg. Rate</p>
              <p className="text-2xl font-bold text-primary-500 mt-1">{(monthly.avg_rate * 100).toFixed(1)}%</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
