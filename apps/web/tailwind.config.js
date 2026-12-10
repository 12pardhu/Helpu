/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: { extend: { colors: { emerald: { 450: "#10b981" } }, borderRadius: { "4xl": "2rem" } } },
  plugins: [],
};
