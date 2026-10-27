function readFeatureFlag(value: string | undefined, fallback = false): boolean {
  if (value == null) return fallback;
  return ["1", "true", "yes", "on"].includes(value.toLowerCase());
}

export const features = {
  alerts: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_ALERTS ?? process.env.VITE_FEATURE_ALERTS,
    true,
  ),
  settings: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_SETTINGS ??
      process.env.VITE_FEATURE_SETTINGS,
    false,
  ),
  referenceSources: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_REFERENCE_SOURCES ??
      process.env.VITE_FEATURE_REFERENCE_SOURCES,
    false,
  ),
  mqttFormatEditor: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_MQTT_FORMAT_EDITOR ??
      process.env.VITE_FEATURE_MQTT_FORMAT_EDITOR,
    false,
  ),
  variableEstimation: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_VARIABLE_ESTIMATION ??
      process.env.VITE_FEATURE_VARIABLE_ESTIMATION,
    false,
  ),
  deletedStations: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_DELETED_STATIONS ??
      process.env.VITE_FEATURE_DELETED_STATIONS,
    false,
  ),
  accountDeletion: readFeatureFlag(
    process.env.NEXT_PUBLIC_FEATURE_ACCOUNT_DELETION ??
      process.env.VITE_FEATURE_ACCOUNT_DELETION,
    false,
  ),
};