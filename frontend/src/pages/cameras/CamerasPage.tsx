import { useState, useEffect } from 'react';
import { camerasAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { EmptyState } from '@/components/ui/PageLoader';
import { cn, getRelativeTime } from '@/utils';
import type { Camera, CameraCreate } from '@/types';
import {
  Camera as CameraIcon, Plus, Edit2, Trash2, Power, MapPin,
  Wifi, WifiOff, X, Save, AlertCircle,
} from 'lucide-react';

export default function CamerasPage() {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editId, setEditId] = useState<string | null>(null);
  const [form, setForm] = useState<CameraCreate>({ name: '', location: '', ip_address: '', stream_url: '' });
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const fetchCameras = async () => {
    try {
      const data = await camerasAPI.listCameras();
      setCameras(data);
    } catch { /* ignore */ } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchCameras(); }, []);

  const handleSave = async () => {
    if (!form.name.trim()) { setError('Camera name is required'); return; }
    setSaving(true);
    setError('');
    try {
      if (editId) {
        const updated = await camerasAPI.updateCamera(editId, form);
        setCameras((prev) => prev.map((c) => (c.id === editId ? updated : c)));
      } else {
        const created = await camerasAPI.createCamera(form);
        setCameras((prev) => [...prev, created]);
      }
      closeModal();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this camera?')) return;
    try {
      await camerasAPI.deleteCamera(id);
      setCameras((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      console.error(err);
    }
  };

  const handleToggle = async (camera: Camera) => {
    try {
      const updated = await camerasAPI.updateCamera(camera.id, { is_active: !camera.is_active });
      setCameras((prev) => prev.map((c) => (c.id === camera.id ? updated : c)));
    } catch { /* ignore */ }
  };

  const openEdit = (camera: Camera) => {
    setEditId(camera.id);
    setForm({ name: camera.name, location: camera.location || '', ip_address: camera.ip_address || '', stream_url: camera.stream_url || '' });
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditId(null);
    setForm({ name: '', location: '', ip_address: '', stream_url: '' });
    setError('');
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
            <CameraIcon className="w-7 h-7 text-primary-500" /> Camera Management
          </h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">Manage your recognition cameras</p>
        </div>
        <button onClick={() => setShowModal(true)} className="btn-primary">
          <Plus className="w-4 h-4" /> Add Camera
        </button>
      </div>

      {/* Camera Grid */}
      {cameras.length === 0 && !loading ? (
        <EmptyState
          icon={<CameraIcon className="w-8 h-8" />}
          title="No cameras configured"
          description="Add your first camera to start recognizing faces."
          action={<button onClick={() => setShowModal(true)} className="btn-primary"><Plus className="w-4 h-4" /> Add Camera</button>}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {cameras.map((cam) => (
            <div key={cam.id} className="card-hover p-5 space-y-4">
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className={cn(
                    'w-11 h-11 rounded-xl flex items-center justify-center',
                    cam.status === 'online' ? 'bg-success-500/10' : 'bg-surface-100 dark:bg-surface-800'
                  )}>
                    {cam.status === 'online' ? (
                      <Wifi className="w-5 h-5 text-success-500" />
                    ) : (
                      <WifiOff className="w-5 h-5 text-surface-400" />
                    )}
                  </div>
                  <div>
                    <h3 className="font-semibold text-surface-900 dark:text-white">{cam.name}</h3>
                    {cam.location && (
                      <p className="text-xs text-surface-400 flex items-center gap-1 mt-0.5">
                        <MapPin className="w-3 h-3" /> {cam.location}
                      </p>
                    )}
                  </div>
                </div>
                <StatusBadge status={cam.status} />
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="bg-surface-50 dark:bg-surface-800/50 rounded-lg p-2.5">
                  <p className="text-surface-400">IP Address</p>
                  <p className="font-medium text-surface-700 dark:text-surface-300 mt-0.5">{cam.ip_address || 'N/A'}</p>
                </div>
                <div className="bg-surface-50 dark:bg-surface-800/50 rounded-lg p-2.5">
                  <p className="text-surface-400">Last Heartbeat</p>
                  <p className="font-medium text-surface-700 dark:text-surface-300 mt-0.5">{cam.last_heartbeat ? getRelativeTime(cam.last_heartbeat) : 'Never'}</p>
                </div>
              </div>

              <div className="flex items-center gap-2 pt-2 border-t border-surface-100 dark:border-surface-800">
                <button onClick={() => openEdit(cam)} className="btn-ghost text-xs flex-1 py-1.5">
                  <Edit2 className="w-3.5 h-3.5" /> Edit
                </button>
                <button onClick={() => handleToggle(cam)} className={cn('btn-ghost text-xs flex-1 py-1.5', cam.is_active ? 'text-warning-600' : 'text-success-600')}>
                  <Power className="w-3.5 h-3.5" /> {cam.is_active ? 'Disable' : 'Enable'}
                </button>
                <button onClick={() => handleDelete(cam.id)} className="btn-ghost text-xs text-danger-600 py-1.5 px-3">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm" onClick={closeModal} />
          <div className="relative w-full max-w-md card p-6 shadow-2xl animate-scale-in z-10">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-bold text-surface-900 dark:text-white">
                {editId ? 'Edit Camera' : 'Add Camera'}
              </h2>
              <button onClick={closeModal} className="p-1.5 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800">
                <X className="w-5 h-5 text-surface-400" />
              </button>
            </div>

            {error && (
              <div className="mb-4 p-3 rounded-lg bg-danger-500/10 flex items-center gap-2 text-sm text-danger-600">
                <AlertCircle className="w-4 h-4" /> {error}
              </div>
            )}

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1">Name *</label>
                <input className="input-field" placeholder="Main Entrance Camera" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1">Location</label>
                <input className="input-field" placeholder="Building A, Floor 1" value={form.location || ''} onChange={(e) => setForm({ ...form, location: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1">IP Address</label>
                <input className="input-field" placeholder="192.168.1.100" value={form.ip_address || ''} onChange={(e) => setForm({ ...form, ip_address: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1">Stream URL</label>
                <input className="input-field" placeholder="rtsp://..." value={form.stream_url || ''} onChange={(e) => setForm({ ...form, stream_url: e.target.value })} />
              </div>
            </div>

            <div className="flex gap-3 mt-6">
              <button onClick={closeModal} className="btn-secondary flex-1">Cancel</button>
              <button onClick={handleSave} disabled={saving} className="btn-primary flex-1">
                {saving ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Save className="w-4 h-4" />}
                {saving ? 'Saving...' : 'Save'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
