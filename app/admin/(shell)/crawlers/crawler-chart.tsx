"use client";

import { useMemo, useState } from "react";
import { buildChart, type ChartInput, type Frame } from "@/lib/utils/crawler-chart";

// Distinct on both the dark and the light stage; the order follows the visits, so the busiest crawler is always blue
const COLORS = ["#4a9eff", "#f2994a", "#27ae60", "#bb6bd9", "#eb5757", "#2dc4c4", "#d4b106", "#8c8c8c", "#f06292", "#8d6e63", "#9ccc65", "#7986cb"];

const FRAME: Frame = { width: 720, height: 240, left: 44, right: 12, top: 12, bottom: 28 };

type Props = {
  rows: (ChartInput & { label: string })[];
  /** What a hover shows when no day is under the pointer */
  hint: string;
  /** The button that goes back to every crawler */
  allLabel: string;
};

export function CrawlerChart({ rows, hint, allLabel }: Props) {
  // Empty: all of them. A click from there shows that crawler alone; further clicks add or remove one.
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const chart = useMemo(() => buildChart(rows, FRAME, COLORS.length, picked), [rows, picked]);
  const labels = useMemo(() => new Map(rows.map((r) => [r.bot, r.label])), [rows]);
  const [day, setDay] = useState<number | null>(null);

  if (chart.series.length === 0 || chart.dates.length === 0) return null;

  const shown = chart.series.filter((s) => s.shown);
  const all = shown.length === chart.series.length;
  const plotW = FRAME.width - FRAME.left - FRAME.right;
  const plotBottom = FRAME.height - FRAME.bottom;

  function toggle(bot: string) {
    setPicked((prev) => {
      const next = new Set(prev);
      if (next.has(bot)) next.delete(bot);
      else next.add(bot);
      return next;
    });
  }

  function onMove(e: React.PointerEvent<SVGSVGElement>) {
    const box = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - box.left) / box.width) * FRAME.width;
    const f = Math.min(1, Math.max(0, (x - FRAME.left) / plotW));
    setDay(Math.round(f * (chart.dates.length - 1)));
  }

  const dayX = day === null ? null : chart.series[0].points[day].x;

  return (
    <div className="mb-3">
      <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs">
        <li>
          <button
            type="button"
            aria-pressed={picked.size === 0}
            onClick={() => setPicked(new Set())}
            className={`text-foreground ${picked.size === 0 ? "underline underline-offset-4" : "opacity-60"}`}
          >
            {allLabel}
          </button>
        </li>
        {chart.series.map((s, i) => {
          const on = !all && s.shown;
          return (
            <li key={s.bot}>
              <button
                type="button"
                aria-pressed={on}
                onClick={() => toggle(s.bot)}
                className={`inline-flex items-center gap-1.5 ${s.shown ? "" : "opacity-40"} ${on ? "font-medium" : ""} text-foreground`}
              >
                <span aria-hidden className="inline-block h-0.5 w-3" style={{ background: COLORS[i] }} />
                {labels.get(s.bot) ?? s.bot}
              </button>
            </li>
          );
        })}
      </ul>

      <p className="mb-1 min-h-4 text-xs tabular-nums [color:var(--text-soft)]" aria-live="polite">
        {day === null
          ? hint
          : `${chart.dates[day]} · ` +
            shown
              .map((s) => ({ s, n: s.points[day].count }))
              .sort((a, b) => b.n - a.n)
              .map(({ s, n }) => `${(labels.get(s.bot) ?? s.bot).split(" (")[0]} ${n.toLocaleString()}`)
              .join(" · ")}
      </p>

      <svg
        viewBox={`0 0 ${FRAME.width} ${FRAME.height}`}
        className="w-full touch-none select-none"
        role="img"
        aria-label={shown.map((s) => labels.get(s.bot) ?? s.bot).join(", ")}
        onPointerMove={onMove}
        onPointerLeave={() => setDay(null)}
      >
        {chart.yTicks.map((t) => (
          <g key={t.value}>
            <line x1={FRAME.left} x2={FRAME.width - FRAME.right} y1={t.y} y2={t.y} stroke="var(--panel-divider)" strokeWidth={1} />
            <text x={FRAME.left - 6} y={t.y + 3} textAnchor="end" fontSize={10} fill="var(--text-muted)">
              {t.value.toLocaleString()}
            </text>
          </g>
        ))}
        {chart.xTicks.map((t) => (
          <text key={t.date} x={t.x} y={plotBottom + 16} textAnchor="middle" fontSize={10} fill="var(--text-muted)">
            {t.date.slice(5)}
          </text>
        ))}
        {dayX !== null && <line x1={dayX} x2={dayX} y1={FRAME.top} y2={plotBottom} stroke="var(--text-muted)" strokeWidth={1} strokeDasharray="2 3" />}
        {chart.series.map((s, i) =>
          !s.shown ? null : (
            <g key={s.bot}>
              <path d={s.path} fill="none" stroke={COLORS[i]} strokeWidth={1.75} strokeLinejoin="round" strokeLinecap="round" />
              {day !== null && <circle cx={s.points[day].x} cy={s.points[day].y} r={3} fill={COLORS[i]} />}
            </g>
          ),
        )}
      </svg>
    </div>
  );
}
