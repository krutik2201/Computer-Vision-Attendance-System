import { useThemeStore } from '@/store/themeStore';
import { useAuthStore } from '@/store/authStore';
import { cn } from '@/utils';
import {
  Settings as SettingsIcon, Sun, Moon, Monitor, Bell, Shield, Clock,
  ScanFace, Globe, Lock,
} from 'lucide-react';

export default function SettingsPage() {
  const { theme, setTheme } = useThemeStore();
  const { hasRole } = useAuthStore();

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
          <SettingsIcon className="w-7 h-7 text-primary-500" /> Settings
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">Configure your preferences and system settings</p>
      </div>

      {/* Appearance */}
      <div className="card p-6">
        <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
          <Sun className="w-4 h-4 text-warning-500" /> Appearance
        </h3>
        <div className="grid grid-cols-3 gap-3">
          {([
            { key: 'light' as const, label: 'Light', icon: Sun },
            { key: 'dark' as const, label: 'Dark', icon: Moon },
            { key: 'system' as const, label: 'System', icon: Monitor },
          ]).map((opt) => (
            <button
              key={opt.key}
              onClick={() => setTheme(opt.key)}
              className={cn(
                'flex flex-col items-center gap-2 p-4 rounded-xl border-2 transition-all',
                theme === opt.key
                  ? 'border-primary-500 bg-primary-50 dark:bg-primary-500/10'
                  : 'border-surface-200 dark:border-surface-700 hover:border-surface-300'
              )}
            >
              <opt.icon className={cn('w-6 h-6', theme === opt.key ? 'text-primary-500' : 'text-surface-400')} />
              <span className={cn('text-sm font-medium', theme === opt.key ? 'text-primary-600 dark:text-primary-400' : 'text-surface-600 dark:text-surface-400')}>
                {opt.label}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Notifications */}
      <div className="card p-6">
        <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
          <Bell className="w-4 h-4 text-primary-500" /> Notifications
        </h3>
        <div className="space-y-4">
          {[
            { label: 'Attendance Notifications', desc: 'Get notified when attendance is marked', default: true },
            { label: 'Recognition Alerts', desc: 'Alerts for unknown face detections', default: true },
            { label: 'System Updates', desc: 'Maintenance and system notifications', default: false },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between py-2">
              <div>
                <p className="text-sm font-medium text-surface-900 dark:text-white">{item.label}</p>
                <p className="text-xs text-surface-400">{item.desc}</p>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input type="checkbox" defaultChecked={item.default} className="sr-only peer" />
                <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none rounded-full peer dark:bg-surface-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:border-surface-600 peer-checked:bg-primary-500" />
              </label>
            </div>
          ))}
        </div>
      </div>

      {/* Admin Settings */}
      {hasRole('admin') && (
        <>
          <div className="card p-6">
            <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
              <Clock className="w-4 h-4 text-success-500" /> Attendance Rules
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">Start Hour</label>
                <input type="number" className="input-field" defaultValue={8} min={0} max={23} />
              </div>
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">End Hour</label>
                <input type="number" className="input-field" defaultValue={18} min={0} max={23} />
              </div>
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">Late After (minutes)</label>
                <input type="number" className="input-field" defaultValue={15} min={1} max={120} />
              </div>
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">Working Days</label>
                <select className="input-field" defaultValue="mon-fri">
                  <option value="mon-fri">Monday - Friday</option>
                  <option value="mon-sat">Monday - Saturday</option>
                  <option value="all">All Days</option>
                </select>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
              <ScanFace className="w-4 h-4 text-accent-500" /> Recognition Settings
            </h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">Recognition Threshold</label>
                <input type="number" className="input-field" defaultValue={0.6} step={0.05} min={0.3} max={0.95} />
                <p className="text-[10px] text-surface-400 mt-1">Minimum confidence for face matching</p>
              </div>
              <div>
                <label className="block text-xs font-medium text-surface-500 mb-1">Detection Confidence</label>
                <input type="number" className="input-field" defaultValue={0.8} step={0.05} min={0.3} max={0.99} />
                <p className="text-[10px] text-surface-400 mt-1">Minimum confidence for face detection</p>
              </div>
            </div>
          </div>

          <div className="card p-6">
            <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
              <Shield className="w-4 h-4 text-danger-500" /> Security
            </h3>
            <div className="space-y-4">
              {[
                { label: 'Session Timeout', desc: 'Auto-logout after inactivity', default: true },
                { label: 'Two-Factor Auth', desc: 'Require 2FA for admin accounts', default: false },
                { label: 'Login Notifications', desc: 'Email alerts for new login', default: true },
              ].map((item) => (
                <div key={item.label} className="flex items-center justify-between py-2">
                  <div>
                    <p className="text-sm font-medium text-surface-900 dark:text-white">{item.label}</p>
                    <p className="text-xs text-surface-400">{item.desc}</p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input type="checkbox" defaultChecked={item.default} className="sr-only peer" />
                    <div className="w-11 h-6 bg-surface-200 peer-focus:outline-none rounded-full peer dark:bg-surface-700 peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary-500" />
                  </label>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
