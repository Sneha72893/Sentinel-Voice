/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#070b12",
          900: "#0b1220",
          800: "#111827",
          700: "#1a2332",
          600: "#243044",
        },
        signal: {
          cyan: "#2dd4bf",
          amber: "#f59e0b",
          danger: "#f43f5e",
          safe: "#34d399",
        },
      },
      fontFamily: {
        display: ['"Syne"', "system-ui", "sans-serif"],
        body: ['"DM Sans"', "system-ui", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 40px rgba(45, 212, 191, 0.12)",
        danger: "0 0 40px rgba(244, 63, 94, 0.15)",
      },
      keyframes: {
        pulseRing: {
          "0%": { transform: "scale(1)", opacity: "0.55" },
          "100%": { transform: "scale(1.55)", opacity: "0" },
        },
        barWave: {
          "0%, 100%": { transform: "scaleY(0.35)" },
          "50%": { transform: "scaleY(1)" },
        },
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        scan: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(200%)" },
        },
      },
      animation: {
        pulseRing: "pulseRing 1.4s cubic-bezier(0.22,1,0.36,1) infinite",
        barWave: "barWave 0.9s ease-in-out infinite",
        fadeUp: "fadeUp 0.5s ease-out both",
        scan: "scan 2.2s linear infinite",
      },
    },
  },
  plugins: [],
};
