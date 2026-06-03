import { Link } from 'react-router-dom';
import { Clock, LogIn } from 'lucide-react';

export default function SessionExpiredPage() {
  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-surface-50 dark:bg-surface-950">
      <div className="text-center animate-fade-in">
        <div className="w-20 h-20 rounded-2xl bg-warning-500/10 flex items-center justify-center mx-auto mb-6">
          <Clock className="w-10 h-10 text-warning-500" />
        </div>
        <h1 className="text-3xl font-bold text-surface-900 dark:text-white mb-3">Session Expired</h1>
        <p className="text-surface-500 dark:text-surface-400 max-w-md mb-8">
          Your session has expired for security reasons. Please sign in again to continue.
        </p>
        <Link to="/login" className="btn-primary">
          <LogIn className="w-4 h-4" /> Sign In Again
        </Link>
      </div>
    </div>
  );
}
