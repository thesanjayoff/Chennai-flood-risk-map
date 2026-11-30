import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Cache Components' static-shell validation fights almost every page
  // here: locale comes from localStorage, the map/forms are fully
  // client-rendered, and ward/compare pages read router params and
  // geolocation. None of that benefits from a prerendered static shell,
  // so we opt out rather than wrap every page in Suspense for no gain.
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
