import { describe, expect, it } from "vitest";
import { aiSourceOf } from "./ai-referral";

const OWN = "www.sipply.dev";

describe("aiSourceOf", () => {
  it.each([
    ["https://chatgpt.com/", "chatgpt"],
    ["https://chat.openai.com/c/123", "chatgpt"],
    ["https://www.perplexity.ai/search/abc", "perplexity"],
    ["https://claude.ai/chat/1", "claude"],
    ["https://gemini.google.com/app", "gemini"],
    ["https://copilot.microsoft.com/", "copilot"],
    ["https://chat.deepseek.com/a/chat/s/1", "deepseek"],
    ["https://kimi.moonshot.cn/chat/1", "kimi"],
    ["https://www.doubao.com/chat/", "doubao"],
    ["https://grok.com/chat/1", "grok"],
  ])("names the assistant a reader came from (%s)", (referrer, source) => {
    expect(aiSourceOf(referrer, "", OWN)).toBe(source);
  });

  it("reads the utm_source an assistant adds when the browser sends no referrer", () => {
    expect(aiSourceOf("", "?utm_source=chatgpt.com", OWN)).toBe("chatgpt");
    expect(aiSourceOf("", "?ref=x&utm_source=Perplexity", OWN)).toBe("perplexity");
  });

  it("ignores search engines, other sites, our own pages and nothing at all", () => {
    expect(aiSourceOf("https://www.google.com/", "", OWN)).toBeNull();
    expect(aiSourceOf("https://news.ycombinator.com/item?id=1", "", OWN)).toBeNull();
    expect(aiSourceOf("https://www.sipply.dev/archive", "", OWN)).toBeNull();
    expect(aiSourceOf("", "", OWN)).toBeNull();
    expect(aiSourceOf("not a url", "?utm_source=newsletter", OWN)).toBeNull();
  });

  it("does not mistake a look-alike host for an assistant", () => {
    expect(aiSourceOf("https://notclaude.ai/", "", OWN)).toBeNull();
    expect(aiSourceOf("https://chatgpt.com.evil.example/", "", OWN)).toBeNull();
  });
});
