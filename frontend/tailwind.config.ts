import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0f172a",
          900: "#0f1f3d",
          800: "#1e293b",
          700: "#334155",
        },
      },
      backdropBlur: { xs: "2px" },
    },
  },
  plugins: [],
};
export default config;
