import { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from '@tanstack/react-table';
import { attendanceAPI } from '@/api/endpoints';
import { useAuthStore } from '@/store/authStore';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { SkeletonTable, EmptyState } from '@/components/ui/PageLoader';
import { formatDate, formatTime, formatConfidence, cn } from '@/utils';
import type { AttendanceRecord } from '@/types';
import {
  ClipboardCheck, Search, ChevronLeft, ChevronRight, ArrowUpDown,
  Download, Filter, Calendar, ChevronsLeft, ChevronsRight,
} from 'lucide-react';

const columnHelper = createColumnHelper<AttendanceRecord>();

export default function AttendancePage() {
  const { hasRole } = useAuthStore();
  const [data, setData] = useState<AttendanceRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [totalPages, setTotalPages] = useState(1);
  const [page, setPage] = useState(1);
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    async function fetch() {
      setLoading(true);
      try {
        const result = hasRole('admin', 'teacher')
          ? await attendanceAPI.listAttendance({ page, size: 20, status: statusFilter || undefined })
          : await attendanceAPI.getMyHistory({ page, size: 20 });
        setData(result.items);
        setTotalPages(result.pages);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetch();
  }, [page, statusFilter, hasRole]);

  const columns = useMemo(
    () => [
      columnHelper.accessor('date', {
        header: 'Date',
        cell: (info) => (
          <div>
            <p className="font-medium text-surface-900 dark:text-white text-sm">{formatDate(info.getValue())}</p>
          </div>
        ),
      }),
      columnHelper.accessor('check_in_time', {
        header: 'Check In',
        cell: (info) => (
          <span className="text-sm text-surface-600 dark:text-surface-400">
            {info.getValue() ? formatTime(info.getValue()!) : '—'}
          </span>
        ),
      }),
      columnHelper.accessor('check_out_time', {
        header: 'Check Out',
        cell: (info) => (
          <span className="text-sm text-surface-600 dark:text-surface-400">
            {info.getValue() ? formatTime(info.getValue()!) : '—'}
          </span>
        ),
      }),
      columnHelper.accessor('status', {
        header: 'Status',
        cell: (info) => <StatusBadge status={info.getValue()} />,
      }),
      columnHelper.accessor('recognition_confidence', {
        header: 'Confidence',
        cell: (info) => {
          const val = info.getValue();
          if (!val) return <span className="text-surface-400">—</span>;
          return (
            <span className={cn(
              'text-sm font-medium',
              val >= 0.9 ? 'text-success-500' : val >= 0.7 ? 'text-warning-500' : 'text-danger-500'
            )}>
              {formatConfidence(val)}
            </span>
          );
        },
      }),
      columnHelper.accessor('duration_minutes', {
        header: 'Duration',
        cell: (info) => {
          const val = info.getValue();
          if (!val) return <span className="text-surface-400">—</span>;
          const hrs = Math.floor(val / 60);
          const mins = val % 60;
          return <span className="text-sm text-surface-600 dark:text-surface-400">{hrs}h {mins}m</span>;
        },
      }),
      columnHelper.display({
        id: 'actions',
        header: '',
        cell: (info) => (
          <Link
            to={`/attendance/${info.row.original.id}`}
            className="text-xs text-primary-600 dark:text-primary-400 hover:underline font-medium"
          >
            Details
          </Link>
        ),
      }),
    ],
    []
  );

  const table = useReactTable({
    data,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  if (loading && data.length === 0) return <SkeletonTable rows={8} />;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
            <ClipboardCheck className="w-7 h-7 text-primary-500" /> Attendance
          </h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">
            {hasRole('admin', 'teacher') ? 'Manage and review all attendance records' : 'View your attendance history'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button className="btn-secondary text-xs">
            <Download className="w-4 h-4" /> Export
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="flex items-center gap-2 bg-surface-100 dark:bg-surface-800 rounded-lg px-3 py-2 flex-1 max-w-md focus-within:ring-2 focus-within:ring-primary-500/30">
            <Search className="w-4 h-4 text-surface-400" />
            <input
              type="text"
              placeholder="Search records..."
              value={globalFilter}
              onChange={(e) => setGlobalFilter(e.target.value)}
              className="bg-transparent border-none outline-none text-sm w-full text-surface-900 dark:text-surface-100 placeholder:text-surface-400"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
            className="input-field w-auto"
          >
            <option value="">All Status</option>
            <option value="present">Present</option>
            <option value="absent">Absent</option>
            <option value="late">Late</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        {data.length === 0 ? (
          <EmptyState
            icon={<ClipboardCheck className="w-8 h-8" />}
            title="No attendance records"
            description="Attendance records will appear here once students start checking in."
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="data-table">
                <thead>
                  {table.getHeaderGroups().map((hg) => (
                    <tr key={hg.id}>
                      {hg.headers.map((header) => (
                        <th
                          key={header.id}
                          onClick={header.column.getToggleSortingHandler()}
                          className={cn(header.column.getCanSort() && 'cursor-pointer select-none')}
                        >
                          <div className="flex items-center gap-1">
                            {flexRender(header.column.columnDef.header, header.getContext())}
                            {header.column.getCanSort() && <ArrowUpDown className="w-3 h-3 text-surface-300" />}
                          </div>
                        </th>
                      ))}
                    </tr>
                  ))}
                </thead>
                <tbody>
                  {table.getRowModel().rows.map((row) => (
                    <tr key={row.id}>
                      {row.getVisibleCells().map((cell) => (
                        <td key={cell.id}>
                          {flexRender(cell.column.columnDef.cell, cell.getContext())}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className="p-4 border-t border-surface-200 dark:border-surface-700 flex items-center justify-between">
              <p className="text-sm text-surface-500">
                Page {page} of {totalPages}
              </p>
              <div className="flex items-center gap-1">
                <button onClick={() => setPage(1)} disabled={page === 1} className="btn-ghost p-2 disabled:opacity-30">
                  <ChevronsLeft className="w-4 h-4" />
                </button>
                <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1} className="btn-ghost p-2 disabled:opacity-30">
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button onClick={() => setPage((p) => Math.min(totalPages, p + 1))} disabled={page >= totalPages} className="btn-ghost p-2 disabled:opacity-30">
                  <ChevronRight className="w-4 h-4" />
                </button>
                <button onClick={() => setPage(totalPages)} disabled={page >= totalPages} className="btn-ghost p-2 disabled:opacity-30">
                  <ChevronsRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
