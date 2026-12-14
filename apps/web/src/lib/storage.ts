/**
 * Privacy by default (docs/09 §5): answers live in sessionStorage and vanish with the tab. Only when
 * the person ticks "Remember on this device" do they go to localStorage. "Clear my data" removes both.
 */
import { useMemo, useSyncExternalStore } from "react";

const PREFIX = "brace:";
const EVENT = "brace:storage";
const REMEMBER = `${PREFIX}remember`;

export const KEYS = {
  facts: "facts",
  checklist: "checklist",
} as const;
export type StoreKey = (typeof KEYS)[keyof typeof KEYS];

function stores(): { session: Storage | null; local: Storage | null } {
  if (typeof window === "undefined") return { session: null, local: null };
  try {
    return { session: window.sessionStorage, local: window.localStorage };
  } catch {
    return { session: null, local: null }; // storage blocked: keep everything in memory only
  }
}

/** Has the person opted in to keeping data on this device? */
export function isRemembered(): boolean {
  return stores().local?.getItem(REMEMBER) === "1";
}

function active(): Storage | null {
  const { session, local } = stores();
  return isRemembered() ? local : session;
}

/** Read a JSON value, or `fallback` when missing or unreadable. */
export function load<T>(key: StoreKey, fallback: T): T {
  const raw = active()?.getItem(PREFIX + key);
  if (!raw) return fallback;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

/** Write a JSON value to the active store. */
export function save(key: StoreKey, value: unknown): void {
  active()?.setItem(PREFIX + key, JSON.stringify(value));
  notify();
}

/** Tell every subscribed component that stored data changed (this tab). */
function notify(): void {
  if (typeof window !== "undefined") window.dispatchEvent(new Event(EVENT));
}

function subscribe(cb: () => void): () => void {
  window.addEventListener(EVENT, cb);
  window.addEventListener("storage", cb); // other tabs
  return () => {
    window.removeEventListener(EVENT, cb);
    window.removeEventListener("storage", cb);
  };
}

/**
 * A stored JSON value as React state (useSyncExternalStore): the server render and the first client
 * render see `fallback`, then the stored value. Pass a constant `fallback`.
 */
export function useStored<T>(key: StoreKey, fallback: T): T {
  const raw = useSyncExternalStore(
    subscribe,
    () => active()?.getItem(PREFIX + key) ?? null,
    () => null,
  );
  return useMemo(() => {
    if (raw === null) return fallback;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return fallback;
    }
  }, [raw, fallback]);
}

/** "Remember on this device" as React state. */
export function useRemembered(): boolean {
  return useSyncExternalStore(subscribe, isRemembered, () => false);
}

/** Opt in or out. Moving the data keeps what the person entered in this tab. */
export function setRemembered(on: boolean): void {
  const { session, local } = stores();
  if (!session || !local) return;
  const [from, to] = on ? [session, local] : [local, session];
  for (const key of Object.values(KEYS)) {
    const v = from.getItem(PREFIX + key);
    if (v !== null) to.setItem(PREFIX + key, v);
    from.removeItem(PREFIX + key);
  }
  if (on) local.setItem(REMEMBER, "1");
  else local.removeItem(REMEMBER);
  notify();
}

/** "Clear my data": every BRACE key in both stores. */
export function clearAll(): void {
  const { session, local } = stores();
  for (const s of [session, local]) {
    if (!s) continue;
    for (const k of Object.keys(s)) if (k.startsWith(PREFIX)) s.removeItem(k);
  }
  notify();
}
