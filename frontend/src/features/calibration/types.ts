// Respuestas de /admin/calibration (Épica 4). Los resultados no se guardan: viven un rato en el servidor.

export interface ModelInfo {
  key: string;
  label: string;
  description: string;
  export_format: "json" | "joblib";
}

export interface Metrics {
  n: number;
  r2: number | null;
  rmse: number;
  mae: number;
  bias: number;
  slope: number | null;
}

export interface ModelResult {
  key: string;
  label: string;
  error: string | null;
  raw: Metrics | null;
  calibrated: Metrics | null;
  improved_r2: boolean | null;
  train_seconds: number | null;
  predict_ms_per_1000: number | null;
  model_bytes: number | null;
  out_of_range_fraction: number | null;
  /** (referencia, crudo, calibrado) de una muestra del bloque de prueba */
  points: [number, number, number][];
  export_format: "json" | "joblib";
  can_download: boolean;
}

export interface CalibrationResult {
  aligned_minutes: number;
  train_minutes: number;
  test_minutes: number;
  train_start: string;
  train_end: string;
  test_start: string;
  test_end: string;
  features: string[];
  seed: number;
  warnings: string[];
  excluded_corrected: Record<string, number>;
  models: ModelResult[];
}

export type RunState = "Queued" | "Training" | "Completed" | "Error" | "Canceled";

export interface Run {
  id: string;
  state: RunState;
  progress: number;
  message: string;
  can_cancel: boolean;
  error: string | null;
  created_at: string;
  result: CalibrationResult | null;
}

export interface SeriesPayload {
  station: string;
  sensor: string;
  variable: string;
}
