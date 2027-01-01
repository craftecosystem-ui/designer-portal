"use client";

import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef } from "react";

export type PendingLeave = () => void;

export type LeaveInterceptor = (pending: PendingLeave) => boolean;

type GuardApi = {
  register: (interceptor: LeaveInterceptor, links: boolean) => () => void;
  intercept: (pending: PendingLeave) => boolean;
  complete: (answeredBy: LeaveInterceptor) => void;
  abandon: (answeredBy: LeaveInterceptor) => void;
};

const GuardContext = createContext<GuardApi | null>(null);

export function UnsavedChangesProvider({ children }: { children: React.ReactNode }) {
  const interceptors = useRef<LeaveInterceptor[]>([]);
  const askOnLinks = useRef(new Set<LeaveInterceptor>());
  const held = useRef<{ act: PendingLeave; blockedBy: LeaveInterceptor } | null>(null);

  const register = useCallback((next: LeaveInterceptor, links: boolean) => {
    interceptors.current = [...interceptors.current, next];
    if (links) askOnLinks.current.add(next);
    return () => {
      askOnLinks.current.delete(next);
      interceptors.current = interceptors.current.filter((entry) => entry !== next);
      if (held.current?.blockedBy === next) held.current = null;
    };
  }, []);
  const ask = useCallback((pending: PendingLeave, skip: LeaveInterceptor | null) => {
    const stack = [...interceptors.current];
    for (let index = stack.length - 1; index >= 0; index -= 1) {
      const entry = stack[index];
      if (entry === skip) continue;
      if (entry(pending)) {
        held.current = { act: pending, blockedBy: entry };
        return true;
      }
    }
    held.current = null;
    return false;
  }, []);
  const intercept = useCallback((pending: PendingLeave) => ask(pending, null), [ask]);
  const complete = useCallback(
    (answeredBy: LeaveInterceptor) => {
      const pending = held.current;
      if (!pending || pending.blockedBy !== answeredBy) return;
      held.current = null;
      if (!ask(pending.act, answeredBy)) pending.act();
    },
    [ask]
  );
  const abandon = useCallback((answeredBy: LeaveInterceptor) => {
    if (held.current?.blockedBy === answeredBy) held.current = null;
  }, []);
  const router = useRouter();
  useEffect(() => {
    const onLink = (event: MouseEvent) => {
      if (!askOnLinks.current.size || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>("a[href]") : null;
      if (!link || (link.target && link.target !== "_self") || link.hasAttribute("download")) return;
      const to = new URL(link.href, window.location.href);
      if (to.origin !== window.location.origin || to.pathname === window.location.pathname || to.pathname.startsWith("/api/")) return;
      if (!intercept(() => router.push(to.pathname + to.search + to.hash))) return;
      event.preventDefault();
      event.stopPropagation();
    };
    document.addEventListener("click", onLink, true);
    return () => document.removeEventListener("click", onLink, true);
  }, [intercept, router]);

  const value = useMemo(
    () => ({ register, intercept, complete, abandon }),
    [register, intercept, complete, abandon]
  );

  return <GuardContext.Provider value={value}>{children}</GuardContext.Provider>;
}

export function useLeaveInterceptor(): (pending: PendingLeave) => boolean {
  const ctx = useContext(GuardContext);
  return useCallback((pending: PendingLeave) => ctx?.intercept(pending) ?? false, [ctx]);
}

export function useLeaveGuard(dirty: boolean, onBlocked: (pending: PendingLeave) => void, links = false) {
  const ctx = useContext(GuardContext);
  const latest = useRef({ dirty, onBlocked });
  const entry = useRef<LeaveInterceptor | null>(null);

  useEffect(() => {
    latest.current = { dirty, onBlocked };
  });

  useEffect(() => {
    if (!ctx) return;
    const interceptor: LeaveInterceptor = (pending) => {
      if (!latest.current.dirty) return false;
      latest.current.onBlocked(pending);
      return true;
    };
    entry.current = interceptor;
    const unregister = ctx.register(interceptor, links);
    return () => {
      entry.current = null;
      unregister();
    };
  }, [ctx, links]);

  const completeLeave = useCallback(() => {
    if (entry.current) ctx?.complete(entry.current);
  }, [ctx]);
  const abandonLeave = useCallback(() => {
    if (entry.current) ctx?.abandon(entry.current);
  }, [ctx]);

  return { completeLeave, abandonLeave };
}
