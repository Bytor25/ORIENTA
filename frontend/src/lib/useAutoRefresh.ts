"use client";

import { useEffect, useRef, useState } from "react";
import { publicApi } from "@/api/services/public";

const DEFAULT_SECONDS = 60;

interface State<T> {
  key: string;
  data?: T;
  error: string;
  stale: boolean;
}

/**
 * Carga datos y los vuelve a pedir cada cierto tiempo (el intervalo lo fija el administrador en
 * V-15). Si una actualización falla, conserva lo último mostrado y marca `stale` para avisar
 * que puede estar desactualizado (HU-3.1.4).
 *
 * El resultado se guarda junto con la clave de `deps`: si `deps` cambia, lo anterior deja de
 * mostrarse sin reiniciar el estado a mano dentro del efecto.
 */
export function useAutoRefresh<T>(load: (signal: AbortSignal) => Promise<T>, deps: unknown[] = []) {
  const key = JSON.stringify(deps);
  const [state, setState] = useState<State<T>>({ key, error: "", stale: false });
  const [seconds, setSeconds] = useState(DEFAULT_SECONDS);
  const loadRef = useRef(load);

  useEffect(() => {
    loadRef.current = load;
  });

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .refreshSeconds(controller.signal)
      .then((r) => setSeconds(Math.max(5, r.update_interval_seconds)))
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const run = () => {
      loadRef
        .current(controller.signal)
        .then((data) => setState({ key, data, error: "", stale: false }))
        .catch((e: Error) => {
          if (e.name === "AbortError") return;
          setState((previous) =>
            previous.key === key
              ? { ...previous, stale: true, error: previous.error || e.message }
              : { key, error: e.message, stale: true },
          );
        });
    };
    run();
    const timer = setInterval(run, seconds * 1000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [key, seconds]);

  const current = state.key === key ? state : { key, error: "", stale: false };
  return {
    data: current.data,
    error: current.error,
    stale: current.stale,
    hasData: current.data !== undefined,
  };
}
