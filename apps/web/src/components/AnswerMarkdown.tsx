"use client";

import ReactMarkdown from "react-markdown";
import rehypeSanitize from "rehype-sanitize";
import { CitationChip } from "./CitationChip";

/** Turn `[n]` markers into links `#cite-n` that the renderer swaps for CitationChips. */
export function linkCitations(md: string, known: (n: number) => boolean): string {
  return md.replace(/\[(\d{1,2})\](?!\()/g, (m, d: string) =>
    known(Number(d)) ? `[\\[${d}\\]](#cite-${d})` : m,
  );
}

/**
 * The answer as sanitized markdown (no raw HTML: react-markdown ignores it and rehype-sanitize strips
 * anything else). `[n]` become chips that open the SourceDrawer.
 */
export function AnswerMarkdown({
  md,
  known,
  chipLabel,
  onCite,
}: {
  md: string;
  known: (n: number) => boolean;
  chipLabel: (n: number) => string;
  onCite: (n: number) => void;
}) {
  return (
    <div className="flex flex-col gap-3 text-lg [&_li]:ml-6 [&_ol]:list-decimal [&_ul]:list-disc">
      <ReactMarkdown
        rehypePlugins={[rehypeSanitize]}
        components={{
          a: ({ href, children }) => {
            const m = /^#cite-(\d+)$/.exec(href ?? "");
            if (m) {
              const n = Number(m[1]);
              return <CitationChip n={n} label={chipLabel(n)} onOpen={onCite} />;
            }
            return (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                className="text-primary underline"
              >
                {children}
              </a>
            );
          },
        }}
      >
        {linkCitations(md, known)}
      </ReactMarkdown>
    </div>
  );
}
