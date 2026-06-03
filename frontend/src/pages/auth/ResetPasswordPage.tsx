import { useState } from 'react';
import { Link, useSearchParams, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { authAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { ScanLine, Eye, EyeOff, Lock, AlertCircle, CheckCircle2 } from 'lucide-react';

const schema = z.object({
  new_password: z.string().min(8, 'Password must be at least 8 characters'),
  confirm: z.string(),
}).refine((d) => d.new_password === d.confirm, { message: "Passwords don't match", path: ['confirm'] });

type FormData = z.infer<typeof schema>;

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const token = params.get('token') || '';
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  const onSubmit = async (data: FormData) => {
    setError('');
    setIsLoading(true);
    try {
      await authAPI.resetPassword({ token, new_password: data.new_password });
      setSuccess(true);
      setTimeout(() => navigate('/login'), 3000);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-gradient-to-br from-surface-50 via-white to-primary-50 dark:from-surface-950 dark:via-surface-900 dark:to-surface-950">
      <div className="w-full max-w-md animate-fade-in">
        <div className="text-center mb-8">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-primary-500 to-accent-600 flex items-center justify-center mx-auto mb-4 shadow-lg shadow-primary-500/25">
            <ScanLine className="w-7 h-7 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Reset Password</h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">Enter your new password</p>
        </div>

        <div className="card p-8">
          {success ? (
            <div className="text-center py-4 animate-scale-in">
              <CheckCircle2 className="w-16 h-16 text-success-500 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">Password Reset!</h3>
              <p className="text-sm text-surface-500">Redirecting to login...</p>
            </div>
          ) : (
            <>
              {error && (
                <div className="mb-6 p-4 rounded-lg bg-danger-500/10 border border-danger-500/20 flex items-center gap-3">
                  <AlertCircle className="w-5 h-5 text-danger-500" />
                  <p className="text-sm text-danger-600 dark:text-danger-400">{error}</p>
                </div>
              )}
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
                <div>
                  <label htmlFor="new-pw" className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">New Password</label>
                  <div className="relative">
                    <input id="new-pw" type={showPw ? 'text' : 'password'} className="input-field pr-10" placeholder="Min 8 characters" {...register('new_password')} />
                    <button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-3 top-1/2 -translate-y-1/2 text-surface-400" aria-label="Toggle">
                      {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                  {errors.new_password && <p className="mt-1 text-xs text-danger-500">{errors.new_password.message}</p>}
                </div>
                <div>
                  <label htmlFor="confirm-pw" className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">Confirm Password</label>
                  <input id="confirm-pw" type="password" className="input-field" placeholder="Repeat password" {...register('confirm')} />
                  {errors.confirm && <p className="mt-1 text-xs text-danger-500">{errors.confirm.message}</p>}
                </div>
                <button type="submit" disabled={isLoading} className="btn-primary w-full py-3">
                  {isLoading ? <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Lock className="w-4 h-4" />}
                  {isLoading ? 'Resetting...' : 'Reset Password'}
                </button>
              </form>
            </>
          )}
        </div>
        <p className="mt-6 text-center text-sm"><Link to="/login" className="text-primary-600 dark:text-primary-400 hover:underline font-medium">Back to Login</Link></p>
      </div>
    </div>
  );
}
