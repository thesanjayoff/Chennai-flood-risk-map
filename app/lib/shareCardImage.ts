import type { WardProperties } from "@/lib/types";
import { RANK_COLORS } from "@/lib/types";

function rankFromScore(score: number): number {
  if (score < 0.2) return 0;
  if (score < 0.4) return 1;
  if (score < 0.6) return 2;
  if (score < 0.8) return 3;
  return 4;
}

function wrapText(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, maxWidth: number, lineHeight: number): number {
  const words = text.split(" ");
  let line = "";
  let cursorY = y;
  for (const word of words) {
    const test = line ? `${line} ${word}` : word;
    if (ctx.measureText(test).width > maxWidth && line) {
      ctx.fillText(line, x, cursorY);
      line = word;
      cursorY += lineHeight;
    } else {
      line = test;
    }
  }
  if (line) ctx.fillText(line, x, cursorY);
  return cursorY + lineHeight;
}

export interface WardCardImageLabels {
  rankBand: string;
  confidence: string;
  population: string;
  disclaimer: string;
  topReasons: string;
}

/** Renders a shareable ward-card PNG, with the uncertainty/disclaimer text
 * baked into the image itself (not just the surrounding app chrome) so the
 * caveats travel with the image on WhatsApp. */
export async function generateWardCardImage(
  ward: WardProperties,
  opts: { locale: "en" | "ta"; appName: string; labels: WardCardImageLabels },
): Promise<Blob | null> {
  // toBlob is callback-based; wrap it so callers can await a single promise.
  return new Promise((resolve) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1080;
    canvas.height = 1350;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      resolve(null);
      return;
    }
    drawWardCard(ctx, canvas, ward, opts);
    canvas.toBlob((blob) => resolve(blob), "image/png");
  });
}

function drawWardCard(
  ctx: CanvasRenderingContext2D,
  canvas: HTMLCanvasElement,
  ward: WardProperties,
  opts: Parameters<typeof generateWardCardImage>[1],
) {
  const score = ward.susceptibility_area_weighted ?? 0;
  const rank = rankFromScore(score);
  const name = opts.locale === "ta" ? ward.ward_name_ta : ward.ward_name_en;
  const zone = opts.locale === "ta" ? ward.zone_name_ta : ward.zone_name_en;

  ctx.fillStyle = "#f4f8f7";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.fillStyle = "#0f6e5c";
  ctx.font = "bold 44px sans-serif";
  ctx.fillText(opts.appName, 60, 90);

  ctx.fillStyle = "#1f2937";
  ctx.font = "bold 56px sans-serif";
  ctx.fillText(name, 60, 190);
  ctx.font = "32px sans-serif";
  ctx.fillStyle = "#4b5563";
  ctx.fillText(zone, 60, 240);

  ctx.fillStyle = RANK_COLORS[rank];
  ctx.fillRect(60, 290, canvas.width - 120, 160);
  ctx.fillStyle = "#1f2937";
  ctx.font = "bold 52px sans-serif";
  ctx.fillText(opts.labels.rankBand, 90, 350);
  ctx.font = "40px sans-serif";
  ctx.fillText(`${(score * 100).toFixed(0)} / 100`, 90, 410);

  ctx.fillStyle = "#1f2937";
  ctx.font = "30px sans-serif";
  ctx.fillText(opts.labels.confidence, 60, 510);
  ctx.fillText(`${opts.labels.population}: ${ward.estimated_population?.toLocaleString() ?? "—"}`, 60, 555);

  if (ward.top_reasons?.length) {
    ctx.font = "bold 32px sans-serif";
    ctx.fillText(opts.labels.topReasons, 60, 630);
    ctx.font = "28px sans-serif";
    let y = 675;
    for (const reason of ward.top_reasons.slice(0, 3)) {
      const text = opts.locale === "ta" ? reason.text_ta : reason.text_en;
      y = wrapText(ctx, `• ${text}`, 60, y, canvas.width - 120, 36) + 10;
    }
  }

  ctx.fillStyle = "#fef3c7";
  const bannerY = canvas.height - 220;
  ctx.fillRect(0, bannerY, canvas.width, 220);
  ctx.fillStyle = "#92400e";
  ctx.font = "28px sans-serif";
  wrapText(ctx, `⚠ ${opts.labels.disclaimer}`, 60, bannerY + 60, canvas.width - 120, 36);
}
