"use client";

import { useSyncExternalStore } from "react";

/**
 * A small JSON value kept in localStorage or sessionStorage, readable from React with
 * `useSyncExternalStore`. The server (and the first client render) sees `initial`, so the
 * markup always hydrates; the stored value takes over straight after.
 */
export interface BrowserStore<T> {
  get(): T;
  set(next: T): void;
  update(patch: (current: T) => Partial<T>): void;
  use(): T;
}

export function createBrowserStore<T extends object>(
  key: string,
  initial: T,
  options: { storage?: "local" | "session"; normalise?: (raw: Partial<T>) => T } = {}
): BrowserStore<T> {
  const storageOf = () =>
    typeof window === "undefined" ? null : options.storage === "session" ? window.sessionStorage : window.localStorage;
  const normalise = options.normalise ?? ((raw: Partial<T>) => ({ ...initial, ...raw }));
  const listeners = new Set<() => void>();
  let cachedRaw: string | null | undefined;
  let cached: T = initial;

  const get = (): T => {
    const raw = storageOf()?.getItem(key) ?? null;
    if (raw === cachedRaw) return cached;
    cachedRaw = raw;
    try {
      cached = normalise(raw ? (JSON.parse(raw) as Partial<T>) : {});
    } catch {
      cached = initial;
    }
    return cached;
  };

  const set = (next: T) => {
    storageOf()?.setItem(key, JSON.stringify(next));
    listeners.forEach((l) => l());
  };

  const subscribe = (listener: () => void) => {
    listeners.add(listener);
    const onStorage = (e: StorageEvent) => {
      if (e.key === key) listener();
    };
    window.addEventListener("storage", onStorage);
    return () => {
      listeners.delete(listener);
      window.removeEventListener("storage", onStorage);
    };
  };

  return {
    get,
    set,
    update: (patch) => {
      const current = get();
      set({ ...current, ...patch(current) });
    },
    use: () => useSyncExternalStore(subscribe, get, () => initial),
  };
}

/** True once the component has hydrated (localStorage values are now real). */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    noopSubscribe,
    () => true,
    () => false
  );
}

const noopSubscribe = () => () => {};
