import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/context/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          deep: "#0B353B",
          dark: "#0F292E",
          primary: "#0D6E5C",
          "primary-hover": "#0A5849",
          mint: "#E4F2EE",
          "mint-strong": "#8FD1C1",
          surface: "#F8FAFB",
          border: "#E4ECE9",
          muted: "#64748B",
          text: "#0F172A",
        },
      },
      borderRadius: {
        card: "12px",
        control: "10px",
      },
      boxShadow: {
        popup: "0 10px 30px -6px rgba(15, 23, 42, 0.12), 0 4px 10px -2px rgba(15, 23, 42, 0.06)",
      },
      transitionDuration: {
        DEFAULT: "160ms",
      },
    },
  },
  plugins: [],
};

export default config;
