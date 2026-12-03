/** "Unofficial, information only" notice. Must stay visible in the footer of every page. */
export function Disclaimer({ text, lang }: { text: string; lang: string }) {
  return (
    <p lang={lang} role="note" className="text-sm">
      {text}
    </p>
  );
}
