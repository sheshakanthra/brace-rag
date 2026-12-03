import { createTranslator } from "next-intl";
import { Disclaimer } from "@/components/Disclaimer";
import { LanguageChooser, type ChooserOption } from "@/components/LanguageChooser";
import { loadMessages } from "@/i18n/messages";
import { locales } from "@/i18n/routing";

export default async function ChooserPage() {
  const catalogues = await Promise.all(
    locales.map(async (locale) => ({ locale, messages: await loadMessages(locale) })),
  );
  const options: ChooserOption[] = catalogues.map(({ locale, messages }) => {
    const t = createTranslator({ locale, messages });
    return {
      locale,
      label: t("Common.languageName"),
      heading: t("Chooser.heading"),
      tagline: t("Chooser.tagline"),
    };
  });

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-8 p-6">
      <h1 className="text-3xl font-bold">
        {catalogues.map(({ locale, messages }, i) => (
          <span key={locale} lang={locale}>
            {i > 0 ? " · " : ""}
            {messages.Meta.appName}
          </span>
        ))}
      </h1>
      <LanguageChooser options={options} />
      <footer className="flex flex-col gap-1 border-t pt-4">
        {catalogues.map(({ locale, messages }) => (
          <Disclaimer key={locale} lang={locale} text={messages.Common.disclaimer} />
        ))}
      </footer>
    </main>
  );
}
