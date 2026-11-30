import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.dirname(fileURLToPath(import.meta.url));
const en = JSON.parse(fs.readFileSync(path.join(dir, "..", "messages", "en.json"), "utf-8"));
const ta = JSON.parse(fs.readFileSync(path.join(dir, "..", "messages", "ta.json"), "utf-8"));

function collectKeyPaths(obj: unknown, prefix = ""): string[] {
  if (Array.isArray(obj)) return [prefix];
  if (obj && typeof obj === "object") {
    return Object.entries(obj as Record<string, unknown>).flatMap(([k, v]) =>
      collectKeyPaths(v, prefix ? `${prefix}.${k}` : k),
    );
  }
  return [prefix];
}

test("every English message key has a Tamil counterpart", () => {
  const enKeys = collectKeyPaths(en).sort();
  const taKeys = collectKeyPaths(ta).sort();
  const missingInTamil = enKeys.filter((k) => !taKeys.includes(k));
  assert.deepEqual(missingInTamil, [], `keys missing from ta.json: ${missingInTamil.join(", ")}`);
});

test("every Tamil message key has an English counterpart (no orphans)", () => {
  const enKeys = collectKeyPaths(en).sort();
  const taKeys = collectKeyPaths(ta).sort();
  const missingInEnglish = taKeys.filter((k) => !enKeys.includes(k));
  assert.deepEqual(missingInEnglish, [], `keys missing from en.json: ${missingInEnglish.join(", ")}`);
});

test("no Tamil string is an unedited copy of its English counterpart", () => {
  function walk(enNode: unknown, taNode: unknown, prefix: string, offenders: string[]) {
    if (typeof enNode === "string" && typeof taNode === "string") {
      // allow short/numeric/punctuation-only strings to match (e.g. nothing to translate)
      if (enNode === taNode && /[a-zA-Z]{4,}/.test(enNode)) offenders.push(prefix);
      return;
    }
    if (enNode && typeof enNode === "object" && taNode && typeof taNode === "object") {
      for (const key of Object.keys(enNode as Record<string, unknown>)) {
        walk(
          (enNode as Record<string, unknown>)[key],
          (taNode as Record<string, unknown>)[key],
          prefix ? `${prefix}.${key}` : key,
          offenders,
        );
      }
    }
  }
  const offenders: string[] = [];
  walk(en, ta, "", offenders);
  assert.deepEqual(offenders, [], `untranslated (identical) strings: ${offenders.join(", ")}`);
});
