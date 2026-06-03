import { useState } from 'react';
import { reportsAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { downloadBlob, cn } from '@/utils';
import type { ReportFilter } from '@/types';
import {
  FileText, Download, FileSpreadsheet, File, Calendar,
  Filter, Loader2,
} from 'lucide-react';
import { toast } from 'sonner';

export default function ReportsPage() {
  const [filters, setFilters] = useState<ReportFilter>({});
  const [exporting, setExporting] = useState<string | null>(null);
  const [reportData, setReportData] = useState<unknown[] | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);

  const handlePreview = async () => {
    setLoadingPreview(true);
    try {
      const res = await reportsAPI.getReportData(filters);
      setReportData(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleExport = async (format: 'csv' | 'excel' | 'pdf') => {
    setExporting(format);
    try {
      let blob: Blob;
      let filename: string;
      switch (format) {
        case 'csv':
          blob = await reportsAPI.exportCSV(filters);
          filename = 'attendance_report.csv';
          break;
        case 'excel':
          blob = await reportsAPI.exportExcel(filters);
          filename = 'attendance_report.xlsx';
          break;
        case 'pdf':
          blob = await reportsAPI.exportPDF(filters);
          filename = 'attendance_report.pdf';
          break;
      }
      downloadBlob(blob, filename);
      toast.success(`${format.toUpperCase()} report downloaded successfully`);
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center gap-2">
          <FileText className="w-7 h-7 text-primary-500" /> Reports
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">Generate and export attendance reports</p>
      </div>

      {/* Filters */}
      <div className="card p-6">
        <h3 className="font-semibold text-surface-900 dark:text-white mb-4 flex items-center gap-2">
          <Filter className="w-4 h-4" /> Report Filters
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-medium text-surface-500 mb-1">Start Date</label>
            <input
              type="date"
              className="input-field"
              value={filters.start_date || ''}
              onChange={(e) => setFilters({ ...filters, start_date: e.target.value || undefined })}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-surface-500 mb-1">End Date</label>
            <input
              type="date"
              className="input-field"
              value={filters.end_date || ''}
              onChange={(e) => setFilters({ ...filters, end_date: e.target.value || undefined })}
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-surface-500 mb-1">Department</label>
            <select
              className="input-field"
              value={filters.department_code || ''}
              onChange={(e) => setFilters({ ...filters, department_code: e.target.value || undefined })}
            >
              <option value="">All Departments</option>
              <option value="CS">Computer Science</option>
              <option value="ECE">Electronics</option>
              <option value="ME">Mechanical</option>
              <option value="EE">Electrical</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-surface-500 mb-1">Status</label>
            <select
              className="input-field"
              value={filters.status || ''}
              onChange={(e) => setFilters({ ...filters, status: e.target.value || undefined })}
            >
              <option value="">All Status</option>
              <option value="present">Present</option>
              <option value="absent">Absent</option>
              <option value="late">Late</option>
            </select>
          </div>
        </div>
        <div className="mt-4 flex gap-3">
          <button onClick={handlePreview} disabled={loadingPreview} className="btn-primary">
            {loadingPreview ? <Loader2 className="w-4 h-4 animate-spin" /> : <Calendar className="w-4 h-4" />}
            Preview Report
          </button>
          <button onClick={() => { setFilters({}); setReportData(null); }} className="btn-secondary">
            Clear Filters
          </button>
        </div>
      </div>

      {/* Export Options */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        {[
          { format: 'csv' as const, label: 'CSV Report', desc: 'Comma-separated values', icon: FileText, color: 'text-success-500 bg-success-500/10' },
          { format: 'excel' as const, label: 'Excel Report', desc: 'Spreadsheet format', icon: FileSpreadsheet, color: 'text-primary-500 bg-primary-500/10' },
          { format: 'pdf' as const, label: 'PDF Report', desc: 'Printable document', icon: File, color: 'text-danger-500 bg-danger-500/10' },
        ].map((opt) => (
          <button
            key={opt.format}
            onClick={() => handleExport(opt.format)}
            disabled={exporting !== null}
            className="card-hover p-6 text-left flex items-start gap-4 group"
          >
            <div className={cn('w-12 h-12 rounded-xl flex items-center justify-center', opt.color)}>
              {exporting === opt.format ? (
                <Loader2 className="w-6 h-6 animate-spin" />
              ) : (
                <opt.icon className="w-6 h-6" />
              )}
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-surface-900 dark:text-white group-hover:text-primary-600 transition-colors">
                {opt.label}
              </h3>
              <p className="text-xs text-surface-400 mt-0.5">{opt.desc}</p>
              <div className="mt-3 flex items-center gap-1 text-xs text-primary-600 dark:text-primary-400 font-medium">
                <Download className="w-3.5 h-3.5" /> Download
              </div>
            </div>
          </button>
        ))}
      </div>

      {/* Preview */}
      {reportData && (
        <div className="card overflow-hidden">
          <div className="p-4 border-b border-surface-200 dark:border-surface-700">
            <h3 className="font-semibold text-surface-900 dark:text-white">Report Preview</h3>
            <p className="text-xs text-surface-400">{(reportData as unknown[]).length} records found</p>
          </div>
          <div className="overflow-x-auto max-h-96">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>User</th>
                  <th>Status</th>
                  <th>Check In</th>
                  <th>Check Out</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody>
                {(reportData as Record<string, unknown>[]).slice(0, 20).map((row, i) => (
                  <tr key={i}>
                    <td className="text-sm">{String(row.date || '')}</td>
                    <td className="text-sm font-medium">{String(row.user_name || row.user_id || 'N/A')}</td>
                    <td className="text-sm">{String(row.status || '')}</td>
                    <td className="text-sm">{String(row.check_in_time || '—')}</td>
                    <td className="text-sm">{String(row.check_out_time || '—')}</td>
                    <td className="text-sm">{row.recognition_confidence ? `${(Number(row.recognition_confidence) * 100).toFixed(1)}%` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
