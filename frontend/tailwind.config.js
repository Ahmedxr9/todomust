/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef6ff",
          100: "#d9ebff",
          500: "#2f7de1",
          600: "#2568c4",
          700: "#1d529e",
        },
      },
    },
  },
  plugins: [],
};
