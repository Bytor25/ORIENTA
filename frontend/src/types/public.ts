// Respuestas de la API pública (/api/v1/public). Solo lectura, sin sesión.

export type StationState = "NoData" | "Active" | "Warning" | "Error" | "Inactive";
export type AlertLevel = "Ninguno" | "Warning" | "Critical";
export type SensorState = "Ok" | "Warning" | "Offline";
export type RangeKey = "24h" | "7d" | "30d" | "1y" | "2y";

export interface PublicValue {
  variable: string;
  name: string;
  symbol: string;
  unit: string;
  value: number;
  time: string;
}

export interface PublicSensor {
  key: string;
  name: string;
  state: SensorState;
  last_data_at: string | null;
  values: PublicValue[];
}

export interface PublicAlert {
  sensor: string;
  variable: string;
  level: "Warning" | "Critical";
}

export interface PublicStation {
  code: string;
  name: string;
  description: string | null;
  address: string | null;
  latitude: number | null;
  longitude: number | null;
  state: StationState;
  alert_level: AlertLevel;
  last_message_at: string | null;
  sensors: PublicSensor[];
  alerts: PublicAlert[];
}

export interface CatalogVariable {
  key: string;
  name: string;
  symbol: string;
  unit: string;
}

export interface CatalogSensor {
  key: string;
  name: string;
  variables: CatalogVariable[];
}

export interface SeriesPoint {
  time: string;
  average: number;
  minimum: number;
  maximum: number;
  count: number;
}

export interface StationSeries {
  station_code: string;
  station_name: string;
  points: SeriesPoint[];
}

export interface SeriesResponse {
  sensor: string;
  variable: string;
  variable_name: string | null;
  unit: string | null;
  range: RangeKey;
  interval_seconds: number;
  series: StationSeries[];
}

export interface ReadingRow {
  time: string;
  station_code: string;
  station_name: string;
  sensor: string;
  variable: string;
  variable_name: string;
  unit: string;
  value: number;
  corrected: boolean;
}
