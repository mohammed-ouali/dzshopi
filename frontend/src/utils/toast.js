const TOAST_EVENT = "dzshopi:toast";

export function showToast(message, type = "success", duration = 2600) {
  if (typeof window === "undefined" || !message) return;

  window.dispatchEvent(
    new CustomEvent(TOAST_EVENT, {
      detail: {
        id: `${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
        message,
        type,
        duration,
      },
    })
  );
}

export { TOAST_EVENT };
