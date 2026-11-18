import type { Config } from "tailwindcss";

export default {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#10231f",
        mist: "#f3f7f5",
        leaf: "#128267",
        lime: "#b9e768",
      },
      boxShadow: { card: "0 12px 35px rgba(20, 54, 46, .08)" },
    },
  },
  plugins: [],
} satisfies Config;
