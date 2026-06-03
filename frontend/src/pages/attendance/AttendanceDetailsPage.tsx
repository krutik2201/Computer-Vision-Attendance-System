import { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { attendanceAPI } from '@/api/endpoints';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { PageLoader } from '@/components/ui/PageLoader';
import { formatDate, formatTime, formatConfidence } from '@/utils';
import type { AttendanceRecord } from '@/types';
import { ArrowLeft, Clock, Calendar, Camera, ScanFace } from 'lucide-react';

export default function AttendanceDetailsPage() {
  const { id } = useParams<{ id: string }>();
  const [record, setRecord] = useState<AttendanceRecord | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    attendanceAPI.getAttendance(id)
      .then(setRecord)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <PageLoader />;
  if (!record) return <div className="text-center py-16 text-surface-500">Record not found</div>;

  const duration = record.duration_minutes
    ? `${Math.floor(record.duration_minutes / 60)}h ${record.duration_minutes % 60}m`
    : 'N/A';

  return (
    <div className="space-y-6 animate-fade-in max-w-3xl">
      <div className="flex items-center gap-3">
        <Link to="/attendance" className="p-2 rounded-lg hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors">
          <ArrowLeft className="w-5 h-5 text-surface-400" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Attendance Detail</h1>
          <p className="text-surface-500 text-sm">{formatDate(record.date)}</p>
        </div>
      </div>

      <div className="card p-6 space-y-6">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-surface-900 dark:text-white">Overview</h3>
          <StatusBadge status={record.status} />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary-500/10 flex items-center justify-center">
              <Calendar className="w-5 h-5 text-primary-500" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Date</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{formatDate(record.date)}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-success-500/10 flex items-center justify-center">
              <Clock className="w-5 h-5 text-success-500" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Check-in Time</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{record.check_in_time ? formatTime(record.check_in_time) : 'N/A'}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-warning-500/10 flex items-center justify-center">
              <Clock className="w-5 h-5 text-warning-500" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Check-out Time</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{record.check_out_time ? formatTime(record.check_out_time) : 'N/A'}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-accent-500/10 flex items-center justify-center">
              <Clock className="w-5 h-5 text-accent-500" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Duration</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{duration}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary-500/10 flex items-center justify-center">
              <ScanFace className="w-5 h-5 text-primary-500" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Recognition Confidence</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{record.recognition_confidence ? formatConfidence(record.recognition_confidence) : 'N/A'}</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-surface-100 dark:bg-surface-800 flex items-center justify-center">
              <Camera className="w-5 h-5 text-surface-400" />
            </div>
            <div>
              <p className="text-xs text-surface-400">Camera</p>
              <p className="text-sm font-medium text-surface-900 dark:text-white">{record.camera_id || 'N/A'}</p>
            </div>
          </div>
        </div>

        {record.remarks && (
          <div className="pt-4 border-t border-surface-200 dark:border-surface-700">
            <p className="text-xs text-surface-400 mb-1">Remarks</p>
            <p className="text-sm text-surface-600 dark:text-surface-400">{record.remarks}</p>
          </div>
        )}
      </div>
    </div>
  );
}
