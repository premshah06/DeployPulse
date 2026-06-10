/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0f1117",
        surface: "#1a1d27",
        "surface-raised": "#21253a",
        border: "#2a2f45",
        "text-primary": "#e8eaf0",
        "text-secondary": "#8892a4",
        blue: { accent: "#4f8ef7" },
        green: { accent: "#34c77b" },
        red: { accent: "#f74f4f" },
        orange: { accent: "#f79c4f" },
        gray: { accent: "#5a6377" },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
