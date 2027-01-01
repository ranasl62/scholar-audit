/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: "#122033",
        navy: "#143554",
        paper: "#F3F6F9",
        line: "#D5DEE8",
        muted: "#4A5C6E",
        brass: "#8A5818",
        pine: "#0E6B48",
        clay: "#A33328",
      },
      fontFamily: {
        serif: ["var(--font-serif)", "Georgia", "Cambria", "Times New Roman", "serif"],
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(18, 32, 51, 0.04), 0 8px 24px rgba(18, 32, 51, 0.05)",
      },
    },
  },
  plugins: [],
};
