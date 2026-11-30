import test from "node:test";
import assert from "node:assert/strict";
import {
  generalizeLocation,
  isRateLimited,
  ReportValidationError,
  sanitizeText,
  validateReportInput,
} from "../lib/reportValidation.ts";

const AOI_BOUNDS = { min_lon: 80.205, min_lat: 12.985, max_lon: 80.25, max_lat: 13.02 };

test("validateReportInput accepts a well-formed report", () => {
  const out = validateReportInput({ lat: 13.0, lon: 80.22, depth_category: "knee", notes: "water rising" });
  assert.equal(out.depth_category, "knee");
  assert.equal(out.lat, 13.0);
});

test("validateReportInput rejects a location outside the Chennai metro bbox", () => {
  assert.throws(
    () => validateReportInput({ lat: 28.6, lon: 77.2, depth_category: "ankle" }),
    ReportValidationError,
  );
});

test("validateReportInput rejects an invalid depth category", () => {
  assert.throws(
    () => validateReportInput({ lat: 13.0, lon: 80.22, depth_category: "neck-deep" }),
    ReportValidationError,
  );
});

test("sanitizeText strips HTML tags and control characters", () => {
  const out = sanitizeText("<script>alert(1)</script>hello\x07world");
  assert.ok(!out.includes("<"));
  assert.ok(!out.includes("\x07"));
});

test("sanitizeText truncates to maxLen", () => {
  const out = sanitizeText("a".repeat(100), 10);
  assert.equal(out.length, 10);
});

test("generalizeLocation never returns the exact input coordinate", () => {
  const exact = { lat: 13.001234, lon: 80.221234 };
  const result = generalizeLocation(exact.lat, exact.lon, AOI_BOUNDS, 35, 42);
  assert.notEqual(result.public_lat, exact.lat);
  assert.notEqual(result.public_lon, exact.lon);
  assert.ok(result.grid_row >= 0 && result.grid_row < 35);
  assert.ok(result.grid_col >= 0 && result.grid_col < 42);
});

test("generalizeLocation snaps two nearby points to the same cell", () => {
  const a = generalizeLocation(13.0001, 80.2201, AOI_BOUNDS, 35, 42);
  const b = generalizeLocation(13.00015, 80.22015, AOI_BOUNDS, 35, 42);
  assert.deepEqual(a, b);
});

test("isRateLimited allows up to the limit then blocks", () => {
  const key = `test-key-${Date.now()}`;
  for (let i = 0; i < 5; i++) {
    assert.equal(isRateLimited(key, 5, 60_000), false, `request ${i} should not be rate limited`);
  }
  assert.equal(isRateLimited(key, 5, 60_000), true);
});
