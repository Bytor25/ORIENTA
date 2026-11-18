"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { publicApi } from "@/api/services/public";

const DEFAULT_SECONDS = 60;

/**
 * Carga datos y los vuelve a pedir cada cierto tiempo (el intervalo lo fija el administrador en
 * V-15). Si una actualización falla, conserva lo último mostrado y marca `stale` para avisar
 * que puede estar desactualizado (HU-3.1.4).
 */
export function useAutoRefresh<T>(load: (signal: AbortSignal) => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const [stale, setStale] = useState(false);
  const [seconds, setSeconds] = useState(DEFAULT_SECONDS);
  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .refreshSeconds(controller.signal)
      .then((r) => setSeconds(Math.max(5, r.update_interval_seconds)))
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  const run = useCallback((signal: AbortSignal) => {
    loadRef.current(signal)
      .then((value) => {
        setData(value);
        setError("");
        setStale(false);
      })
      .catch((e: Error) => {
        if (e.name === "AbortError") return;
        setStale(true);
        setError((previous) => previous || e.message);
      });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setData(undefined);
    setError("");
    setStale(false);
    run(controller.signal);
    const timer = setInterval(() => run(controller.signal), seconds * 1000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run, seconds, ...deps]);

  return { data, error, stale, hasData: data !== undefined };
}
