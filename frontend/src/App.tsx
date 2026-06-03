import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { AppRouter } from '@/routes';
import { useThemeStore } from '@/store/themeStore';
import { useEffect } from 'react';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 2,
      refetchOnWindowFocus: false,
    },
  },
});

function App() {
  const { resolvedTheme } = useThemeStore();

  // Ensure theme class is applied on mount
  useEffect(() => {
    document.documentElement.classList.remove('light', 'dark');
    document.documentElement.classList.add(resolvedTheme);
  }, [resolvedTheme]);

  return (
    <QueryClientProvider client={queryClient}>
      <AppRouter />
      <Toaster
        position="top-right"
        toastOptions={{
          className: 'text-sm',
          style: {
            background: resolvedTheme === 'dark' ? '#1e293b' : '#ffffff',
            color: resolvedTheme === 'dark' ? '#f1f5f9' : '#0f172a',
            border: `1px solid ${resolvedTheme === 'dark' ? '#334155' : '#e2e8f0'}`,
          },
        }}
        richColors
      />
    </QueryClientProvider>
  );
}

export default App;
