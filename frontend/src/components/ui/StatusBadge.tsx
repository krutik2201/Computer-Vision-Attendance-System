import { cn } from '@/utils';

interface StatusBadgeProps {
  status: string;
  className?: string;
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const s = status.toLowerCase();

  const variants: Record<string, string> = {
    present: 'badge-success',
    online: 'badge-success',
    identified: 'badge-success',
    active: 'badge-success',
    late: 'badge-warning',
    half_day: 'badge-warning',
    maintenance: 'badge-warning',
    low_confidence: 'badge-warning',
    absent: 'badge-danger',
    offline: 'badge-danger',
    unknown: 'badge-danger',
    inactive: 'badge-danger',
  };

  const labels: Record<string, string> = {
    present: 'Present',
    online: 'Online',
    identified: 'Identified',
    active: 'Active',
    late: 'Late',
    half_day: 'Half Day',
    maintenance: 'Maintenance',
    low_confidence: 'Low Conf.',
    absent: 'Absent',
    offline: 'Offline',
    unknown: 'Unknown',
    inactive: 'Inactive',
  };

  return (
    <span className={cn(variants[s] || 'badge-info', className)}>
      <span className={cn(
        'w-1.5 h-1.5 rounded-full mr-1.5',
        s === 'present' || s === 'online' || s === 'identified' || s === 'active' ? 'bg-success-500' :
        s === 'late' || s === 'half_day' || s === 'maintenance' ? 'bg-warning-500' :
        s === 'absent' || s === 'offline' || s === 'unknown' ? 'bg-danger-500' : 'bg-primary-500'
      )} />
      {labels[s] || status}
    </span>
  );
}
