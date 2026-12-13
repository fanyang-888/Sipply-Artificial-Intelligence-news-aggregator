"use client";

import { BilingualAssistBody } from "@/components/shared/bilingual-assist-text";
import { SectionTitle } from "@/components/shared/section-title";
import { useI18n } from "@/lib/i18n";
import { hasText } from "@/lib/utils/localized-string";
import type { LocalizedString } from "@/types/localized";

/**
 * Where the story's sources say different things (a number, a date, a claim).
 * Only stories with two or more sources can have one; with nothing to show
 * there is no section, so a story whose sources agree reads as before.
 */
export function SourceDifferences({ value }: { value?: LocalizedString }) {
  const { t, lang } = useI18n();
  if (!value || !hasText(value)) return null;
  return (
    <section aria-labelledby="story-differ">
      <SectionTitle id="story-differ">{t.cluster.sourcesDiffer}</SectionTitle>
      <BilingualAssistBody
        value={value}
        lang={lang}
        className="space-y-2 text-[15px] leading-relaxed [color:var(--text-soft)]"
      />
    </section>
  );
}
