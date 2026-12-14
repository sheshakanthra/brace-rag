import { useSyncExternalStore } from "react";

const never = () => () => {};

/**
 * A browser-only value (feature detection) that is `server` during the static render and hydration,
 * then `get()` on the client. `get` must return a primitive or a stable reference.
 */
export function useClientValue<T>(get: () => T, server: T): T {
  return useSyncExternalStore(never, get, () => server);
}
