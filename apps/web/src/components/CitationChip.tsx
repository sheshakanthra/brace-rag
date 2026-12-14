import type { ReactNode } from "react";

/** A `[n]` chip that opens the SourceDrawer. 44 px tall hit area, visible label. */
export function CitationChip({
  n,
  label,
  onOpen,
}: {
  n: number;
  label: string;
  onOpen: (n: number) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onOpen(n)}
      aria-label={label}
      className="mx-0.5 inline-flex min-h-11 min-w-11 items-center justify-center rounded-[var(--radius-sm)] align-middle text-sm font-bold text-primary underline decoration-2 underline-offset-2 hover:bg-primary-soft"
    >
      [{n}]
    </button>
  );
}

/** Split engine text such as "Age 64 meets: 60 or more [1]" into text and chips for known `[n]`. */
export function withCitations(
  text: string,
  known: (n: number) => boolean,
  chip: (n: number, key: string) => ReactNode,
): ReactNode[] {
  const out: ReactNode[] = [];
  let last = 0;
  for (const m of text.matchAll(/\[(\d{1,2})\]/g)) {
    const n = Number(m[1]);
    if (!known(n)) continue;
    const at = m.index ?? 0;
    if (at > last) out.push(text.slice(last, at));
    out.push(chip(n, `c${at}`));
    last = at + m[0].length;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}
