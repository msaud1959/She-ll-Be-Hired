import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: { DEFAULT: "#1f6feb", dark: "#0d419d", ink: "#0b1f3a" },
      },
    },
  },
  plugins: [],
};
export default config;
