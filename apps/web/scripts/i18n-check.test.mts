import { compareCatalogues } from "./i18n-check.mjs";

describe("i18n:check", () => {
  it("passes when keys match and values are non-empty", () => {
    expect(compareCatalogues({ ta: { a: { b: "க" } }, en: { a: { b: "x" } } })).toEqual([]);
  });

  it("reports missing keys and empty values, sorted by key then locale", () => {
    const problems = compareCatalogues({ ta: { a: "க", c: " " }, en: { a: "x", b: "y" } });
    expect(problems).toEqual(["[ta] missing key: b", "[ta] empty value: c", "[en] missing key: c"]);
  });
});
