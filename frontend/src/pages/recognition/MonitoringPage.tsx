import { useState, useEffect } from 'react';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { cn, getRelativeTime, formatConfidence } from '@/utils';
import { Activity, Radio, Wifi, WifiOff, AlertTriangle, ScanFace, UserCheck, User } from 'lucide-react';

// Simulated live events for demonstration
const SIMULATED_EVENTS = [
  { id: '1', user: 'Alice Johnson', confidence: 0.96, result: 'identified', camera: 'Main Entrance', time: new Date() },
  { id: '2', user: null, confidence: 0.35, result: 'unknown', camera: 'Lab 101', time: new Date(Date.now() - 30000) },
  { id: '3', user: 'Bob Smith', confidence: 0.88, result: 'identified', camera: 'Main Entrance', time: new Date(Date.now() - 60000) },
  { id: '4', user: 'Charlie Brown', confidence: 0.72, result: 'low_confidence', camera: 'Library', time: new Date(Date.now() - 120000) },
];

export default function MonitoringPage() {
  const [events, setEvents] = useState(SIMULATED_EVENTS);
  const [isConnected, setIsConnected] = useState(true);

  // Simulate real-time events
  useEffect(() => {
    const interval = setInterval(() => {
      const names = ['Alice Johnson', 'Bob Smith', 'Eve Davis', 'Charlie Brown', null];
      const cameras = ['Main Entrance', 'Lab 101', 'Library', 'Cafeteria'];
      const results = ['identified', 'unknown', 'low_confidence'] as const;
      
      const name = names[Math.floor(Math.random() * names.length)];
      const newEvent = {
        id: crypto.randomUUID(),
        user: name,
        confidence: Math.random() * 0.5 + 0.5,
        result: results[Math.floor(Math.random() * results.length)],
        camera: cameras[Math.floor(Math.random() * cameras.length)],
        time: new Date(),
      };
      setEvents((prev) => [newEvent, ...prev].slice(0, 50));
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
            <Activity className="w-7 h-7 text-primary-500" /> Live Monitoring
          </h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">Real-time face recognition feed</p>
        </div>
        <div className={cn(
          'flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium',
          isConnected ? 'bg-success-500/10 text-success-600 dark:text-success-400' : 'bg-danger-500/10 text-danger-600'
        )}>
          {isConnected ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
          {isConnected ? 'Connected' : 'Disconnected'}
          {isConnected && <span className="w-2 h-2 bg-success-500 rounded-full animate-pulse" />}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Events', value: events.length, icon: Activity, color: 'text-primary-500 bg-primary-500/10' },
          { label: 'Identified', value: events.filter((e) => e.result === 'identified').length, icon: UserCheck, color: 'text-success-500 bg-success-500/10' },
          { label: 'Unknown', value: events.filter((e) => e.result === 'unknown').length, icon: AlertTriangle, color: 'text-danger-500 bg-danger-500/10' },
          { label: 'Low Confidence', value: events.filter((e) => e.result === 'low_confidence').length, icon: ScanFace, color: 'text-warning-500 bg-warning-500/10' },
        ].map((stat) => (
          <div key={stat.label} className="card p-4 flex items-center gap-3">
            <div className={cn('w-10 h-10 rounded-lg flex items-center justify-center', stat.color)}>
              <stat.icon className="w-5 h-5" />
            </div>
            <div>
              <p className="text-2xl font-bold text-surface-900 dark:text-white">{stat.value}</p>
              <p className="text-xs text-surface-400">{stat.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Live Feed */}
      <div className="card overflow-hidden">
        <div className="p-4 border-b border-surface-200 dark:border-surface-700 flex items-center gap-2">
          <Radio className="w-4 h-4 text-danger-500 animate-pulse" />
          <h3 className="font-semibold text-surface-900 dark:text-white">Live Feed</h3>
        </div>
        <div className="divide-y divide-surface-100 dark:divide-surface-800 max-h-[600px] overflow-y-auto">
          {events.map((event, i) => (
            <div
              key={event.id}
              className={cn(
                'p-4 flex items-center gap-4 hover:bg-surface-50 dark:hover:bg-surface-800/50 transition-all',
                i === 0 && 'animate-slide-up'
              )}
            >
              <div className={cn(
                'w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold',
                event.result === 'identified' ? 'bg-success-500/10 text-success-500' :
                event.result === 'unknown' ? 'bg-danger-500/10 text-danger-500' :
                'bg-warning-500/10 text-warning-500'
              )}>
                {event.user ? event.user[0] : <User className="w-5 h-5" />}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <p className="text-sm font-medium text-surface-900 dark:text-white truncate">
                    {event.user || 'Unknown Person'}
                  </p>
                  <StatusBadge status={event.result} />
                </div>
                <p className="text-xs text-surface-400 mt-0.5">
                  {event.camera} • {getRelativeTime(event.time)}
                </p>
              </div>
              <div className="text-right">
                <p className={cn(
                  'text-sm font-semibold',
                  event.confidence >= 0.9 ? 'text-success-500' : event.confidence >= 0.7 ? 'text-warning-500' : 'text-danger-500'
                )}>
                  {formatConfidence(event.confidence)}
                </p>
                <p className="text-[10px] text-surface-400">confidence</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
