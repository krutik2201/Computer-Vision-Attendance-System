import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { authAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { ScanLine, Mail, ArrowLeft, AlertCircle, CheckCircle2 } from 'lucide-react';

const schema = z.object({ email: z.string().email('Please enter a valid email') });
type FormData = z.infer<typeof schema>;

export default function ForgotPasswordPage() {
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
      await authAPI.forgotPassword({ email: data.email });
      setSuccess(true);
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
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Forgot Password</h1>
          <p className="text-surface-500 dark:text-surface-400 mt-1">We'll send you a reset link</p>
        </div>

        <div className="card p-8">
          {success ? (
            <div className="text-center py-4 animate-scale-in">
              <CheckCircle2 className="w-16 h-16 text-success-500 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">Check your email</h3>
              <p className="text-sm text-surface-500">If an account exists with this email, you'll receive a password reset link shortly.</p>
              <Link to="/login" className="btn-primary mt-6 inline-flex"><ArrowLeft className="w-4 h-4" /> Back to Login</Link>
            </div>
          ) : (
            <>
              {error && (
                <div className="mb-6 p-4 rounded-lg bg-danger-500/10 border border-danger-500/20 flex items-center gap-3 animate-slide-up">
                  <AlertCircle className="w-5 h-5 text-danger-500 flex-shrink-0" />
                  <p className="text-sm text-danger-600 dark:text-danger-400">{error}</p>
                </div>
              )}
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
                <div>
                  <label htmlFor="forgot-email" className="block text-sm font-medium text-surface-700 dark:text-surface-300 mb-1.5">Email Address</label>
                  <input id="forgot-email" type="email" className="input-field" placeholder="you@example.com" {...register('email')} />
                  {errors.email && <p className="mt-1 text-xs text-danger-500">{errors.email.message}</p>}
                </div>
                <button type="submit" disabled={isLoading} className="btn-primary w-full py-3">
                  {isLoading ? <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Mail className="w-4 h-4" />}
                  {isLoading ? 'Sending...' : 'Send Reset Link'}
                </button>
              </form>
            </>
          )}
        </div>

        <p className="mt-6 text-center text-sm text-surface-500">
          <Link to="/login" className="text-primary-600 dark:text-primary-400 hover:underline font-medium flex items-center justify-center gap-1">
            <ArrowLeft className="w-4 h-4" /> Back to Login
          </Link>
        </p>
      </div>
    </div>
  );
}
