// ESLint (configuración "flat"): reglas recomendadas de Next.js, que incluyen react-hooks y
// jsx-a11y (accesibilidad, RNF-02), y TypeScript. Documento fundacional, sección 5.8.
import nextCoreWebVitals from "eslint-config-next/core-web-vitals";
import nextTypescript from "eslint-config-next/typescript";

const config = [
  ...nextCoreWebVitals,
  ...nextTypescript,
  { ignores: [".next/**", "node_modules/**", "next-env.d.ts"] },
];

export default config;
