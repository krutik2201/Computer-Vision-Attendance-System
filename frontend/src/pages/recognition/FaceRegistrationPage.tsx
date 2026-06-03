import { useState, useRef, useCallback } from 'react';
import { useAuthStore } from '@/store/authStore';
import { recognitionAPI } from '@/api/endpoints';
import { getErrorMessage } from '@/api/client';
import { cn, formatConfidence } from '@/utils';
import {
  ScanFace, Upload, Camera, CheckCircle2, AlertCircle, Loader2,
  ImagePlus, X, RefreshCw,
} from 'lucide-react';

type Step = 'upload' | 'preview' | 'processing' | 'success' | 'error';

export default function FaceRegistrationPage() {
  const { user } = useAuthStore();
  const [step, setStep] = useState<Step>('upload');
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [result, setResult] = useState<{ confidence: number; message: string } | null>(null);
  const [error, setError] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);

  const handleFile = useCallback((f: File) => {
    if (!f.type.startsWith('image/')) {
      setError('Please upload an image file (JPEG, PNG)');
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setError('File size must be under 10MB');
      return;
    }
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setStep('preview');
    setError('');
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragActive(false);
      const f = e.dataTransfer.files[0];
      if (f) handleFile(f);
    },
    [handleFile]
  );

  const handleRegister = async () => {
    if (!file || !user) return;
    setStep('processing');
    try {
      const res = await recognitionAPI.registerFace(file, user.id);
      setResult({ confidence: res.confidence, message: res.message });
      setStep('success');
    } catch (err) {
      setError(getErrorMessage(err));
      setStep('error');
    }
  };

  const reset = () => {
    setStep('upload');
    setFile(null);
    setPreview(null);
    setResult(null);
    setError('');
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-2xl mx-auto">
      <div className="text-center">
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white flex items-center justify-center gap-2">
          <ScanFace className="w-7 h-7 text-primary-500" /> Face Registration
        </h1>
        <p className="text-surface-500 dark:text-surface-400 mt-1">
          Upload a clear photo of your face for attendance recognition
        </p>
      </div>

      {/* Progress Steps */}
      <div className="flex items-center justify-center gap-2">
        {[
          { label: 'Upload', active: ['upload', 'preview', 'processing', 'success', 'error'].includes(step) },
          { label: 'Preview', active: ['preview', 'processing', 'success'].includes(step) },
          { label: 'Register', active: ['processing', 'success'].includes(step) },
          { label: 'Done', active: step === 'success' },
        ].map((s, i) => (
          <div key={s.label} className="flex items-center gap-2">
            <div className={cn(
              'w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all',
              s.active ? 'bg-primary-500 text-white' : 'bg-surface-200 dark:bg-surface-700 text-surface-400'
            )}>
              {i + 1}
            </div>
            <span className={cn('text-xs font-medium hidden sm:inline', s.active ? 'text-primary-600 dark:text-primary-400' : 'text-surface-400')}>
              {s.label}
            </span>
            {i < 3 && <div className={cn('w-8 h-0.5', s.active ? 'bg-primary-500' : 'bg-surface-200 dark:bg-surface-700')} />}
          </div>
        ))}
      </div>

      <div className="card p-8">
        {/* Upload Step */}
        {step === 'upload' && (
          <div
            className={cn(
              'border-2 border-dashed rounded-2xl p-12 text-center cursor-pointer transition-all',
              dragActive
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-500/10'
                : 'border-surface-300 dark:border-surface-600 hover:border-primary-400 hover:bg-surface-50 dark:hover:bg-surface-800'
            )}
            onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current?.click()}
          >
            <input
              ref={fileRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              className="hidden"
              onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFile(f); }}
            />
            <div className="w-16 h-16 rounded-2xl bg-primary-500/10 flex items-center justify-center mx-auto mb-4">
              <ImagePlus className="w-8 h-8 text-primary-500" />
            </div>
            <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">
              Upload Face Image
            </h3>
            <p className="text-sm text-surface-500 mb-4">
              Drag and drop or click to browse
            </p>
            <div className="flex items-center justify-center gap-4 text-xs text-surface-400">
              <span>JPEG, PNG, WebP</span>
              <span>•</span>
              <span>Max 10MB</span>
              <span>•</span>
              <span>Clear frontal face</span>
            </div>
          </div>
        )}

        {/* Preview Step */}
        {step === 'preview' && preview && (
          <div className="space-y-6 animate-scale-in">
            <div className="relative w-64 h-64 mx-auto rounded-2xl overflow-hidden border-4 border-primary-500/20">
              <img src={preview} alt="Face preview" className="w-full h-full object-cover" />
              <button
                onClick={reset}
                className="absolute top-2 right-2 p-1.5 rounded-full bg-surface-900/70 text-white hover:bg-surface-900 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="text-center">
              <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-1">Preview</h3>
              <p className="text-sm text-surface-500 mb-1">{file?.name}</p>
              <p className="text-xs text-surface-400">{file && (file.size / 1024 / 1024).toFixed(2)} MB</p>
            </div>
            <div className="bg-primary-50 dark:bg-primary-500/10 rounded-lg p-4">
              <h4 className="text-sm font-medium text-primary-700 dark:text-primary-400 mb-2">Tips for best results:</h4>
              <ul className="text-xs text-primary-600 dark:text-primary-300 space-y-1">
                <li>• Ensure your face is well-lit and clearly visible</li>
                <li>• Look directly at the camera</li>
                <li>• Remove sunglasses or hats</li>
                <li>• Neutral expression works best</li>
              </ul>
            </div>
            <div className="flex gap-3">
              <button onClick={reset} className="btn-secondary flex-1">
                <RefreshCw className="w-4 h-4" /> Choose Different
              </button>
              <button onClick={handleRegister} className="btn-primary flex-1">
                <ScanFace className="w-4 h-4" /> Register Face
              </button>
            </div>
          </div>
        )}

        {/* Processing Step */}
        {step === 'processing' && (
          <div className="text-center py-12 animate-fade-in">
            <div className="w-20 h-20 rounded-2xl bg-primary-500/10 flex items-center justify-center mx-auto mb-6">
              <Loader2 className="w-10 h-10 text-primary-500 animate-spin" />
            </div>
            <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">Processing...</h3>
            <p className="text-sm text-surface-500">Detecting face and generating embedding</p>
            <div className="mt-6 max-w-xs mx-auto">
              <div className="h-2 bg-surface-200 dark:bg-surface-700 rounded-full overflow-hidden">
                <div className="h-full bg-primary-500 rounded-full animate-pulse" style={{ width: '70%' }} />
              </div>
            </div>
          </div>
        )}

        {/* Success Step */}
        {step === 'success' && result && (
          <div className="text-center py-12 animate-scale-in">
            <div className="w-20 h-20 rounded-2xl bg-success-500/10 flex items-center justify-center mx-auto mb-6">
              <CheckCircle2 className="w-10 h-10 text-success-500" />
            </div>
            <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">Face Registered!</h3>
            <p className="text-sm text-surface-500 mb-4">{result.message}</p>
            <div className="inline-flex items-center gap-2 bg-success-50 dark:bg-success-500/10 px-4 py-2 rounded-lg">
              <span className="text-sm font-medium text-success-600 dark:text-success-400">
                Confidence: {formatConfidence(result.confidence)}
              </span>
            </div>
            <div className="mt-8">
              <button onClick={reset} className="btn-primary">
                <RefreshCw className="w-4 h-4" /> Register Another
              </button>
            </div>
          </div>
        )}

        {/* Error Step */}
        {step === 'error' && (
          <div className="text-center py-12 animate-scale-in">
            <div className="w-20 h-20 rounded-2xl bg-danger-500/10 flex items-center justify-center mx-auto mb-6">
              <AlertCircle className="w-10 h-10 text-danger-500" />
            </div>
            <h3 className="text-lg font-semibold text-surface-900 dark:text-white mb-2">Registration Failed</h3>
            <p className="text-sm text-danger-500 mb-6">{error}</p>
            <button onClick={reset} className="btn-primary">
              <RefreshCw className="w-4 h-4" /> Try Again
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
