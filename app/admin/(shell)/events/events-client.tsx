"use client";

import { useEffect, useState } from "react";
import { apiFetchAdmin } from "@/lib/api/client";
import { useI18n } from "@/lib/i18n";

type EventStats = {
  type: string;
  top_entities: { entity_id: string; count: number; title?: string; slug?: string }[];
  daily_totals: { date: string; count: number }[];
};

type ProductMetrics = {
  weekly_engaged_readers: number;
  returning_readers: number;
  single_read_devices: number;
  single_read_agents?: { user_agent: string; devices: number }[];
  total_read_events_7d: number;
  daily_active: { date: string; devices: number }[];
};

const L = {
  en: {
    title: "Events",
    subtitle: "Click-tracking + engagement · last 7 days",
    loading: "Loading…",
    loadFailed: "Failed to load:",
    noData: "No data yet",
    noEvents: "No event data returned.",
    times: "times",
    top3: "Most viewed",
    nsmTitle: "North Star — Weekly Engaged Readers",
    nsmSubtitle: "Devices that read 2+ stories or came back on another day · last 7 days",
    singleRead: "One read only (mostly automated)",
    agentsTitle: "What the one-read devices are (browser user agents, since 2026-12-12)",
    devices: "devices",
    wer: "Engaged readers",
    returning: "Returning (2+ days)",
    totalReads: "Story reads",
    types: { cluster_viewed: "Story views", ai_referral: "Visits sent by AI assistants" } as Record<string, string>,
  },
  zh: {
    title: "事件统计",
    subtitle: "点击追踪 + 互动数据 · 最近 7 天",
    loading: "加载中…",
    loadFailed: "加载失败：",
    noData: "暂无数据",
    noEvents: "暂无事件数据。",
    times: "次",
    top3: "浏览最多",
    nsmTitle: "北极星 — 周活跃读者",
    nsmSubtitle: "读了 2 篇以上，或隔天又来的设备 · 最近 7 天",
    singleRead: "只读过一次（多半是程序）",
    agentsTitle: "只读一次的设备是什么（浏览器标识，2026-12-12 起记录）",
    devices: "台",
    wer: "活跃读者",
    returning: "回访 (2+ 天)",
    totalReads: "阅读次数",
    types: { cluster_viewed: "故事浏览", ai_referral: "AI 助手带来的访问" } as Record<string, string>,
  },
} as const;

function formatTypeName(type: string): string {
  return type
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

function MiniBarChart({ daily }: { daily: { date: string; count: number }[] }) {
  // daily_totals: newest first — we want newest on left, so use as-is
  const bars = daily.slice(0, 7);
  const maxCount = Math.max(...bars.map((d) => d.count), 1);
  const hasData = bars.some((d) => d.count > 0);

  return (
    <div className="flex items-end gap-1" style={{ height: 40 }}>
      {bars.map((d, i) => {
        const heightPct = hasData ? Math.max((d.count / maxCount) * 100, d.count > 0 ? 4 : 0) : 0;
        return (
          <div
            key={i}
            className="group relative flex-1 rounded-sm"
            style={{ height: "100%", display: "flex", alignItems: "flex-end" }}
            title={`${d.date}: ${d.count}`}
          >
            <div
              className="w-full rounded-sm transition-all"
              style={{
                height: `${heightPct}%`,
                minHeight: d.count > 0 ? 2 : 0,
                background: heightPct > 0 ? "var(--accent)" : "var(--panel-divider)",
                opacity: heightPct > 0 ? 0.85 : 1,
              }}
            />
          </div>
        );
      })}
    </div>
  );
}

function EventCard({ stat, t }: { stat: EventStats; t: typeof L[keyof typeof L] }) {
  const top3 = stat.top_entities.slice(0, 10);
  const allZero = stat.daily_totals.every((d) => d.count === 0) && top3.every((e) => e.count === 0);

  return (
    <div className="sp-glass p-5">
      <p className="text-sm font-medium text-foreground">{t.types[stat.type] ?? formatTypeName(stat.type)}</p>

      {allZero ? (
        <p className="mt-3 text-xs [color:var(--text-muted)]">{t.noData}</p>
      ) : (
        <>
          {/* 7-day bar chart */}
          <div className="mt-3">
            <MiniBarChart daily={stat.daily_totals} />
            <div className="mt-1 flex justify-between">
              {stat.daily_totals.slice(0, 7).map((d, i) => (
                <span key={i} className="flex-1 text-center text-[9px] [color:var(--text-muted)] leading-none">
                  {d.date.slice(5)} {/* MM-DD */}
                </span>
              ))}
            </div>
          </div>

          {/* Top 3 entities */}
          {top3.length > 0 && (
            <div className="mt-4">
              <p className="mb-1.5 text-[10px] font-medium uppercase tracking-wider [color:var(--text-muted)]">
                {t.top3}
              </p>
              <div className="space-y-1">
                {top3.map((e) => (
                  <div key={e.entity_id} className="flex items-center justify-between gap-2">
                    {e.title ? (
                      <a
                        href={`/story/${e.slug ?? e.entity_id}`}
                        target="_blank"
                        rel="noreferrer"
                        title={e.title}
                        className="truncate text-xs [color:var(--text-soft)] hover:text-foreground hover:underline"
                      >
                        {e.title}
                      </a>
                    ) : (
                      <span className="truncate font-mono text-xs [color:var(--text-soft)]">
                        {e.entity_id.length > 12 ? `${e.entity_id.slice(0, 12)}…` : e.entity_id}
                      </span>
                    )}
                    <span className="shrink-0 text-xs [color:var(--text-muted)]">
                      {e.count} {t.times}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function MetricsPanel({ m, t }: { m: ProductMetrics; t: typeof L[keyof typeof L] }) {
  const stats = [
    { value: m.weekly_engaged_readers, label: t.wer },
    { value: m.returning_readers, label: t.returning },
    { value: m.total_read_events_7d, label: t.totalReads },
    { value: m.single_read_devices, label: t.singleRead },
  ];
  return (
    <div className="mb-8 sp-glass p-5">
      <p className="text-sm font-medium text-foreground">{t.nsmTitle}</p>
      <p className="mt-0.5 text-[11px] [color:var(--text-muted)]">{t.nsmSubtitle}</p>
      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label}>
            <p
              className="font-display text-3xl font-light text-foreground"
            >
              {s.value}
            </p>
            <p className="mt-1 text-[11px] [color:var(--text-muted)]">{s.label}</p>
          </div>
        ))}
      </div>
      {m.single_read_agents && m.single_read_agents.length > 0 && (
        <div className="mt-5 border-t pt-4 [border-color:var(--panel-divider)]">
          <p className="mb-2 text-[11px] [color:var(--text-muted)]">{t.agentsTitle}</p>
          <ul className="space-y-1">
            {m.single_read_agents.map((a) => (
              <li key={a.user_agent} className="flex justify-between gap-4 text-xs">
                <span className="break-all font-mono [color:var(--text-soft)]">{a.user_agent}</span>
                <span className="shrink-0 tabular-nums [color:var(--text-muted)]">
                  {a.devices} {t.devices}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function EventsClient() {
  const { lang } = useI18n();
  const t = L[lang];

  const [events, setEvents] = useState<EventStats[]>([]);
  const [metrics, setMetrics] = useState<ProductMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetchAdmin<EventStats[]>("/api/admin/events"),
      apiFetchAdmin<ProductMetrics>("/api/admin/metrics").catch(() => null),
    ])
      .then(([ev, m]) => {
        setEvents(ev);
        setMetrics(m);
      })
      .catch((e) => setError((e as Error).message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="px-8 py-8 max-w-4xl">
      <div className="mb-6">
        <h1
          className="font-display text-[2rem] font-light leading-tight text-foreground"
        >
          {t.title}
        </h1>
        <p className="mt-0.5 text-sm [color:var(--text-muted)]">{t.subtitle}</p>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-40 animate-pulse rounded-xl [background:var(--panel-fill-2)]" />
          ))}
        </div>
      ) : error ? (
        <p className="text-sm [color:var(--red)]">
          {t.loadFailed} {error}
        </p>
      ) : (
        <>
          {metrics ? <MetricsPanel m={metrics} t={t} /> : null}
          {events.length === 0 ? (
            <p className="text-sm [color:var(--text-muted)]">{t.noEvents}</p>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {events.map((stat) => (
                <EventCard key={stat.type} stat={stat} t={t} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
