import { Link } from 'react-router-dom';
import { ShieldX, ArrowLeft } from 'lucide-react';

export default function UnauthorizedPage() {
  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-surface-50 dark:bg-surface-950">
      <div className="text-center animate-fade-in">
        <div className="w-20 h-20 rounded-2xl bg-danger-500/10 flex items-center justify-center mx-auto mb-6">
          <ShieldX className="w-10 h-10 text-danger-500" />
        </div>
        <h1 className="text-3xl font-bold text-surface-900 dark:text-white mb-3">Access Denied</h1>
        <p className="text-surface-500 dark:text-surface-400 max-w-md mb-8">
          You don't have permission to access this page. Contact your administrator if you believe this is a mistake.
        </p>
        <Link to="/dashboard" className="btn-primary">
          <ArrowLeft className="w-4 h-4" /> Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
