import { describe, expect, it } from "vitest";
import { buildChart, niceMax, type Frame } from "./crawler-chart";

const frame: Frame = { width: 400, height: 200, left: 40, right: 10, top: 10, bottom: 30 };
const days = (counts: number[]) => counts.map((count, i) => ({ date: `2026-12-${String(i + 1).padStart(2, "0")}`, count }));

describe("niceMax", () => {
  it("rounds up to 1, 2, 5 or 10 times a power of ten", () => {
    expect([0, 1, 3, 7, 11, 140, 546, 1001].map(niceMax)).toEqual([1, 1, 5, 10, 20, 200, 1000, 2000]);
  });
});

describe("buildChart", () => {
  it("draws each crawler from its first day to its last, 0 at the bottom and the axis maximum at the top", () => {
    const c = buildChart([{ bot: "a", daily: days([0, 50, 100]) }], frame);
    expect(c.yMax).toBe(100);
    const pts = c.series[0].points;
    expect(pts.map((p) => p.x)).toEqual([40, 215, 390]);
    expect(pts.map((p) => p.y)).toEqual([170, 90, 10]);
    expect(c.series[0].path).toBe("M40.0 170.0 L215.0 90.0 L390.0 10.0");
  });

  it("keeps the busiest crawlers, most visits first, and leaves out those with no visit at all", () => {
    const rows = [
      { bot: "quiet", daily: days([1, 1]) },
      { bot: "none", daily: days([0, 0]) },
      { bot: "busy", daily: days([9, 9]) },
    ];
    expect(buildChart(rows, frame, 2).series.map((s) => s.bot)).toEqual(["busy", "quiet"]);
  });

  it("counts a day a crawler has no row for as 0, and every line spans the same days", () => {
    const c = buildChart([{ bot: "a", daily: days([5, 5, 5]) }, { bot: "b", daily: [{ date: "2026-12-02", count: 4 }] }], frame);
    expect(c.dates).toHaveLength(3);
    expect(c.series.find((s) => s.bot === "b")!.points.map((p) => p.count)).toEqual([0, 4, 0]);
  });

  it("labels about six days, the newest always among them, and puts a single day in the middle", () => {
    const c = buildChart([{ bot: "a", daily: days(Array.from({ length: 30 }, () => 1)) }], frame);
    expect(c.xTicks.at(-1)!.date).toBe("2026-12-30");
    expect(c.xTicks.length).toBeLessThanOrEqual(7);
    const one = buildChart([{ bot: "a", daily: days([3]) }], frame);
    expect(one.series[0].points[0].x).toBe(215);
  });

  it("gives an empty chart no lines and a usable axis", () => {
    const c = buildChart([], frame);
    expect(c.series).toEqual([]);
    expect(c.yMax).toBe(1);
  });
});

describe("buildChart with crawlers picked", () => {
  const rows = [
    { bot: "giant", daily: days([9000, 8000]) },
    { bot: "mid", daily: days([40, 90]) },
    { bot: "small", daily: days([3, 7]) },
  ];

  it("scales the axis to the picked crawlers only, so a giant one no longer flattens the rest", () => {
    const all = buildChart(rows, frame, 12);
    expect(all.yMax).toBe(10000);
    expect(all.series.map((s) => s.shown)).toEqual([true, true, true]);
    const two = buildChart(rows, frame, 12, new Set(["mid", "small"]));
    expect(two.yMax).toBe(100);
    expect(two.series.map((s) => s.shown)).toEqual([false, true, true]);
    expect(two.series[2].points[1].y).toBeCloseTo(158.8);
  });

  it("keeps the order whatever is picked, so a crawler keeps its colour", () => {
    expect(buildChart(rows, frame, 12, new Set(["small"])).series.map((s) => s.bot)).toEqual(["giant", "mid", "small"]);
  });

  it("shows all when nothing picked has a line in this window", () => {
    for (const picked of [new Set<string>(), new Set(["gone"])]) {
      const c = buildChart(rows, frame, 12, picked);
      expect(c.series.every((s) => s.shown)).toBe(true);
      expect(c.yMax).toBe(10000);
    }
  });
});
