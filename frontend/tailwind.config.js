/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070b18",
          900: "#0b1224",
          800: "#121a33",
          700: "#1a2544",
        },
        accent: {
          purple: "#7c5cff",
          blue: "#38bdf8",
        },
      },
      fontFamily: {
        sans: ["Inter", "Noto Sans Telugu", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(124,92,255,0.25), 0 20px 50px rgba(0,0,0,0.35)",
      },
    },
  },
  plugins: [],
};
