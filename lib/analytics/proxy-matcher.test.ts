import { unstable_doesMiddlewareMatch } from "next/experimental/testing/server";
import { describe, expect, it } from "vitest";
import { config } from "../../proxy";

const runs = (url: string) => unstable_doesMiddlewareMatch({ config, url });

describe("proxy matcher", () => {
  it("runs for pages and for the files crawlers read, so their visits are counted", () => {
    for (const url of ["/", "/zh/story/a-1a2b3c4d", "/story/a-1a2b3c4d.md", "/robots.txt", "/sitemap.xml",
      "/sitemaps/stories-1.xml", "/llms.txt", "/llms-full.txt", "/feed.xml", "/mcp"]) {
      expect(runs(url), url).toBe(true);
    }
  });

  it("skips Next's own files, the API and other static files", () => {
    for (const url of ["/_next/static/chunks/a.js", "/api/revalidate", "/icon.png", "/logo.png"]) {
      expect(runs(url), url).toBe(false);
    }
  });
});
