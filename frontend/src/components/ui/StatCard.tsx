import { cn } from '@/utils';

interface StatCardProps {
  title: string;
  value: string | number;
  change?: string;
  changeType?: 'positive' | 'negative' | 'neutral';
  icon: React.ReactNode;
  iconBg?: string;
  className?: string;
}

export function StatCard({
  title,
  value,
  change,
  changeType = 'neutral',
  icon,
  iconBg = 'bg-primary-500/10 text-primary-600 dark:text-primary-400',
  className,
}: StatCardProps) {
  return (
    <div className={cn('stat-card animate-slide-up', className)}>
      <div className="relative z-10 flex items-start justify-between">
        <div className="space-y-2">
          <p className="text-sm font-medium text-surface-500 dark:text-surface-400">
            {title}
          </p>
          <p className="text-3xl font-bold tracking-tight text-surface-900 dark:text-white">
            {value}
          </p>
          {change && (
            <p className={cn(
              'text-xs font-medium flex items-center gap-1',
              changeType === 'positive' && 'text-success-600 dark:text-success-400',
              changeType === 'negative' && 'text-danger-600 dark:text-danger-400',
              changeType === 'neutral' && 'text-surface-500',
            )}>
              {changeType === 'positive' && (
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 11l5-5m0 0l5 5m-5-5v12" />
                </svg>
              )}
              {changeType === 'negative' && (
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 13l-5 5m0 0l-5-5m5 5V6" />
                </svg>
              )}
              {change}
            </p>
          )}
        </div>
        <div className={cn('w-12 h-12 rounded-xl flex items-center justify-center', iconBg)}>
          {icon}
        </div>
      </div>
    </div>
  );
}
