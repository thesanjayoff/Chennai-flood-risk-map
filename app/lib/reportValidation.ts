// Mirrors the validation/generalization rules in
// pipeline/src/neer_nokku/citizen_reports.py, reimplemented in TypeScript
// for the API route (the two are not auto-synced -- if one changes, check
// the other).

export const ALLOWED_DEPTH = ["ankle", "knee", "waist"] as const;
export type DepthCategory = (typeof ALLOWED_DEPTH)[number];

export interface AoiBounds {
  min_lon: number;
  min_lat: number;
  max_lon: number;
  max_lat: number;
}

export class ReportValidationError extends Error {}

export function sanitizeText(text: unknown, maxLen = 500): string {
  if (typeof text !== "string" || !text) return "";
  const noTags = text.replace(/<[^>]*>/g, "");
  const noControl = noTags.replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, "");
  return noControl.trim().slice(0, maxLen);
}

export function validateReportInput(body: Record<string, unknown>): {
  lat: number;
  lon: number;
  depth_category: DepthCategory;
  notes: string;
} {
  const lat = Number(body.lat);
  const lon = Number(body.lon);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
    throw new ReportValidationError("lat/lon missing or not numeric");
  }
  // Chennai metro area, generously bounded
  if (lat < 12.7 || lat > 13.3 || lon < 79.9 || lon > 80.5) {
    throw new ReportValidationError("location falls outside the Chennai metro area");
  }

  const depth = String(body.depth_category ?? "").toLowerCase();
  if (!ALLOWED_DEPTH.includes(depth as DepthCategory)) {
    throw new ReportValidationError(`depth_category must be one of ${ALLOWED_DEPTH.join(", ")}`);
  }

  return { lat, lon, depth_category: depth as DepthCategory, notes: sanitizeText(body.notes) };
}

/** Snap an exact lat/lon to the centre of its ~100 m grid cell, using the
 * same row/col dimensions as the pipeline's grid (from methodology.json).
 * This is a coarse lon/lat-space approximation of the pipeline's proper
 * UTM grid -- good enough for privacy generalization, not for analysis. */
export function generalizeLocation(lat: number, lon: number, bounds: AoiBounds, rows: number, cols: number) {
  const col = Math.min(cols - 1, Math.max(0, Math.floor(((lon - bounds.min_lon) / (bounds.max_lon - bounds.min_lon)) * cols)));
  const row = Math.min(rows - 1, Math.max(0, Math.floor(((bounds.max_lat - lat) / (bounds.max_lat - bounds.min_lat)) * rows)));

  const cellLonSize = (bounds.max_lon - bounds.min_lon) / cols;
  const cellLatSize = (bounds.max_lat - bounds.min_lat) / rows;
  const publicLon = bounds.min_lon + (col + 0.5) * cellLonSize;
  const publicLat = bounds.max_lat - (row + 0.5) * cellLatSize;

  return { grid_row: row, grid_col: col, public_lon: Number(publicLon.toFixed(4)), public_lat: Number(publicLat.toFixed(4)) };
}

/** Simple in-memory sliding-window rate limiter, per IP. Resets on
 * redeploy/restart -- fine for a single-instance demo, NOT sufficient for
 * a multi-instance production deployment (use a shared store there). */
const submissionLog = new Map<string, number[]>();

export function isRateLimited(key: string, maxPerWindow = 5, windowMs = 60 * 60 * 1000): boolean {
  const now = Date.now();
  const timestamps = (submissionLog.get(key) ?? []).filter((t) => now - t < windowMs);
  if (timestamps.length >= maxPerWindow) {
    submissionLog.set(key, timestamps);
    return true;
  }
  timestamps.push(now);
  submissionLog.set(key, timestamps);
  return false;
}
