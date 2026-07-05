// Unit tests for example-site's logic (pure — node environment, no jsdom).
import { describe, expect, it } from "vitest";

import { formatApiStatus, greeting } from "./logic";

describe("greeting", () => {
  it("names the project", () => {
    expect(greeting("demo")).toContain("demo");
  });
});

describe("formatApiStatus", () => {
  it("handles the unwired case", () => {
    expect(formatApiStatus(null, null).ok).toBe(false);
  });
  it("reports healthy on 200", () => {
    const s = formatApiStatus(200, { ok: true });
    expect(s.ok).toBe(true);
    expect(s.detail).toContain("ok");
  });
  it("reports failures with the status code", () => {
    expect(formatApiStatus(503, null).detail).toContain("503");
  });
});
