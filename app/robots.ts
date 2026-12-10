import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/seo/site";

// AI search and assistant crawlers are welcome: Sipply wants to be cited.
const AI_CRAWLERS = [
  "GPTBot",
  "OAI-SearchBot",
  "ChatGPT-User",
  "ClaudeBot",
  "Claude-SearchBot",
  "Claude-User",
  "PerplexityBot",
  "Perplexity-User",
  "Google-Extended",
  "Applebot-Extended",
];

const PRIVATE = [
  "/admin",
  "/api/",
  // Next.js's in-app navigation data for a page (?_rsc=…), not a page: in Search Console it was
  // 71% of Googlebot's requests and HTML 11%, while 6,400 pages waited to be crawled. Every page
  // is server-rendered HTML (ADR 11), so a crawler loses nothing.
  "/*?_rsc=",
  "/*&_rsc=",
];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: "*", allow: "/", disallow: PRIVATE },
      // A named group replaces "*" for that bot, so it repeats the disallows
      { userAgent: AI_CRAWLERS, allow: "/", disallow: PRIVATE },
    ],
    // Every story, and a Google News sitemap of the last 48 hours
    sitemap: [`${SITE_URL}/sitemap.xml`, `${SITE_URL}/news-sitemap.xml`],
  };
}
