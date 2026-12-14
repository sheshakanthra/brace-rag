"use client";

import { useEffect, useRef, useState } from "react";
import { useClientValue } from "@/lib/useClient";
import { useTranslations } from "next-intl";
import { Icon } from "./Icon";

/** The browser's speech recognizer, if any (Chrome ships it prefixed). Not in TypeScript's DOM lib. */
type Recognition = {
  lang: string;
  interimResults: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onend: (() => void) | null;
  onerror: (() => void) | null;
  start: () => void;
  stop: () => void;
};
type RecognitionCtor = new () => Recognition;

function recognizer(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: RecognitionCtor;
    webkitSpeechRecognition?: RecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

const SPEECH_LANG: Record<string, string> = { ta: "ta-IN", en: "en-IN" };

/** Mic button (Web Speech API). Renders nothing where unsupported; typing always works. */
export function MicButton({ lang, onText }: { lang: string; onText: (text: string) => void }) {
  const t = useTranslations("Ask");
  const supported = useClientValue(() => recognizer() !== null, false);
  const [listening, setListening] = useState(false);
  const rec = useRef<Recognition | null>(null);

  if (!supported) return null;

  const toggle = () => {
    if (listening) {
      rec.current?.stop();
      return;
    }
    const Ctor = recognizer();
    if (!Ctor) return;
    const r = new Ctor();
    r.lang = SPEECH_LANG[lang] ?? "ta-IN";
    r.interimResults = false;
    r.onresult = (e) =>
      onText(
        Array.from(e.results, (res) => res[0]?.transcript ?? "")
          .join(" ")
          .trim(),
      );
    r.onend = () => setListening(false);
    r.onerror = () => setListening(false);
    rec.current = r;
    setListening(true);
    r.start();
  };

  return (
    <button
      type="button"
      onClick={toggle}
      aria-pressed={listening}
      className="inline-flex min-h-12 items-center gap-2 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-4 font-medium hover:bg-muted"
    >
      <Icon name="mic" />
      {listening ? t("micStop") : t("mic")}
      <span className="sr-only" aria-live="polite">
        {listening ? t("listening") : ""}
      </span>
    </button>
  );
}

/** Plain text for speech: no markdown marks, no [n] markers. */
export function speakable(md: string): string {
  return md
    .replace(/\[\d{1,2}\]/g, "")
    .replace(/[*_`#>]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

/** Read aloud (speechSynthesis). Hidden where unsupported. */
export function ReadAloudButton({ text, lang }: { text: string; lang: string }) {
  const t = useTranslations("Ask");
  const supported = useClientValue(() => "speechSynthesis" in window, false);
  const [speaking, setSpeaking] = useState(false);

  useEffect(
    () => () => {
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    },
    [],
  );
  if (!supported) return null;

  const toggle = () => {
    const synth = window.speechSynthesis;
    if (speaking) {
      synth.cancel();
      setSpeaking(false);
      return;
    }
    const u = new SpeechSynthesisUtterance(speakable(text));
    u.lang = SPEECH_LANG[lang] ?? "ta-IN";
    u.onend = () => setSpeaking(false);
    u.onerror = () => setSpeaking(false);
    setSpeaking(true);
    synth.speak(u);
  };

  return (
    <button
      type="button"
      onClick={toggle}
      aria-pressed={speaking}
      className="inline-flex min-h-11 items-center gap-2 rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 font-medium hover:bg-muted"
    >
      <Icon name="volume" />
      {speaking ? t("stopReading") : t("readAloud")}
    </button>
  );
}
