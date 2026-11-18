import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  // Solo la imagen de Docker pide el modo "standalone" (NEXT_OUTPUT=standalone); así el
  // desarrollo y `next start` locales no cambian.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
