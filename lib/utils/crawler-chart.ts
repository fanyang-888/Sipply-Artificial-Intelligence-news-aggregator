// Geometry of the crawler line chart: pure numbers in, plain paths out, so it can be tested without a browser.

export type DailyCount = { date: string; count: number };
export type ChartInput = { bot: string; daily: DailyCount[] };

export type ChartPoint = { x: number; y: number; date: string; count: number };
export type ChartSeries = { bot: string; total: number; shown: boolean; points: ChartPoint[]; path: string };
export type Chart = {
  dates: string[];
  yMax: number;
  yTicks: { value: number; y: number }[];
  xTicks: { date: string; x: number }[];
  series: ChartSeries[];
};

export type Frame = { width: number; height: number; left: number; right: number; top: number; bottom: number };

/** Round up to 1, 2, 5 or 10 times a power of ten, so the axis ends on a number a person would pick. */
export function niceMax(value: number): number {
  if (!(value > 0)) return 1;
  const pow = 10 ** Math.floor(Math.log10(value));
  const f = value / pow;
  const step = f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10;
  return step * pow;
}

/**
 * The lines of the `top` crawlers with most visits in the window. Days a crawler has no row for count as 0,
 * and every line spans the same days. With `picked` crawlers only those are `shown` and the axis fits them;
 * all are still returned, in the same order, so each keeps its colour. Picking none of them shows all.
 */
export function buildChart(rows: ChartInput[], frame: Frame, top = 6, picked?: ReadonlySet<string>): Chart {
  const dates = [...new Set(rows.flatMap((r) => r.daily.map((d) => d.date)))].sort();
  const totals = rows
    .map((r) => ({ r, total: r.daily.reduce((n, d) => n + d.count, 0) }))
    .filter((x) => x.total > 0)
    .sort((a, b) => b.total - a.total || a.r.bot.localeCompare(b.r.bot))
    .slice(0, top);

  const plotW = frame.width - frame.left - frame.right;
  const plotH = frame.height - frame.top - frame.bottom;
  const anyPicked = totals.some((x) => picked?.has(x.r.bot));
  const isShown = (bot: string) => !anyPicked || picked!.has(bot);
  const peak = Math.max(0, ...totals.filter((x) => isShown(x.r.bot)).flatMap((x) => x.r.daily.map((d) => d.count)));
  const yMax = niceMax(peak);
  const xAt = (i: number) => frame.left + (dates.length <= 1 ? plotW / 2 : (i / (dates.length - 1)) * plotW);
  const yAt = (v: number) => frame.top + plotH - (v / yMax) * plotH;

  const series = totals.map(({ r, total }) => {
    const byDate = new Map(r.daily.map((d) => [d.date, d.count]));
    const points = dates.map((date, i) => {
      const count = byDate.get(date) ?? 0;
      return { x: xAt(i), y: yAt(count), date, count };
    });
    const path = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
    return { bot: r.bot, total, shown: isShown(r.bot), points, path };
  });

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((f) => ({ value: Math.round(yMax * f), y: yAt(yMax * f) }));
  // About six labels, counted back from the newest day so that day is always labelled
  const every = Math.max(1, Math.ceil(dates.length / 6));
  const xTicks: Chart["xTicks"] = [];
  for (let i = dates.length - 1; i >= 0; i -= every) xTicks.unshift({ date: dates[i], x: xAt(i) });

  return { dates, yMax, yTicks, xTicks, series };
}
