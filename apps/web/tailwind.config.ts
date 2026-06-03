import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#17211f",
        paper: "#f6f3ec",
        moss: "#42675a",
        coral: "#d6634f",
        sky: "#3078a6"
      },
      boxShadow: {
        soft: "0 20px 50px rgba(28, 42, 38, 0.12)"
      }
    }
  },
  plugins: []
};

export default config;
