import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ClusterStoryFooter } from "./cluster-story-footer";
import { I18nProvider, type Lang } from "@/lib/i18n";

const footer = (lang: Lang, story: { firstSeenAt: string; lastSeenAt: string }) =>
  renderToString(
    <I18nProvider lang={lang}>
      <ClusterStoryFooter story={story} next={undefined} inDigest={false} />
    </I18nProvider>,
  );

describe("story footer", () => {
  it("links the story to the page of the UTC day it first appeared", () => {
    // the day pages group by first appearance in UTC: 23:30 in New York is already the next day
    const story = { firstSeenAt: "2026-10-18T23:30:00-04:00", lastSeenAt: "2026-10-21T08:00:00Z" };
    expect(footer("en", story)).toContain('href="/daily/2026-10-19"');
    expect(footer("en", story)).toContain("All AI news from October 19, 2026");
    expect(footer("zh", story)).toContain('href="/zh/daily/2026-10-19"');
    expect(footer("zh", story)).toContain("2026年10月19日的全部 AI 新闻");
  });

  it("uses the last appearance when the first is missing, and links no day without either", () => {
    expect(footer("en", { firstSeenAt: "", lastSeenAt: "2026-10-21T08:00:00Z" })).toContain('href="/daily/2026-10-21"');
    expect(footer("en", { firstSeenAt: "", lastSeenAt: "" })).not.toContain('href="/daily/');
  });
});
