import { Icon } from "./Icon";

/** "Unofficial, information only" notice. Must stay visible in the footer of every page. */
export function Disclaimer({ text, lang }: { text: string; lang: string }) {
  return (
    <p lang={lang} role="note" className="flex items-start gap-2 text-sm font-medium">
      <Icon name="info" size={18} className="mt-0.5" />
      <span>{text}</span>
    </p>
  );
}
