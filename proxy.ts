import { NextResponse } from "next/server";
import type { NextFetchEvent, NextRequest } from "next/server";
import { crawlerName, otherCrawlerLabel, pageKind } from "@/lib/analytics/crawlers";

const SESSION_COOKIE = "admin_session";

/**
 * - /admin/*: a light guard; real HMAC validation + JWT auth happen in admin-proxy and FastAPI.
 * - Pages: English lives at the root and is served from app/[lang] with lang "en" (a rewrite,
 *   the address stays); Chinese lives under /zh. /en/… redirects to the address without it,
 *   so every page has one URL per language.
 */
export function proxy(request: NextRequest, event: NextFetchEvent) {
  const { pathname } = request.nextUrl;

  countCrawler(request, event);
  // Files the matcher lets in only so crawler visits to them are counted: served as they are
  if (pathname === "/mcp" || /\.[A-Za-z0-9]+$/.test(pathname)) return NextResponse.next();

  if (pathname.startsWith("/admin")) {
    // Skip the login page to avoid a redirect loop
    if (pathname.startsWith("/admin/login")) return NextResponse.next();
    if (!request.cookies.get(SESSION_COOKIE)?.value) {
      const loginUrl = new URL("/admin/login", request.url);
      loginUrl.searchParams.set("from", pathname);
      return NextResponse.redirect(loginUrl);
    }
    return NextResponse.next();
  }

  if (pathname === "/en" || pathname.startsWith("/en/")) {
    const url = request.nextUrl.clone();
    url.pathname = pathname.slice(3) || "/";
    return NextResponse.redirect(url, 308);
  }
  if (pathname === "/zh" || pathname.startsWith("/zh/")) return NextResponse.next();

  const url = request.nextUrl.clone();
  url.pathname = `/en${pathname === "/" ? "" : pathname}`;
  return NextResponse.rewrite(url);
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

/** Count a crawler's visit after the response is sent; never delays or fails the page. */
function countCrawler(request: NextRequest, event: NextFetchEvent) {
  const ua = request.headers.get("user-agent");
  const bot = crawlerName(ua);
  const { pathname } = request.nextUrl;
  // Pages are fetched; the MCP endpoint is called with POST
  if (!bot || (!["GET", "HEAD"].includes(request.method) && pathname !== "/mcp")) return;
  event.waitUntil(
    fetch(`${API_BASE}/api/crawler-hits`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        bot,
        kind: pageKind(pathname),
        ...(bot === "other-bot" && { label: otherCrawlerLabel(ua) }),
      }),
      signal: AbortSignal.timeout(3000),
    }).catch(() => undefined),
  );
}

export const config = {
  // Pages, not: Next's own files, the API routes, the old /cluster/<id> redirect handler, the MCP
  // endpoint (proxied to the API in next.config.ts), and files with an extension (feed.xml,
  // llms.txt, sitemap.xml, robots.txt, icons, the IndexNow key)
  matcher: [
    "/((?!_next/|_vercel/|api/|cluster/|mcp$|.*\\.[A-Za-z0-9]+$).*)",
    // Let in what crawlers read besides pages, only to count their visits
    "/robots.txt",
    "/sitemap.xml",
    "/news-sitemap.xml",
    "/sitemaps/:file*",
    "/llms.txt",
    "/llms-full.txt",
    "/feed.xml",
    "/mcp",
    "/story/:file",
  ],
};
