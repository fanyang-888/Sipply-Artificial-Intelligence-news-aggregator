"use client";

import { useI18n } from "@/lib/i18n";
import { ROLES, roleLabel, usePreferredRole, type Role } from "@/lib/preferred-role";

/**
 * "Read as: All · PM · Dev · Student": re-ranks today's stories and switches each "why it matters".
 * `roles` limits the choices to the readers a story has a line for; a saved role it lacks reads as All.
 */
export function RoleSwitch({ className = "", roles = ROLES }: { className?: string; roles?: readonly Role[] }) {
  const { t, lang } = useI18n();
  const [preferred, setRole] = usePreferredRole();
  const role = preferred && roles.includes(preferred) ? preferred : null;
  return (
    <div role="radiogroup" aria-label={t.home.readAs} className={`flex flex-wrap items-center gap-x-3 gap-y-1 text-[12.5px] ${className}`.trim()}>
      <span className="font-mono text-[11px] uppercase tracking-[0.14em] [color:var(--text-muted)]">{t.home.readAs}</span>
      {[null, ...roles].map((r) => (
        <button
          key={r ?? "all"}
          type="button"
          role="radio"
          aria-checked={role === r}
          onClick={() => setRole(r)}
          className={[
            "border-b pb-0.5 transition-colors",
            role === r
              ? "text-foreground [border-color:var(--accent)]"
              : "border-transparent [color:var(--text-muted)] hover:text-foreground",
          ].join(" ")}
        >
          {r ? roleLabel(r, lang, true) : t.home.allReaders}
        </button>
      ))}
    </div>
  );
}
