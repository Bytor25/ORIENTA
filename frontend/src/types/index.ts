export type StationStatus = "online" | "offline" | "warning";

export interface Location {
  latitude: number;
  longitude: number;
  description: string;
}

export interface Station {
  id: string;
  name: string;
  location: Location;
  status: StationStatus;
  last_update: string;
}

export interface Measurement {
  station_id: string;
  timestamp: string;
  temperature: number | null;
  humidity: number | null;
  co2: number | null;
  pm25: number | null;
  pm10: number | null;
  extra_variables: Record<string, number | string | boolean | null>;
}

export interface Alert {
  id: string;
  station_id: string;
  variable: string;
  severity: "info" | "warning" | "critical";
  message: string;
  value: number;
  timestamp: string;
}

export interface DashboardSummary {
  total_stations: number;
  active_stations: number;
  warning_stations: number;
  offline_stations: number;
  last_update: string | null;
  average_temperature: number | null;
  average_humidity: number | null;
  average_co2: number | null;
  average_pm25: number | null;
  average_pm10: number | null;
}

export type TimeRange = "24h" | "7d" | "30d";
