import type { Metadata } from "next";
import type { ReactNode } from "react";
import { createTranslator } from "next-intl";
import { loadMessages } from "@/i18n/messages";
import { fontVariables } from "@/lib/fonts";
import "../globals.css";

// Root layout for the bilingual chooser at "/". [locale] has its own root layout.
export async function generateMetadata(): Promise<Metadata> {
  const [ta, en] = await Promise.all([loadMessages("ta"), loadMessages("en")]);
  const tTa = createTranslator({ locale: "ta", messages: ta, namespace: "Meta" });
  const tEn = createTranslator({ locale: "en", messages: en, namespace: "Meta" });
  return {
    title: `${tTa("appName")} · ${tEn("appName")}`,
    description: tEn("description"),
  };
}

export default function ChooserLayout({ children }: { children: ReactNode }) {
  // The page mixes both languages; each block sets its own lang. Tamil is the primary audience.
  return (
    <html lang="ta" className={fontVariables}>
      <body className="min-h-dvh">{children}</body>
    </html>
  );
}
