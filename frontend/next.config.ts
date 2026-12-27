import type { NextConfig } from "next";
import { withSentryConfig } from "@sentry/nextjs/config";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Solo la imagen de Docker pide el modo "standalone" (NEXT_OUTPUT=standalone); así el
  // desarrollo y `next start` locales no cambian.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
};

export default withSentryConfig(nextConfig, {
  org: "juan-pablo-hincapie-torres",
  project: "iot-monitoring-frontend",
  // Sube los source maps solo si hay token (CI); sin token la compilación sigue igual.
  authToken: process.env.SENTRY_AUTH_TOKEN,
  widenClientFileUpload: true,
  silent: !process.env.CI,
});
