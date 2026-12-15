/**
 * Which crawler, if any, is asking for a page, and what kind of page it is. proxy.ts counts
 * these (POST /api/crawler-hits) so the admin can see whether search engines and AI
 * crawlers come, how often and for what. A user agent can be faked: the counts are estimates.
 *
 * The names and kinds must match CRAWLERS and PAGE_KINDS in backend/app/api/routes/crawlers.py;
 * the API drops anything else.
 */

// First match wins: the specific AI agents before the generic "bot" catch-all
const CRAWLERS: [name: string, pattern: RegExp][] = [
  ["googlebot", /Googlebot|Google-InspectionTool|GoogleOther/i],
  ["bingbot", /bingbot|BingPreview/i],
  ["gptbot", /GPTBot/i],
  ["oai-searchbot", /OAI-SearchBot/i],
  ["chatgpt-user", /ChatGPT-User/i],
  ["claudebot", /ClaudeBot/i],
  ["claude-searchbot", /Claude-SearchBot/i],
  ["claude-user", /Claude-User/i],
  ["perplexitybot", /PerplexityBot/i],
  ["perplexity-user", /Perplexity-User/i],
  ["applebot", /Applebot/i],
  ["amazonbot", /Amazonbot/i],
  ["meta", /meta-(?:externalagent|externalfetcher|webindexer)|facebookexternalhit/i],
  ["bytespider", /Bytespider/i],
  ["ccbot", /CCBot/i],
  ["duckduckbot", /DuckDuckBot|DuckAssistBot/i],
  ["yandexbot", /YandexBot/i],
  ["baiduspider", /Baiduspider/i],
  ["mistral", /MistralAI-User/i],
  ["other-bot", /bot\b|bot\/|crawl|spider|slurp/i],
];

export const CRAWLER_NAMES = CRAWLERS.map(([name]) => name);

export function crawlerName(userAgent: string | null | undefined): string | null {
  if (!userAgent) return null;
  for (const [name, pattern] of CRAWLERS) if (pattern.test(userAgent)) return name;
  return null;
}

/**
 * For a crawler not in the list: the name it gives itself ("SemrushBot", "AhrefsBot"),
 * lowercased, so the admin can see who the "other bots" are. Null if none can be read.
 */
export function otherCrawlerLabel(userAgent: string | null | undefined): string | null {
  const m = userAgent?.match(/([A-Za-z][\w.-]{0,30}?(?:bot|crawler|spider|slurp))(?=[\/;\s)+,]|$)/i);
  return m ? m[1].toLowerCase().slice(0, 40) : null;
}

export const PAGE_KINDS = [
  "home", "story", "story-md", "topic", "daily", "weekly", "archive", "radar", "about",
  "sitemap", "robots", "llms", "feed", "mcp", "other",
] as const;

export type PageKind = (typeof PAGE_KINDS)[number];

export function pageKind(pathname: string): PageKind {
  const path = pathname.replace(/^\/(zh|en)(?=\/|$)/, "") || "/";
  if (path === "/") return "home";
  if (/^\/story\/[^/]+\.md$/.test(path)) return "story-md";
  if (path.startsWith("/story/")) return "story";
  if (path.startsWith("/topics")) return "topic";
  if (path.startsWith("/daily")) return "daily";
  if (path.startsWith("/weekly")) return "weekly";
  if (path.startsWith("/archive")) return "archive";
  if (path.startsWith("/radar")) return "radar";
  if (path.startsWith("/about")) return "about";
  if (/sitemap.*\.xml$/.test(path) || path.startsWith("/sitemaps/")) return "sitemap";
  if (path === "/robots.txt") return "robots";
  if (path.startsWith("/llms")) return "llms";
  if (path === "/feed.xml") return "feed";
  if (path === "/mcp") return "mcp";
  return "other";
}
