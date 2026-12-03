import type { AppLocale } from "./routing";

export type Messages = typeof import("../../messages/en.json");

/** Load the message catalogue for a locale (bundled at build time). */
export async function loadMessages(locale: AppLocale): Promise<Messages> {
  const mod = (await import(`../../messages/${locale}.json`)) as { default: Messages };
  return mod.default;
}
