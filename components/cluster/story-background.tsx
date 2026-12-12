"use client";

import Link from "@/components/shared/link";
import { SectionTitle } from "@/components/shared/section-title";
import { useI18n } from "@/lib/i18n";
import { pickLocalized } from "@/lib/utils/localized-string";
import { storyPath } from "@/lib/seo/site";
import type { Cluster } from "@/types/cluster";

const DATE: Record<"en" | "zh", Intl.DateTimeFormat> = {
  en: new Intl.DateTimeFormat("en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }),
  zh: new Intl.DateTimeFormat("zh-CN", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" }),
};

/**
 * Background: Sipply's earlier stories on the same company, oldest first, ending at this
 * one. A timeline only Sipply has, so a page with one source still adds something to it.
 */
export function StoryBackground({ cluster }: { cluster: Cluster }) {
  const { t, lang } = useI18n();
  const items = cluster.background ?? [];
  if (items.length === 0) return null;
  const topics = [...new Set(items.map((b) => b.topic.name))].join(" · ");

  return (
    <section aria-labelledby="story-background">
      <SectionTitle id="story-background">{t.cluster.background}</SectionTitle>
      <p className="mb-4 text-[14px] [color:var(--text-muted)]">{t.cluster.backgroundNote(topics)}</p>
      <ol className="space-y-3 border-l [border-color:var(--border)] pl-5">
        {items.map((b) => (
          <li key={b.slug} className="text-[16px] leading-snug">
            {b.date ? (
              <time dateTime={b.date} className="mr-3 font-mono text-[13px] [color:var(--text-muted)]">
                {DATE[lang].format(new Date(b.date))}
              </time>
            ) : null}
            <Link href={storyPath({ id: b.slug, slug: b.slug })} className="text-foreground hover:[color:var(--accent)]">
              {pickLocalized(b.title, lang)}
            </Link>
          </li>
        ))}
        <li className="text-[16px] leading-snug">
          <span className="mr-3 font-mono text-[13px] [color:var(--text-muted)]">{t.cluster.thisStory}</span>
          <span className="[color:var(--text-muted)]">{pickLocalized(cluster.title, lang)}</span>
        </li>
      </ol>
    </section>
  );
}
