import React, { createContext, useCallback, useContext, useState } from 'react';
import { CheckCircle2, AlertTriangle, XCircle, Info, X } from 'lucide-react';

type ToastKind = 'success' | 'error' | 'warning' | 'info';

interface ToastItem {
  id: string;
  kind: ToastKind;
  message: string;
}

interface ToastContextValue {
  pushToast: (message: string, kind?: ToastKind) => void;
}

const ToastContext = createContext<ToastContextValue>({ pushToast: () => {} });

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const pushToast = useCallback((message: string, kind: ToastKind = 'info') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev, { id, kind, message }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const remove = (id: string) => setToasts((prev) => prev.filter((t) => t.id !== id));

  const styles: Record<ToastKind, string> = {
    success: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-700 dark:text-emerald-200',
    error: 'border-red-500/40 bg-red-500/15 text-red-700 dark:text-red-200',
    warning: 'border-amber-500/40 bg-amber-500/15 text-amber-800 dark:text-amber-200',
    info: 'border-blue-500/40 bg-blue-500/15 text-blue-800 dark:text-blue-200',
  };

  const icons: Record<ToastKind, React.ReactNode> = {
    success: <CheckCircle2 className="w-4 h-4 text-[#22C55E] shrink-0" />,
    error: <XCircle className="w-4 h-4 text-[#EF4444] shrink-0" />,
    warning: <AlertTriangle className="w-4 h-4 text-[#F59E0B] shrink-0" />,
    info: <Info className="w-4 h-4 text-[#06B6D4] shrink-0" />,
  };

  return (
    <ToastContext.Provider value={{ pushToast }}>
      {children}
      <div
        role="region"
        aria-label="Live notifications"
        aria-live="polite"
        className="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0"
      >
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-2.5 p-3.5 rounded-xl border backdrop-blur-xl shadow-lg text-sm font-medium transition-all ${styles[t.kind]}`}
          >
            {icons[t.kind]}
            <span className="flex-1 leading-snug">{t.message}</span>
            <button onClick={() => remove(t.id)} aria-label="Dismiss notification" className="opacity-70 hover:opacity-100">
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => useContext(ToastContext);
