/** Builds public/css/tailwind.css: run `npm run build:css` after changing classes. */
module.exports = {
  content: ["./src/pages/**/*.html", "./public/js/*.js"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        primary: "#dc2626",
        "primary-hover": "#b91c1c",
        "neutral-border": "#E5E5E5",
        "dark-base": "#111827",
        "dark-surface": "#1F2937",
      },
      fontFamily: {
        sans: [
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
      },
    },
  },
};
