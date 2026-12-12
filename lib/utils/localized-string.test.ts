import { describe, expect, it } from "vitest";
import { hasText } from "./localized-string";

describe("hasText", () => {
  it("is false for a field the summarizer left empty", () => {
    expect(hasText("")).toBe(false);
    expect(hasText({ en: "", zh: "" })).toBe(false);
    expect(hasText({ en: "  ", zh: "" })).toBe(false);
    expect(hasText(undefined)).toBe(false);
  });

  it("is true when either language has words", () => {
    expect(hasText("Neon costs 32% less.")).toBe(true);
    expect(hasText({ en: "Neon costs 32% less.", zh: "" })).toBe(true);
  });
});
