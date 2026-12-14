"use client";

import { useId, useState } from "react";
import { useTranslations } from "next-intl";
import type { FactOut, FactValue } from "@/lib/api/client";
import { formatInr, toAnnual, type IncomePeriod } from "@/lib/income";

/** A value the person entered, or `undefined` while incomplete/invalid. */
export type FieldValue = FactValue | undefined;
type Props = {
  fact: FactOut;
  value: FieldValue;
  onChange: (v: FieldValue, extra?: { factId: string; drop?: string }) => void;
  error?: string | null;
};

const control =
  "min-h-12 w-full rounded-[var(--radius-sm)] border-2 border-input bg-surface px-3 py-2 text-lg text-foreground";

/**
 * The input for one fact, chosen by its type: yes/no, one of, any of, number, money (IncomeInput), age
 * (AgeInput: years or date of birth as three selects).
 */
export function FactField({ fact, value, onChange, error }: Props) {
  const t = useTranslations("Check");
  const id = useId();
  const errId = `${id}-err`;
  const described = error ? errId : undefined;

  let body: React.ReactNode;
  if (fact.type === "boolean") {
    body = (
      <Choices
        name={id}
        options={[
          { value: "true", label: t("yes") },
          { value: "false", label: t("no") },
        ]}
        selected={value === undefined ? [] : [String(value)]}
        onPick={(v) => onChange(v === "true")}
        describedBy={described}
      />
    );
  } else if (fact.type === "enum") {
    body = (
      <Choices
        name={id}
        options={fact.values ?? []}
        selected={typeof value === "string" ? [value] : []}
        onPick={(v) => onChange(v)}
        describedBy={described}
      />
    );
  } else if (fact.type === "enum_set") {
    const current = Array.isArray(value) ? value : [];
    body = (
      <Choices
        name={id}
        multi
        options={fact.values ?? []}
        selected={current}
        onPick={(v) =>
          onChange(current.includes(v) ? current.filter((x) => x !== v) : [...current, v])
        }
        describedBy={described}
      />
    );
  } else if (fact.type === "money_inr") {
    body = <IncomeInput fact={fact} onChange={onChange} describedBy={described} />;
  } else if (fact.fact_id === "age_years") {
    body = <AgeInput onChange={onChange} describedBy={described} />;
  } else {
    body = (
      <input
        id={`${id}-n`}
        type="text"
        inputMode={fact.type === "decimal" ? "decimal" : "numeric"}
        aria-labelledby={`${id}-q`}
        aria-describedby={described}
        aria-invalid={error ? true : undefined}
        defaultValue={typeof value === "number" ? String(value) : ""}
        onChange={(e) => {
          const raw = e.target.value.trim().replace(/,/g, "");
          const ok = fact.type === "decimal" ? /^\d+(\.\d+)?$/.test(raw) : /^\d+$/.test(raw);
          onChange(ok ? Number(raw) : undefined);
        }}
        className={control}
      />
    );
  }

  return (
    <fieldset className="flex flex-col gap-3" aria-describedby={described}>
      <legend id={`${id}-q`} className="mb-2 text-2xl font-bold leading-snug">
        {fact.question}
      </legend>
      {body}
      {error ? (
        <p id={errId} role="alert" className="font-medium text-destructive">
          {error}
        </p>
      ) : null}
    </fieldset>
  );
}

/** Radio or checkbox list with large, labelled targets. */
function Choices({
  name,
  options,
  selected,
  onPick,
  multi = false,
  describedBy,
}: {
  name: string;
  options: { value: string; label: string }[];
  selected: string[];
  onPick: (v: string) => void;
  multi?: boolean;
  describedBy?: string;
}) {
  return (
    <div className="flex flex-col gap-2" aria-describedby={describedBy}>
      {options.map((o) => {
        const on = selected.includes(o.value);
        return (
          <label
            key={o.value}
            className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-[var(--radius-sm)] border-2 px-4 py-2 text-lg ${
              on ? "border-primary bg-primary-soft" : "border-input bg-surface hover:bg-muted"
            }`}
          >
            <input
              type={multi ? "checkbox" : "radio"}
              name={name}
              value={o.value}
              checked={on}
              onChange={() => onPick(o.value)}
              className="size-5 accent-[var(--primary)]"
            />
            {o.label}
          </label>
        );
      })}
    </div>
  );
}

/**
 * Money: amount + per month / per year toggle, a live conversion ("₹10,000 per month = ₹1,20,000 per
 * year") and a confirmation tick before the value counts. Annual facts take the yearly figure.
 */
export function IncomeInput({
  fact,
  onChange,
  describedBy,
}: {
  fact: FactOut;
  onChange: (v: FieldValue) => void;
  describedBy?: string;
}) {
  const t = useTranslations("Check.income");
  const id = useId();
  const monthlyFact = fact.period === "monthly";
  const [raw, setRaw] = useState("");
  const [period, setPeriod] = useState<IncomePeriod>(monthlyFact ? "monthly" : "annual");
  const [confirmed, setConfirmed] = useState(false);

  const annual = toAnnual(raw, period);
  const emit = (r: string, p: IncomePeriod, c: boolean) => {
    const a = toAnnual(r, p);
    if (a === null || !c) return onChange(undefined);
    onChange(monthlyFact ? Math.round(a / 12) : a);
  };

  return (
    <div className="flex flex-col gap-3">
      <div role="radiogroup" aria-label={t("periodLabel")} className="flex flex-wrap gap-2">
        {(["monthly", "annual"] as const).map((p) => (
          <label
            key={p}
            className={`flex min-h-11 cursor-pointer items-center gap-2 rounded-full border-2 px-4 ${
              period === p
                ? "border-primary bg-primary-soft font-semibold"
                : "border-input bg-surface"
            }`}
          >
            <input
              type="radio"
              name={`${id}-p`}
              checked={period === p}
              onChange={() => {
                setPeriod(p);
                setConfirmed(false);
                emit(raw, p, false);
              }}
              className="size-5 accent-[var(--primary)]"
            />
            {t(p)}
          </label>
        ))}
      </div>
      <label htmlFor={`${id}-a`} className="font-medium">
        {t("label")}
      </label>
      <input
        id={`${id}-a`}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        aria-describedby={`${id}-conv ${describedBy ?? ""}`.trim()}
        value={raw}
        onChange={(e) => {
          setRaw(e.target.value);
          setConfirmed(false);
          emit(e.target.value, period, false);
        }}
        className={control}
      />
      <p id={`${id}-conv`} aria-live="polite" className="text-lg font-semibold text-primary">
        {annual === null
          ? " "
          : period === "monthly"
            ? t("conversion", { monthly: formatInr(annual / 12), annual: formatInr(annual) })
            : t("annualOnly", { annual: formatInr(annual) })}
      </p>
      {annual !== null ? (
        <label className="flex min-h-11 cursor-pointer items-center gap-3">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => {
              setConfirmed(e.target.checked);
              emit(raw, period, e.target.checked);
            }}
            className="size-5 accent-[var(--primary)]"
          />
          {t("confirm")}
        </label>
      ) : null}
    </div>
  );
}

/**
 * Age in years, or date of birth as three large selects (no tiny calendar). A date of birth is sent as
 * the `date_of_birth` fact: the engine derives the age from it.
 */
function AgeInput({
  onChange,
  describedBy,
}: {
  onChange: (v: FieldValue, extra?: { factId: string; drop?: string }) => void;
  describedBy?: string;
}) {
  const t = useTranslations("Check");
  const id = useId();
  const [mode, setMode] = useState<"age" | "dob">("age");
  const [dob, setDob] = useState({ d: "", m: "", y: "" });
  const [dobError, setDobError] = useState(false);
  const thisYear = new Date().getFullYear();
  const years = Array.from({ length: 111 }, (_, i) => thisYear - i);

  const emitDob = (next: { d: string; m: string; y: string }) => {
    setDob(next);
    if (!next.d || !next.m || !next.y) return onChange(undefined);
    const iso = isoDate(Number(next.y), Number(next.m), Number(next.d));
    setDobError(iso === null);
    onChange(iso ?? undefined, iso ? { factId: "date_of_birth", drop: "age_years" } : undefined);
  };

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-2">
        {(["age", "dob"] as const).map((m) => (
          <button
            key={m}
            type="button"
            aria-pressed={mode === m}
            onClick={() => {
              setMode(m);
              onChange(undefined);
            }}
            className={`min-h-11 rounded-full border-2 px-4 ${mode === m ? "border-primary bg-primary-soft font-semibold" : "border-input bg-surface"}`}
          >
            {m === "age" ? t("age.useAge") : t("age.useDob")}
          </button>
        ))}
      </div>
      {mode === "age" ? (
        <>
          <label htmlFor={`${id}-age`} className="font-medium">
            {t("age.years")}
          </label>
          <input
            id={`${id}-age`}
            type="text"
            inputMode="numeric"
            aria-describedby={describedBy}
            onChange={(e) => {
              const raw = e.target.value.trim();
              onChange(/^\d{1,3}$/.test(raw) ? Number(raw) : undefined);
            }}
            className={control}
          />
        </>
      ) : (
        <div className="grid grid-cols-3 gap-2">
          {(
            [
              [
                "d",
                t("age.day"),
                Array.from({ length: 31 }, (_, i) => [String(i + 1), String(i + 1)]),
              ],
              [
                "m",
                t("age.month"),
                Array.from({ length: 12 }, (_, i) => [String(i + 1), t(`months.${i + 1}`)]),
              ],
              ["y", t("age.year"), years.map((y) => [String(y), String(y)])],
            ] as const
          ).map(([key, label, opts]) => (
            <label key={key} className="flex flex-col gap-1 font-medium">
              {label}
              <select
                value={dob[key]}
                onChange={(e) => emitDob({ ...dob, [key]: e.target.value })}
                className={control}
              >
                <option value="">–</option>
                {opts.map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </label>
          ))}
          {dobError ? (
            <p role="alert" className="col-span-3 font-medium text-destructive">
              {t("age.invalidDate")}
            </p>
          ) : null}
        </div>
      )}
    </div>
  );
}

/** "YYYY-MM-DD" for a real calendar date not in the future, else null. */
export function isoDate(y: number, m: number, d: number, today: Date = new Date()): string | null {
  const dt = new Date(Date.UTC(y, m - 1, d));
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
  if (dt.getTime() > today.getTime()) return null;
  return `${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}
