"use client";

import Link from "@/components/shared/link";
import { useI18n } from "@/lib/i18n";
import { pickLocalized } from "@/lib/utils/localized-string";
import { uiButtonSecondary, uiMicroLabel, uiTextLinkPrimary } from "@/lib/ui/classes";
import type { Cluster } from "@/types/cluster";
import { storyPath } from "@/lib/seo/site";
import { formatDay, utcDayKey } from "@/lib/utils/days";

type ClusterStoryFooterProps = {
  /** This story: its first day gets a link to that day's page. */
  story: Pick<Cluster, "firstSeenAt" | "lastSeenAt">;
  /** The story after this one in today's digest. */
  next: Cluster | undefined;
  /** False when this story isn't in today's digest (an older story, or a shared link). */
  inDigest: boolean;
};

/**
 * The way onward: the next story in today's order as one card; "all caught
 * up" only when this really was today's last story; otherwise today's stories.
 */
export function ClusterStoryFooter({ story, next, inDigest }: ClusterStoryFooterProps) {
  const { t, lang } = useI18n();
  // The day pages group stories by the UTC day they first appeared
  const seen = story.firstSeenAt || story.lastSeenAt;
  const day = seen ? utcDayKey(new Date(seen)) : null;

  return (
    <footer className="border-t pt-10 [border-color:var(--panel-divider)]">
      {next ? (
        <Link href={storyPath(next)} className="sp-glass group block p-6 no-underline sm:p-8">
          <span className={uiMicroLabel}>{t.cluster.nextStory}</span>
          <span className="mt-3 block font-display text-[clamp(1.4rem,2.4vw,1.9rem)] leading-tight text-foreground transition-colors group-hover:[color:var(--accent)] [text-wrap:balance]">
            {pickLocalized(next.title, lang)} <span aria-hidden>→</span>
          </span>
        </Link>
      ) : inDigest ? (
        <p className="text-[15px] [color:var(--text-soft)]">
          {t.cluster.allCaughtUpToday}{" "}
          <Link href="/archive" className={uiTextLinkPrimary}>
            {t.cluster.caughtUpViewArchive} <span aria-hidden>→</span>
          </Link>
        </p>
      ) : (
        <Link href="/#today" className="sp-glass group block p-6 no-underline sm:p-8">
          <span className={uiMicroLabel}>{t.cluster.moreToday}</span>
          <span className="mt-3 block font-display text-[clamp(1.3rem,2.2vw,1.7rem)] leading-tight text-foreground transition-colors group-hover:[color:var(--accent)]">
            {t.home.todayTitle} {t.home.todaySubtitle} <span aria-hidden>→</span>
          </span>
        </Link>
      )}
      <div className="mt-6 flex flex-wrap items-center gap-x-6 gap-y-3">
        <Link href="/" className={uiButtonSecondary}>
          <span aria-hidden>←</span> {t.cluster.backToDigest}
        </Link>
        {day ? (
          // No prefetch: it would fetch the day page on every story read (CDN requests)
          <Link href={`/daily/${day}`} prefetch={false} className={uiTextLinkPrimary}>
            {t.cluster.allFromDay(formatDay(day, lang, { weekday: false }))} <span aria-hidden>→</span>
          </Link>
        ) : null}
      </div>
    </footer>
  );
}
