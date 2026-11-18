"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { sensorStateLabels, stationTone } from "@/lib/status";
import type { PublicStation } from "@/types/public";

// Centro de Rionegro, Antioquia, si todavía no hay estaciones que encuadrar.
const RIONEGRO: L.LatLngExpression = [6.1552, -75.3738];

function el(tag: string, text?: string, className?: string) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text; // textContent: nada de lo que viene de la API se interpreta como HTML
  if (className) node.className = className;
  return node;
}

function summary(station: PublicStation, withLink: boolean, open: () => void) {
  const box = el("div");
  box.style.minWidth = "180px";
  box.appendChild(el("strong", station.name));
  box.appendChild(
    el("div", `${station.code} · ${stationTone(station.state, station.alert_level).label}`),
  );
  box.appendChild(el("div", station.address ?? "Sin dirección registrada"));
  const list = el("ul");
  list.style.margin = "6px 0 0";
  list.style.paddingLeft = "16px";
  station.sensors.forEach((s) =>
    list.appendChild(el("li", `${s.name}: ${sensorStateLabels[s.state]}`)),
  );
  box.appendChild(list);
  if (station.alerts.length) {
    box.appendChild(el("div", `En alerta: ${station.alerts.map((a) => a.variable).join(", ")}`));
  }
  if (withLink) {
    const link = el("a", "Ver detalle");
    link.setAttribute("href", `/stations/${encodeURIComponent(station.code)}`);
    link.style.display = "inline-block";
    link.style.marginTop = "6px";
    link.style.fontWeight = "600";
    link.addEventListener("click", (event) => {
      event.preventDefault();
      open();
    });
    box.appendChild(link);
  }
  return box;
}

/** Mapa de estaciones (V-02): un marcador por estación, con color según su nivel de alerta. */
export default function StationMap({ stations }: { stations: PublicStation[] }) {
  const router = useRouter();
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<L.LayerGroup | null>(null);
  const framed = useRef(false);

  useEffect(() => {
    if (!container.current || map.current) return;
    map.current = L.map(container.current, { scrollWheelZoom: false }).setView(RIONEGRO, 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map.current);
    layer.current = L.layerGroup().addTo(map.current);
    return () => {
      map.current?.remove();
      map.current = null;
    };
  }, []);

  useEffect(() => {
    if (!map.current || !layer.current) return;
    layer.current.clearLayers();
    const touch = window.matchMedia("(hover: none)").matches;
    const points: L.LatLngTuple[] = [];

    stations.forEach((station) => {
      if (station.latitude === null || station.longitude === null) return;
      const tone = stationTone(station.state, station.alert_level);
      const open = () => router.push(`/stations/${encodeURIComponent(station.code)}`);
      const marker = L.circleMarker([station.latitude, station.longitude], {
        radius: 11,
        color: "#ffffff",
        weight: 2,
        fillColor: tone.marker,
        fillOpacity: tone.muted ? 0.45 : 0.95, // sin datos o desconectada: gris y opaca
      });
      if (touch) {
        marker.bindPopup(() => summary(station, true, open));
      } else {
        marker.bindTooltip(() => summary(station, false, open), {
          direction: "top",
          sticky: false,
        });
        marker.on("click", open);
      }
      marker.getElement?.()?.setAttribute("aria-label", `${station.name}: ${tone.label}`);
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
      className="z-0 h-[420px] w-full overflow-hidden rounded-2xl border border-emerald-950/5 shadow-card"
    />
  );
}
