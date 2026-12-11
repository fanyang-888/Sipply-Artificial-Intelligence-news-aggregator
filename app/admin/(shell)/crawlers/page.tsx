import type { Metadata } from "next";
import { CrawlersClient } from "./crawlers-client";

export const metadata: Metadata = { title: "Crawlers · Admin" };

export default function CrawlersPage() {
  return <CrawlersClient />;
}
