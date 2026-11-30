// maplibre-gl's module worker can't be resolved by Turbopack's static
// bundling of its runtime Blob-based loader (see components/MapView.tsx).
// Keep a copy of the library's own pre-built worker bundle in public/ so
// MapView can point setWorkerUrl() at a real, served file instead.
import { copyFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.dirname(fileURLToPath(new URL("..", import.meta.url)));
const src = path.join(root, "node_modules", "maplibre-gl", "dist", "maplibre-gl-worker.mjs");
const dest = path.join(root, "public", "maplibre-gl-worker.mjs");

if (!existsSync(src)) {
  console.warn(`[copy-maplibre-worker] source not found, skipping: ${src}`);
} else {
  copyFileSync(src, dest);
  console.log(`[copy-maplibre-worker] copied maplibre-gl's worker bundle to public/maplibre-gl-worker.mjs`);
}
