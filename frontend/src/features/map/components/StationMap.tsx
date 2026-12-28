"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { createRoot, type Root } from "react-dom/client";
import { StationPopup } from "@/features/map/components/StationPopup";
import { stationTone } from "@/lib/status";
import { cn } from "@/lib/utils";
import type { PublicStation } from "@/types/public";

// Centro de Rionegro, Antioquia, si todavía no hay estaciones que encuadrar.
const RIONEGRO: L.LatLngExpression = [6.1552, -75.3738];

/** Marcador con forma de gota: color según el nivel y, dentro, barras (con datos) o un guion (sin datos). */
function pinIcon(color: string, muted: boolean) {
  const glyph = muted
    ? '<rect x="9" y="14.5" width="14" height="3" rx="1.5" fill="#fff"/>'
    : '<rect x="9" y="17" width="3.4" height="5" rx="1" fill="#fff"/><rect x="14.3" y="13" width="3.4" height="9" rx="1" fill="#fff"/><rect x="19.6" y="9" width="3.4" height="13" rx="1" fill="#fff"/>';
  return L.divIcon({
    className: "orienta-pin",
    html: `<svg width="32" height="42" viewBox="0 0 32 42" aria-hidden="true"><path d="M16 40C16 40 3 26 3 16a13 13 0 0 1 26 0c0 10-13 24-13 24z" fill="${color}" stroke="#fff" stroke-width="2"/>${glyph}</svg>`,
    iconSize: [32, 42],
    iconAnchor: [16, 40],
    popupAnchor: [0, -38],
  });
}

/** Mapa de estaciones (V-02): un marcador por estación, con color según su nivel de alerta. */
export default function StationMap({
  stations,
  className,
  onPopupChange,
}: {
  stations: PublicStation[];
  className?: string;
  /** Avisa cuando se abre o se cierra la ventana de una estación. */
  onPopupChange?: (open: boolean) => void;
}) {
  const router = useRouter();
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<L.LayerGroup | null>(null);
  const framed = useRef(false);
  const drawn = useRef("");
  const roots = useRef(new Set<Root>());
  const popupChange = useRef(onPopupChange);
  useEffect(() => {
    popupChange.current = onPopupChange;
  }, [onPopupChange]);

  useEffect(() => {
    if (!container.current || map.current) return;
    const openRoots = roots.current;
    map.current = L.map(container.current, { scrollWheelZoom: true }).setView(RIONEGRO, 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => {
      map.current?.remove();
      map.current = null;
      drawn.current = "";
      const pending = [...openRoots];
      openRoots.clear();
      setTimeout(() => pending.forEach((root) => root.unmount()));
    };
  }, []);

  useEffect(() => {
    if (!map.current || !layer.current) return;
    // La lista se refresca sola: si no cambió nada no se redibuja, para no cerrar la ventana abierta.
    const signature = JSON.stringify(stations);
    if (signature === drawn.current) return;
    drawn.current = signature;
    layer.current.clearLayers();
    const points: L.LatLngTuple[] = [];

    stations.forEach((station) => {
      if (station.latitude === null || station.longitude === null) return;
      const tone = stationTone(station.state, station.alert_level);
      const open = () => router.push(`/stations/${encodeURIComponent(station.code)}`);
      const marker = L.marker([station.latitude, station.longitude], {
        icon: pinIcon(tone.marker, tone.muted),
        title: `${station.name}: ${tone.label}`,
        alt: `${station.name}: ${tone.label}`,
      });
      marker.bindPopup(
        L.popup({
          closeButton: false,
          className: "orienta-popup",
          autoPanPaddingTopLeft: [16, 16],
          autoPanPaddingBottomRight: [16, 120],
          maxWidth: 340,
        }),
      );
      let root: Root | null = null;
      marker.on("popupopen", (event) => {
        popupChange.current?.(true);
        const node = document.createElement("div");
        root = createRoot(node);
        roots.current.add(root);
        root.render(
          <StationPopup station={station} onOpen={open} onClose={() => marker.closePopup()} />,
        );
        event.popup.setContent(node);
        // El contenido se dibuja un instante después: se recalcula el tamaño para que el mapa se desplace y lo muestre entero.
        setTimeout(() => event.popup.update(), 60);
      });
      marker.on("popupclose", () => {
        popupChange.current?.(false);
        const closing = root;
        root = null;
        if (!closing) return;
        roots.current.delete(closing);
        setTimeout(() => closing.unmount());
      });
      marker.addTo(layer.current!);
      points.push([station.latitude, station.longitude]);
    });

    if (!framed.current && points.length) {
      map.current.fitBounds(L.latLngBounds(points), { padding: [40, 40], maxZoom: 15 });
      framed.current = true;
    }
  }, [stations, router]);

  return (
    <div
      ref={container}
      role="region"
      aria-label="Mapa de estaciones de monitoreo"
      className={cn("z-0 w-full overflow-hidden border border-line bg-line", className)}
    />
  );
}
