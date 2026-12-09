"use client";

import { useEffect } from "react";
import { aiSourceOf } from "@/lib/analytics/ai-referral";
import { trackEvent } from "@/lib/api/track";

const SENT_KEY = "sipply-ai-referral";

/**
 * Counts a visit an AI assistant sent here (ChatGPT, Perplexity, Claude…), once per tab:
 * a reload keeps the same referrer and must not count again. Renders nothing.
 */
export function AiReferralTracker() {
  useEffect(() => {
    const source = aiSourceOf(document.referrer, location.search, location.hostname);
    if (!source) return;
    try {
      if (sessionStorage.getItem(SENT_KEY) === source) return;
      sessionStorage.setItem(SENT_KEY, source);
    } catch {
      // storage blocked: count it anyway
    }
    trackEvent("ai_referral", source);
  }, []);
  return null;
}
