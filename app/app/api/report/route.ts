import fs from "node:fs/promises";
import path from "node:path";
import { NextRequest, NextResponse } from "next/server";
import { generalizeLocation, isRateLimited, ReportValidationError, validateReportInput } from "@/lib/reportValidation";

// NOTE on persistence: this writes to a local JSON file for the demo. On a
// stateless/serverless deployment (e.g. Vercel Functions) that file does
// NOT persist across invocations or deploys. A real deployment needs a
// real moderated datastore -- this route demonstrates the validation,
// privacy-generalization, and rate-limiting logic, not production storage.
const INBOX_PATH = path.join(process.cwd(), "..", "data", "citizen_reports_inbox.json");
const METHODOLOGY_PATH = path.join(process.cwd(), "public", "data", "methodology.json");

interface StoredReport {
  report_id: string;
  grid_row: number;
  grid_col: number;
  public_lon: number;
  public_lat: number;
  depth_category: string;
  notes: string;
  had_photo: boolean;
  verification_status: "unverified";
  submitted_at: string;
}

async function readInbox(): Promise<StoredReport[]> {
  try {
    const raw = await fs.readFile(INBOX_PATH, "utf-8");
    return JSON.parse(raw) as StoredReport[];
  } catch {
    return [];
  }
}

export async function POST(request: NextRequest) {
  const ip = request.headers.get("x-forwarded-for") ?? "local";
  if (isRateLimited(ip)) {
    return NextResponse.json({ error: "rate_limited" }, { status: 429 });
  }

  let body: Record<string, unknown>;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "invalid_json" }, { status: 400 });
  }

  let validated;
  try {
    validated = validateReportInput(body);
  } catch (err) {
    if (err instanceof ReportValidationError) {
      return NextResponse.json({ error: "invalid", message: err.message }, { status: 400 });
    }
    throw err;
  }

  const methodologyRaw = await fs.readFile(METHODOLOGY_PATH, "utf-8").catch(() => null);
  const methodology = methodologyRaw ? JSON.parse(methodologyRaw) : null;
  const bounds = methodology?.aoi_bounds_wgs84 ?? { min_lon: 80.205, min_lat: 12.985, max_lon: 80.25, max_lat: 13.02 };
  const rows = methodology?.aoi_rows ?? 35;
  const cols = methodology?.aoi_cols ?? 42;

  const generalized = generalizeLocation(validated.lat, validated.lon, bounds, rows, cols);

  const report: StoredReport = {
    report_id: `RPT-LIVE-${Date.now()}`,
    grid_row: generalized.grid_row,
    grid_col: generalized.grid_col,
    public_lon: generalized.public_lon,
    public_lat: generalized.public_lat,
    depth_category: validated.depth_category,
    notes: validated.notes,
    had_photo: Boolean(body.had_photo),
    verification_status: "unverified",
    submitted_at: new Date().toISOString(),
  };

  const inbox = await readInbox();
  inbox.push(report);
  await fs.mkdir(path.dirname(INBOX_PATH), { recursive: true });
  await fs.writeFile(INBOX_PATH, JSON.stringify(inbox, null, 2), "utf-8");

  return NextResponse.json({ ok: true, report_id: report.report_id }, { status: 201 });
}
