import fs from "node:fs";
import path from "node:path";

// Single source of truth for the app's name and shared constants, shared
// with the Python pipeline (see config/app.config.json). Renaming the
// product means editing exactly that one file.
export interface AppConfig {
  appName: string;
  appNameTamil: string;
  tagline: string;
  taglineTamil: string;
  cellSizeMeters: number;
  city: string;
  country: string;
  disclaimer: string;
  repoDataVersion: string;
}

const CONFIG_PATH = path.join(process.cwd(), "..", "config", "app.config.json");

export function loadAppConfig(): AppConfig {
  const raw = fs.readFileSync(CONFIG_PATH, "utf-8");
  return JSON.parse(raw) as AppConfig;
}

export const appConfig = loadAppConfig();
