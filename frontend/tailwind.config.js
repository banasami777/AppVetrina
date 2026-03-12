/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#182127",
        sand: "#f3eee6",
        clay: "#cf6f4a",
        moss: "#5b7c5d",
      },
      fontFamily: {
        sans: ["'Manrope'", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
