import { useState } from 'react';
import { useAuthStore } from '@/store/authStore';
import { usersAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { getInitials, cn } from '@/utils';
import {
  User, Mail, Phone, Building2, Hash, Camera, Shield,
  Edit2, Save, X, Lock, Check,
} from 'lucide-react';
import { toast } from 'sonner';

export default function ProfilePage() {
  const { user, setUser } = useAuthStore();
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
  });
  const [saving, setSaving] = useState(false);

  if (!user) return null;

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await usersAPI.updateUser(user.id, {
        full_name: form.full_name,
        phone: form.phone || undefined,
      });
      setUser(updated);
      setEditing(false);
      toast.success('Profile updated successfully');
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      <h1 className="text-2xl font-bold text-surface-900 dark:text-white">My Profile</h1>

      {/* Profile Card */}
      <div className="card overflow-hidden">
        {/* Banner */}
        <div className="h-32 bg-gradient-to-br from-primary-500 via-primary-600 to-accent-600 relative">
          <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxnIGZpbGw9IiNmZmYiIGZpbGwtb3BhY2l0eT0iMC4wNSI+PHBhdGggZD0iTTM2IDM0djItSDI0di0yaDEyek0zNiAyNHYySDI0di0yaDEyeiIvPjwvZz48L2c+PC9zdmc+')] opacity-30" />
        </div>

        <div className="px-6 pb-6">
          {/* Avatar */}
          <div className="flex items-end gap-4 -mt-12">
            <div className="w-24 h-24 rounded-2xl bg-gradient-to-br from-primary-500 to-accent-600 flex items-center justify-center text-3xl font-bold text-white border-4 border-white dark:border-surface-900 shadow-xl">
              {getInitials(user.full_name)}
            </div>
            <div className="pb-2">
              <h2 className="text-xl font-bold text-surface-900 dark:text-white">{user.full_name}</h2>
              <p className="text-sm text-surface-500 flex items-center gap-1">
                <Shield className="w-3.5 h-3.5" />
                <span className="capitalize">{user.role.display_name}</span>
              </p>
            </div>
            <div className="ml-auto pb-2">
              {!editing ? (
                <button onClick={() => setEditing(true)} className="btn-secondary text-xs">
                  <Edit2 className="w-3.5 h-3.5" /> Edit
                </button>
              ) : (
                <div className="flex gap-2">
                  <button onClick={() => setEditing(false)} className="btn-ghost text-xs"><X className="w-3.5 h-3.5" /> Cancel</button>
                  <button onClick={handleSave} disabled={saving} className="btn-primary text-xs">
                    {saving ? <div className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Save className="w-3.5 h-3.5" />}
                    Save
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Info Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="card p-5 space-y-4">
          <h3 className="font-semibold text-surface-900 dark:text-white text-sm">Personal Information</h3>
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <User className="w-4 h-4 text-surface-400" />
              <div className="flex-1">
                <p className="text-xs text-surface-400">Full Name</p>
                {editing ? (
                  <input className="input-field mt-1" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
                ) : (
                  <p className="text-sm font-medium text-surface-900 dark:text-white">{user.full_name}</p>
                )}
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Mail className="w-4 h-4 text-surface-400" />
              <div>
                <p className="text-xs text-surface-400">Email</p>
                <p className="text-sm font-medium text-surface-900 dark:text-white">{user.email}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Phone className="w-4 h-4 text-surface-400" />
              <div className="flex-1">
                <p className="text-xs text-surface-400">Phone</p>
                {editing ? (
                  <input className="input-field mt-1" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="+91 9876543210" />
                ) : (
                  <p className="text-sm font-medium text-surface-900 dark:text-white">{user.phone || 'Not set'}</p>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="card p-5 space-y-4">
          <h3 className="font-semibold text-surface-900 dark:text-white text-sm">Academic Information</h3>
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <Hash className="w-4 h-4 text-surface-400" />
              <div>
                <p className="text-xs text-surface-400">Roll Number</p>
                <p className="text-sm font-medium text-surface-900 dark:text-white">{user.roll_number || 'N/A'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Building2 className="w-4 h-4 text-surface-400" />
              <div>
                <p className="text-xs text-surface-400">Department</p>
                <p className="text-sm font-medium text-surface-900 dark:text-white">{user.department?.name || 'Not assigned'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Camera className="w-4 h-4 text-surface-400" />
              <div>
                <p className="text-xs text-surface-400">Face Registered</p>
                <p className={cn('text-sm font-medium', user.is_face_registered ? 'text-success-500' : 'text-warning-500')}>
                  {user.is_face_registered ? 'Yes' : 'Not yet'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Account Status */}
      <div className="card p-5">
        <h3 className="font-semibold text-surface-900 dark:text-white text-sm mb-4">Account Status</h3>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Account', value: user.is_active ? 'Active' : 'Inactive', active: user.is_active },
            { label: 'Email Verified', value: user.is_verified ? 'Verified' : 'Pending', active: user.is_verified },
            { label: 'Face Registered', value: user.is_face_registered ? 'Registered' : 'Pending', active: user.is_face_registered },
            { label: 'Last Login', value: user.last_login_at ? new Date(user.last_login_at).toLocaleDateString() : 'Never', active: !!user.last_login_at },
          ].map((item) => (
            <div key={item.label} className="bg-surface-50 dark:bg-surface-800/50 rounded-lg p-3">
              <p className="text-xs text-surface-400 mb-1">{item.label}</p>
              <div className="flex items-center gap-1.5">
                {typeof item.active === 'boolean' && (
                  <div className={cn('w-2 h-2 rounded-full', item.active ? 'bg-success-500' : 'bg-warning-500')} />
                )}
                <p className="text-sm font-medium text-surface-900 dark:text-white">{item.value}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
