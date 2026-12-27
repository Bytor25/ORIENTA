import * as Sentry from "@sentry/nextjs";

Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  enabled: Boolean(process.env.NEXT_PUBLIC_SENTRY_DSN),
  environment: process.env.NODE_ENV,

  // Todas las trazas en desarrollo; 10 % en producción.
  tracesSampleRate: process.env.NODE_ENV === "development" ? 1.0 : 0.1,
  // Las trazas viajan al backend (FastAPI) para enlazar frontend y servidor.
  tracePropagationTargets: ["localhost", /^\//, process.env.NEXT_PUBLIC_API_URL ?? ""].filter(
    Boolean,
  ),

  integrations: [Sentry.replayIntegration()],
  // Session Replay: 10 % de las sesiones y todas las que tengan un error.
  replaysSessionSampleRate: 0.1,
  replaysOnErrorSampleRate: 1.0,
});

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart;
