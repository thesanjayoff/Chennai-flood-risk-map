import { NextRequest, NextResponse } from "next/server";

// Open-Meteo: free, no API key, CC BY 4.0, non-commercial use notice shown
// in the UI. https://open-meteo.com/
const OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast";

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const lat = searchParams.get("lat") ?? "13.0025";
  const lon = searchParams.get("lon") ?? "80.2275";

  const url = new URL(OPEN_METEO_URL);
  url.searchParams.set("latitude", lat);
  url.searchParams.set("longitude", lon);
  url.searchParams.set("hourly", "precipitation,precipitation_probability");
  url.searchParams.set("current", "precipitation,rain");
  url.searchParams.set("forecast_hours", "12");
  url.searchParams.set("timezone", "Asia/Kolkata");

  try {
    const res = await fetch(url.toString(), { next: { revalidate: 0 } });
    if (!res.ok) {
      return NextResponse.json({ error: "upstream_error", status: res.status }, { status: 502 });
    }
    const data = await res.json();
    return NextResponse.json({
      ...data,
      attribution: "Weather data by Open-Meteo.com (CC BY 4.0). Non-commercial use.",
      fetched_at: new Date().toISOString(),
    });
  } catch {
    return NextResponse.json({ error: "fetch_failed" }, { status: 502 });
  }
}
