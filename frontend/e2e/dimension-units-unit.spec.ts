import { expect, test } from "@playwright/test";

import {
  cmTextFromInches,
  inchesTextFromCm,
  parseDimension,
  propagate
} from "@/components/forms/dimensionUnits";

const TABLE: ReadonlyArray<readonly [string, string, string]> = [
  ["1", "2.54", "0.39"],
  ["12.34", "31.34", "4.86"],
  ["1.005", "2.55", "0.4"]
];

const REFUSED = ["-1", "1e3", "1,5"];

for (const [input, cm, inches] of TABLE) {
  test(`"${input}" converts to ${cm} cm and ${inches} in`, () => {
    expect(cmTextFromInches(input), `${input} in → cm`).toBe(cm);
    expect(inchesTextFromCm(input), `${input} cm → in`).toBe(inches);
  });
}

test("a value that cannot be a number converts to nothing at all", () => {
  for (const text of REFUSED) {
    expect(cmTextFromInches(text), `${JSON.stringify(text)} must not convert`).toBeNull();
    expect(inchesTextFromCm(text), `${JSON.stringify(text)} must not convert`).toBeNull();
    expect(parseDimension(text), `${JSON.stringify(text)} must not parse`).toBeNull();
  }
});

test("a value past Decimal(10, 2) converts to nothing rather than to a number the column cannot hold", () => {
  expect(cmTextFromInches("99999999")).toBeNull();
  expect(inchesTextFromCm("999999999")).toBeNull();
  expect(cmTextFromInches("1000000")).toBe("2540000");

  const huge = "9".repeat(400);
  expect(parseDimension(huge)).toBeNull();
  expect(cmTextFromInches(huge)).toBeNull();
  expect(inchesTextFromCm(huge)).toBeNull();
});

test("propagate: an emptied box empties its partner, and only an emptied box does", () => {
  const writes: string[] = [];
  const setPartner = (value: string) => writes.push(value);

  propagate("", cmTextFromInches, setPartner);
  propagate("   ", cmTextFromInches, setPartner);
  expect(writes).toEqual(["", ""]);

  writes.length = 0;
  for (const text of ["-", "abc", "1.2.3", "1e3", "-1"]) propagate(text, cmTextFromInches, setPartner);
  expect(writes).toEqual([]);

  writes.length = 0;
  propagate("2", cmTextFromInches, setPartner);
  expect(writes).toEqual(["5.08"]);
});
