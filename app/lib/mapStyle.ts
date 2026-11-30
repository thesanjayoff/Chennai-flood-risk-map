import type { StyleSpecification } from "maplibre-gl";

/**
 * OpenStreetMap raster tiles as the base layer. Licence: ODbL 1.0,
 * attribution required (handled via MapLibre's AttributionControl).
 *
 * The standard tile.openstreetmap.org server is meant for light,
 * development-scale use -- see https://operations.osmfoundation.org/policies/tiles/.
 * Before any real production traffic, swap `tiles` below for a dedicated
 * provider (e.g. a paid-tier-free OSM-based raster/vector provider) so this
 * non-commercial civic project doesn't strain the volunteer-run OSM tile
 * servers.
 */
export const osmRasterStyle: StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      maxzoom: 19,
      attribution: "© OpenStreetMap contributors",
    },
  },
  layers: [
    {
      id: "osm-base",
      type: "raster",
      source: "osm",
    },
  ],
};
