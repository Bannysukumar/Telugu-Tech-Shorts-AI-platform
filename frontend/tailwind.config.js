/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#060910",
          900: "#0a1020",
          800: "#111827",
          700: "#1a2438",
          600: "#243049",
        },
        accent: {
          purple: "#6d8cff",
          blue: "#3ec6ff",
          mint: "#3ddc97",
          coral: "#ff6b6b",
        },
        ink: {
          50: "#f4f7fb",
          100: "#e2e8f4",
          300: "#9aa8c7",
          400: "#7b8bab",
          500: "#5c6b8a",
        },
      },
      fontFamily: {
        display: ["Sora", "Noto Sans Telugu", "sans-serif"],
        sans: ["IBM Plex Sans", "Noto Sans Telugu", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        panel: "0 1px 0 rgba(255,255,255,0.04) inset, 0 18px 40px rgba(0,0,0,0.35)",
        soft: "0 10px 30px rgba(0,0,0,0.25)",
      },
      backgroundImage: {
        studio:
          "radial-gradient(1200px 600px at 10% -10%, rgba(62,198,255,0.12), transparent 55%), radial-gradient(900px 500px at 90% 0%, rgba(109,140,255,0.10), transparent 50%), linear-gradient(180deg, #060910 0%, #0a1020 40%, #060910 100%)",
      },
    },
  },
  plugins: [],
};
