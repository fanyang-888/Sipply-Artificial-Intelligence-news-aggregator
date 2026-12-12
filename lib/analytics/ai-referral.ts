/**
 * Which AI assistant, if any, sent a reader here: from the page's referrer, or from the
 * utm_source an assistant adds to its links (ChatGPT does; its links often carry no referrer).
 */

export const AI_SOURCES = [
  "chatgpt",
  "perplexity",
  "claude",
  "gemini",
  "copilot",
  "deepseek",
  "kimi",
  "doubao",
  "grok",
  "mistral",
  "meta",
] as const;

export type AiSource = (typeof AI_SOURCES)[number];

// Each assistant's hosts; a host matches itself or any subdomain of it
const HOSTS: Record<AiSource, string[]> = {
  chatgpt: ["chatgpt.com", "chat.openai.com"],
  perplexity: ["perplexity.ai", "perplexity.com"],
  claude: ["claude.ai"],
  gemini: ["gemini.google.com", "bard.google.com"],
  copilot: ["copilot.microsoft.com", "copilot.com"],
  deepseek: ["chat.deepseek.com"],
  kimi: ["kimi.moonshot.cn", "kimi.com"],
  doubao: ["doubao.com"],
  grok: ["grok.com"],
  mistral: ["chat.mistral.ai"],
  meta: ["meta.ai"],
};

function sourceOfHost(host: string): AiSource | null {
  const h = host.toLowerCase().replace(/\.$/, "");
  for (const source of AI_SOURCES) {
    if (HOSTS[source].some((known) => h === known || h.endsWith(`.${known}`))) return source;
  }
  return null;
}

function sourceOfUtm(search: string): AiSource | null {
  const utm = new URLSearchParams(search).get("utm_source")?.trim().toLowerCase();
  if (!utm) return null;
  // "chatgpt.com" is a host; "perplexity" or "claude" is a name
  return sourceOfHost(utm) ?? AI_SOURCES.find((s) => s === utm) ?? null;
}

/** The assistant behind ``referrer`` (document.referrer) or ``search`` (location.search); null for anything else. */
export function aiSourceOf(referrer: string, search: string, ownHost: string): AiSource | null {
  if (referrer) {
    try {
      const host = new URL(referrer).hostname;
      if (host !== ownHost) {
        const source = sourceOfHost(host);
        if (source) return source;
      }
    } catch {
      // not a URL: fall through to utm_source
    }
  }
  return sourceOfUtm(search);
}
