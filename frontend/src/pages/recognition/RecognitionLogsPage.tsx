import { useState, useEffect } from 'react';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { EmptyState } from '@/components/ui/PageLoader';
import { formatDateTime, formatConfidence, cn } from '@/utils';
import { ScrollText, Search, ScanFace, ChevronLeft, ChevronRight } from 'lucide-react';

// Mock data for demonstration (replace with API call once backend endpoint exists)
const MOCK_LOGS = Array.from({ length: 30 }, (_, i) => ({
  id: `rec-${i}`,
  timestamp: new Date(Date.now() - i * 3600000).toISOString(),
  user_name: ['Alice Johnson', 'Bob Smith', 'Charlie Brown', null][Math.floor(Math.random() * 4)],
  confidence: Math.random() * 0.4 + 0.6,
  result: (['identified', 'unknown', 'low_confidence'] as const)[Math.floor(Math.random() * 3)],
  camera: `Camera ${Math.floor(Math.random() * 4) + 1}`,
}));

export default function RecognitionLogsPage() {
  const [logs, setLogs] = useState(MOCK_LOGS);
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const filtered = logs.filter(
    (l) =>
      !search ||
      l.user_name?.toLowerCase().includes(search.toLowerCase()) ||
      l.result.includes(search.toLowerCase()) ||
      l.camera.toLowerCase().includes(search.toLowerCase())
  );
  const totalPages = Math.ceil(filtered.length / pageSize);
  const paginated = filtered.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
          <ScrollText className="w-7 h-7 text-primary-500" /> Recognition Logs
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">
          View all face recognition events and results
        </p>
      </div>

      {/* Search */}
      <div className="card p-4">
        <div className="flex items-center gap-2 bg-surface-100 dark:bg-surface-800 rounded-lg px-3 py-2 max-w-md focus-within:ring-2 focus-within:ring-primary-500/30">
          <Search className="w-4 h-4 text-surface-400" />
          <input
            type="text"
            placeholder="Search by name, result, camera..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="bg-transparent border-none outline-none text-sm w-full text-surface-900 dark:text-surface-100 placeholder:text-surface-400"
          />
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        {paginated.length === 0 ? (
          <EmptyState
            icon={<ScanFace className="w-8 h-8" />}
            title="No recognition logs"
            description="Recognition events will appear here as faces are detected."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Timestamp</th>
                    <th>User</th>
                    <th>Confidence</th>
                    <th>Result</th>
                    <th>Camera</th>
                  </tr>
                </thead>
                <tbody>
                  {paginated.map((log) => (
                    <tr key={log.id}>
                      <td>
                        <span className="text-sm text-surface-900 dark:text-white">{formatDateTime(log.timestamp)}</span>
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <div className={cn(
                            'w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold',
                            log.user_name ? 'bg-primary-500/10 text-primary-600 dark:text-primary-400' : 'bg-danger-500/10 text-danger-500'
                          )}>
                            {log.user_name ? log.user_name[0] : '?'}
                          </div>
                          <span className="text-sm font-medium text-surface-900 dark:text-white">
                            {log.user_name || 'Unknown'}
                          </span>
                        </div>
                      </td>
                      <td>
                        <span className={cn(
                          'text-sm font-medium',
                          log.confidence >= 0.9 ? 'text-success-500' : log.confidence >= 0.7 ? 'text-warning-500' : 'text-danger-500'
                        )}>
                          {formatConfidence(log.confidence)}
                        </span>
                      </td>
                      <td><StatusBadge status={log.result} /></td>
                      <td><span className="text-sm text-surface-600 dark:text-surface-400">{log.camera}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="p-4 border-t border-surface-200 dark:border-surface-700 flex items-center justify-between">
              <p className="text-sm text-surface-500">Page {page} of {totalPages}</p>
              <div className="flex items-center gap-1">
                <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1} className="btn-ghost p-2 disabled:opacity-30"><ChevronLeft className="w-4 h-4" /></button>
                <button onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page >= totalPages} className="btn-ghost p-2 disabled:opacity-30"><ChevronRight className="w-4 h-4" /></button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
