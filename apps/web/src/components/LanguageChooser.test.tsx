import { render, screen } from "@testing-library/react";
import { createTranslator } from "next-intl";
import en from "../../messages/en.json";
import ta from "../../messages/ta.json";
import { LanguageChooser, type ChooserOption } from "./LanguageChooser";

function optionsFromMessages(): ChooserOption[] {
  return (
    [
      ["ta", ta],
      ["en", en],
    ] as const
  ).map(([locale, messages]) => {
    const t = createTranslator({ locale, messages });
    return {
      locale,
      label: t("Common.languageName"),
      heading: t("Chooser.heading"),
      tagline: t("Chooser.tagline"),
    };
  });
}

describe("LanguageChooser", () => {
  it("links to each locale with its own language name and lang attribute", () => {
    render(<LanguageChooser options={optionsFromMessages()} />);

    const tamil = screen.getByRole("link", { name: "தமிழ்" });
    const english = screen.getByRole("link", { name: "English" });
    expect(tamil).toHaveAttribute("href", "/ta/");
    expect(english).toHaveAttribute("href", "/en/");
    expect(tamil.closest("li")).toHaveAttribute("lang", "ta");
    expect(english.closest("li")).toHaveAttribute("lang", "en");
  });

  it("shows the heading in both languages, from the message catalogues", () => {
    render(<LanguageChooser options={optionsFromMessages()} />);
    expect(screen.getByText(ta.Chooser.heading)).toBeInTheDocument();
    expect(screen.getByText(en.Chooser.heading)).toBeInTheDocument();
  });
});
