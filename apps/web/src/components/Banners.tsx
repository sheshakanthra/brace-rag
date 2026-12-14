"use client";

import { useSyncExternalStore } from "react";
import { Icon } from "./Icon";

function subscribe(cb: () => void): () => void {
  window.addEventListener("online", cb);
  window.addEventListener("offline", cb);
  return () => {
    window.removeEventListener("online", cb);
    window.removeEventListener("offline", cb);
  };
}

/** True while the browser reports no network. Server render: online. */
export function useOnline(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => navigator.onLine,
    () => true,
  );
}

/** Shown on every page while offline. `text` comes from the server (no client i18n on static pages). */
export function OfflineBanner({ text }: { text: string }) {
  const online = useOnline();
  if (online) return null;
  return (
    <div role="status" className="no-print flex items-start gap-2 bg-not-bg px-4 py-3 text-not">
      <Icon name="wifiOff" className="mt-0.5" />
      <p>{text}</p>
    </div>
  );
}
