/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
      "./src/**/*.{js,jsx,ts,tsx}",
    ],
    theme: {
      extend: {
        colors: {
          paper: '#F9F7F2',      // Main Background
          cream: '#FFFDF9',       // Card Background
          terracotta: '#E8A066',  // Primary Action
          steel: '#7CA5B8',      // Secondary Action
          coffee: '#594A42',      // Primary Text
        }
      },
    },
    plugins: [],
  }