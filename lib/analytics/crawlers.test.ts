import { describe, expect, it } from "vitest";
import { crawlerName, pageKind } from "./crawlers";

describe("crawlerName", () => {
  it.each([
    ["Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot", "gptbot"],
    ["Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)", "claudebot"],
    ["Mozilla/5.0 (compatible; Claude-SearchBot/1.0)", "claude-searchbot"],
    ["Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ChatGPT-User/1.0; +https://openai.com/bot)", "chatgpt-user"],
    ["Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "googlebot"],
    ["Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", "bingbot"],
    ["Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)", "perplexitybot"],
    ["Mozilla/5.0 (compatible; SomeNewCrawler/0.1)", "other-bot"],
  ])("%s → %s", (ua, name) => {
    expect(crawlerName(ua)).toBe(name);
  });

  it("is null for a reader's browser or no user agent", () => {
    expect(crawlerName("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15")).toBeNull();
    expect(crawlerName(null)).toBeNull();
  });
});

describe("pageKind", () => {
  it.each([
    ["/", "home"],
    ["/zh", "home"],
    ["/story/openai-cuts-prices-1a2b3c4d", "story"],
    ["/zh/story/openai-cuts-prices-1a2b3c4d", "story"],
    ["/story/openai-cuts-prices-1a2b3c4d.md", "story-md"],
    ["/topics/openai", "topic"],
    ["/daily/2026-12-10", "daily"],
    ["/weekly/2026-W50", "weekly"],
    ["/sitemap.xml", "sitemap"],
    ["/sitemaps/stories-1.xml", "sitemap"],
    ["/news-sitemap.xml", "sitemap"],
    ["/robots.txt", "robots"],
    ["/llms-full.txt", "llms"],
    ["/feed.xml", "feed"],
    ["/mcp", "mcp"],
    ["/zhongwen", "other"],
  ])("%s → %s", (path, kind) => {
    expect(pageKind(path)).toBe(kind);
  });
});
