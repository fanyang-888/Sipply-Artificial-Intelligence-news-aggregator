"use client";

import { useEffect, useState } from "react";
import { apiFetchAdmin } from "@/lib/api/client";
import { useI18n } from "@/lib/i18n";
import { CrawlerChart } from "./crawler-chart";

type CrawlerStats = {
  bot: string;
  total: number;
  by_kind: Record<string, number>;
  daily: { date: string; count: number }[];
  last_seen: string | null;
  names?: Record<string, number>;
};

const PERIODS = [7, 30, 90] as const;

// Who runs each crawler and what for; anything not listed is "other"
const WHO: Record<string, { name: string; group: "search" | "ai" | "other" }> = {
  googlebot: { name: "Googlebot", group: "search" },
  bingbot: { name: "Bingbot", group: "search" },
  applebot: { name: "Applebot", group: "search" },
  duckduckbot: { name: "DuckDuckBot", group: "search" },
  yandexbot: { name: "YandexBot", group: "search" },
  baiduspider: { name: "Baiduspider", group: "search" },
  gptbot: { name: "GPTBot (OpenAI, training)", group: "ai" },
  "oai-searchbot": { name: "OAI-SearchBot (ChatGPT search)", group: "ai" },
  "chatgpt-user": { name: "ChatGPT-User (a ChatGPT user's request)", group: "ai" },
  claudebot: { name: "ClaudeBot (Anthropic, training)", group: "ai" },
  "claude-searchbot": { name: "Claude-SearchBot (Claude search)", group: "ai" },
  "claude-user": { name: "Claude-User (a Claude user's request)", group: "ai" },
  perplexitybot: { name: "PerplexityBot", group: "ai" },
  "perplexity-user": { name: "Perplexity-User (a user's request)", group: "ai" },
  amazonbot: { name: "Amazonbot", group: "ai" },
  meta: { name: "Meta (web indexer / external agent / link preview)", group: "ai" },
  bytespider: { name: "Bytespider (ByteDance)", group: "ai" },
  ccbot: { name: "CCBot (Common Crawl)", group: "ai" },
  mistral: { name: "MistralAI-User", group: "ai" },
  "other-bot": { name: "Other bots", group: "other" },
};

const L = {
  en: {
    title: "Crawlers",
    subtitle: (d: number) => `Visits by search engines and AI crawlers · last ${d} days (UTC)`,
    note: "Named from the user agent, which can be faked: estimates. Counting started when this page shipped.",
    loading: "Loading…",
    loadFailed: "Failed to load:",
    none: "No crawler visits recorded yet.",
    groups: { ai: "AI crawlers", search: "Search engines", other: "Other" },
    cols: { bot: "Crawler", total: "Visits", last: "Last seen", trend: "Per day", kinds: "What it read" },
    days: (d: number) => `${d} days`,
    who: "Who:",
    hint: "Click a crawler to see it alone, click more to compare. Move over the chart to read a day.",
    all: "All",
  },
  zh: {
    title: "爬虫访问",
    subtitle: (d: number) => `搜索引擎和 AI 爬虫的访问 · 最近 ${d} 天（UTC）`,
    note: "按浏览器标识判断，标识可以伪造，数字是估计值。从这个页面上线时开始计数。",
    loading: "加载中…",
    loadFailed: "加载失败：",
    none: "还没有记录到爬虫访问。",
    groups: { ai: "AI 爬虫", search: "搜索引擎", other: "其他" },
    cols: { bot: "爬虫", total: "访问", last: "最近一次", trend: "每天", kinds: "读了什么" },
    days: (d: number) => `${d} 天`,
    who: "是谁：",
    hint: "点一个爬虫只看它，再点其他的可以一起比较。鼠标移到图上读某一天的数字。",
    all: "全部",
  },
} as const;

function DailyBars({ daily }: { daily: CrawlerStats["daily"] }) {
  const max = Math.max(...daily.map((d) => d.count), 1);
  return (
    <div className="flex h-6 w-40 items-end gap-px" aria-hidden>
      {daily.map((d) => (
        <div
          key={d.date}
          title={`${d.date}: ${d.count}`}
          className="flex-1 rounded-[1px]"
          style={{
            height: d.count ? `${Math.max((d.count / max) * 100, 8)}%` : "1px",
            background: d.count ? "var(--accent)" : "var(--panel-divider)",
          }}
        />
      ))}
    </div>
  );
}

export function CrawlersClient() {
  const { lang } = useI18n();
  const t = L[lang];
  const [days, setDays] = useState<(typeof PERIODS)[number]>(30);
  const [rows, setRows] = useState<CrawlerStats[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    apiFetchAdmin<CrawlerStats[]>(`/api/admin/crawlers?days=${days}`)
      .then((r) => live && (setRows(r), setError(null)))
      .catch((e) => live && setError((e as Error).message));
    return () => {
      live = false;
    };
  }, [days]);

  const groups = (["ai", "search", "other"] as const)
    .map((g) => ({ g, rows: (rows ?? []).filter((r) => (WHO[r.bot]?.group ?? "other") === g) }))
    .filter((x) => x.rows.length > 0);

  return (
    <div className="max-w-5xl px-8 py-8">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-[2rem] font-light leading-tight text-foreground">{t.title}</h1>
          <p className="mt-0.5 text-sm [color:var(--text-muted)]">{t.subtitle(days)}</p>
          <p className="mt-1 text-xs [color:var(--text-muted)]">{t.note}</p>
        </div>
        <div role="radiogroup" className="flex gap-3 text-sm">
          {PERIODS.map((d) => (
            <button
              key={d}
              type="button"
              role="radio"
              aria-checked={d === days}
              onClick={() => setDays(d)}
              className={`border-b pb-0.5 ${d === days ? "text-foreground [border-color:var(--accent)]" : "border-transparent [color:var(--text-muted)]"}`}
            >
              {t.days(d)}
            </button>
          ))}
        </div>
      </div>

      {error ? (
        <p className="text-sm [color:var(--red)]">
          {t.loadFailed} {error}
        </p>
      ) : rows === null ? (
        <p className="text-sm [color:var(--text-muted)]">{t.loading}</p>
      ) : groups.length === 0 ? (
        <p className="text-sm [color:var(--text-muted)]">{t.none}</p>
      ) : (
        groups.map(({ g, rows: list }) => (
          <section key={g} className="mb-8">
            <h2 className="mb-2 font-mono text-[11px] uppercase tracking-[0.14em] [color:var(--text-muted)]">
              {t.groups[g]}
            </h2>
            {g !== "other" && (
              <CrawlerChart
                hint={t.hint}
                allLabel={t.all}
                rows={list.map((r) => ({ bot: r.bot, daily: r.daily, label: WHO[r.bot]?.name ?? r.bot }))}
              />
            )}
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-xs [color:var(--text-muted)]">
                  <th className="py-2 pr-4 font-normal">{t.cols.bot}</th>
                  <th className="py-2 pr-4 text-right font-normal">{t.cols.total}</th>
                  <th className="py-2 pr-4 font-normal">{t.cols.last}</th>
                  <th className="py-2 pr-4 font-normal">{t.cols.trend}</th>
                  <th className="py-2 font-normal">{t.cols.kinds}</th>
                </tr>
              </thead>
              <tbody>
                {list.map((r) => (
                  <tr key={r.bot} className="border-t [border-color:var(--panel-divider)]">
                    <td className="py-2.5 pr-4 text-foreground">{WHO[r.bot]?.name ?? r.bot}</td>
                    <td className="py-2.5 pr-4 text-right tabular-nums text-foreground">{r.total.toLocaleString()}</td>
                    <td className="py-2.5 pr-4 tabular-nums [color:var(--text-soft)]">{r.last_seen ?? "—"}</td>
                    <td className="py-2.5 pr-4">
                      <DailyBars daily={r.daily} />
                    </td>
                    <td className="py-2.5 text-xs [color:var(--text-soft)]">
                      {Object.entries(r.by_kind)
                        .sort((a, b) => b[1] - a[1])
                        .map(([k, n]) => `${k} ${n}`)
                        .join(" · ")}
                      {r.names && Object.keys(r.names).length > 0 && (
                        <p className="mt-1.5 text-foreground">
                          {t.who}{" "}
                          {Object.entries(r.names)
                            .map(([k, n]) => `${k} ${n}`)
                            .join(" · ")}
                        </p>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        ))
      )}
    </div>
  );
}
