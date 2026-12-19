import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { CheckCircle2, AlertCircle, Info, X } from "lucide-react";
import { TOAST_EVENT } from "../utils/toast";

const TOAST_STYLES = {
  success: {
    container: "border-emerald-200 bg-white text-[#0B2E26]",
    iconWrap: "bg-emerald-50 text-[#00A86B]",
    Icon: CheckCircle2,
  },
  error: {
    container: "border-red-200 bg-white text-[#0B2E26]",
    iconWrap: "bg-red-50 text-red-500",
    Icon: AlertCircle,
  },
  info: {
    container: "border-gray-200 bg-white text-[#0B2E26]",
    iconWrap: "bg-gray-100 text-[#0B2E26]",
    Icon: Info,
  },
};

export default function ToastContainer() {
  const [toasts, setToasts] = useState([]);
  const timersRef = useRef(new Map());

  const dismissToast = (id) => {
    const timer = timersRef.current.get(id);
    if (timer) {
      clearTimeout(timer);
      timersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((item) => item.id !== id));
  };

  useEffect(() => {
    const timers = timersRef.current;

    const handleToast = (event) => {
      const detail = event.detail;
      if (!detail?.message) return;

      setToasts((prev) => [...prev.slice(-2), detail]);

      const timer = setTimeout(() => {
        setToasts((prev) => prev.filter((item) => item.id !== detail.id));
        timers.delete(detail.id);
      }, detail.duration || 2600);

      timers.set(detail.id, timer);
    };

    window.addEventListener(TOAST_EVENT, handleToast);

    return () => {
      window.removeEventListener(TOAST_EVENT, handleToast);
      timers.forEach((timer) => clearTimeout(timer));
      timers.clear();
    };
  }, []);

  return (
    <div
      aria-live="polite"
      aria-atomic="false"
      className="pointer-events-none fixed bottom-5 right-5 z-[100] flex w-[calc(100%-2.5rem)] max-w-sm flex-col gap-2.5"
    >
      <AnimatePresence>
        {toasts.map((toast) => {
          const style = TOAST_STYLES[toast.type] || TOAST_STYLES.success;
          const IconComponent = style.Icon;

          return (
            <motion.div
              key={toast.id}
              initial={{ opacity: 0, y: 16, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 12, scale: 0.96 }}
              transition={{ duration: 0.2, ease: "easeOut" }}
              role="status"
              className={`pointer-events-auto flex items-center gap-3 rounded-xl border px-4 py-3 shadow-lg ${style.container}`}
            >
              <div
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${style.iconWrap}`}
              >
                <IconComponent size={19} />
              </div>

              <p className="min-w-0 flex-1 text-sm font-semibold leading-5">
                {toast.message}
              </p>

              <button
                type="button"
                onClick={() => dismissToast(toast.id)}
                aria-label="Dismiss notification"
                className="cursor-pointer rounded-lg p-1 text-gray-400 transition hover:bg-gray-100 hover:text-gray-600"
              >
                <X size={16} />
              </button>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}
