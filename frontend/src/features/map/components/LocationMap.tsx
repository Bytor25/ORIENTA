"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

// Centro de Rionegro, Antioquia, si todavía no hay un punto elegido.
const RIONEGRO: L.LatLngTuple = [6.1552, -75.3738];

interface Props {
  latitude: number | null;
  longitude: number | null;
  /** Si se da, el mapa es interactivo: un clic elige el punto (HU-2.3.2). Sin esto es solo de lectura (HU-3.2.4). */
  onPick?: (latitude: number, longitude: number) => void;
  className?: string;
  label: string;
}

const valid = (lat: number | null, lon: number | null): lat is number =>
  lat !== null &&
  lon !== null &&
  Number.isFinite(lat) &&
  Number.isFinite(lon) &&
  Math.abs(lat) <= 90 &&
  Math.abs(lon) <= 180;

/** Mapa pequeño con un solo punto: detalle de la estación y selector de ubicación del formulario. */
export default function LocationMap({ latitude, longitude, onPick, className, label }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const marker = useRef<L.CircleMarker | null>(null);
  const pick = useRef(onPick);
  const interactive = onPick !== undefined;

  useEffect(() => {
    pick.current = onPick;
  }, [onPick]);

  useEffect(() => {
    if (!container.current || map.current) return;
    const instance = L.map(container.current, {
      // Solo el selector (con onPick) hace zoom con la rueda; el mapa pequeño del detalle deja que la página se desplace.
      scrollWheelZoom: interactive,
      dragging: true,
      zoomControl: true,
    }).setView(RIONEGRO, 12);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(instance);
    if (interactive) {
      instance.on("click", (event: L.LeafletMouseEvent) =>
        pick.current?.(Number(event.latlng.lat.toFixed(6)), Number(event.latlng.lng.toFixed(6))),
      );
      instance.getContainer().style.cursor = "crosshair";
    }
    map.current = instance;
    return () => {
      instance.remove();
      map.current = null;
      marker.current = null;
    };
  }, [interactive]);

  useEffect(() => {
    const instance = map.current;
    if (!instance) return;
    if (!valid(latitude, longitude)) {
      marker.current?.remove();
      marker.current = null;
      return;
    }
    const point: L.LatLngTuple = [latitude, longitude as number];
    if (!marker.current) {
      marker.current = L.circleMarker(point, {
        radius: 10,
        color: "#ffffff",
        weight: 2,
        fillColor: "#059669",
        fillOpacity: 0.95,
      }).addTo(instance);
    } else {
      marker.current.setLatLng(point);
    }
    instance.setView(point, Math.max(instance.getZoom(), 15));
  }, [latitude, longitude, interactive]);

  return (
    <div
      ref={container}
      role="region"
      aria-label={label}
      className={
        className ??
        "z-0 h-64 w-full overflow-hidden rounded-2xl border border-emerald-950/5 shadow-card"
      }
    />
  );
}
