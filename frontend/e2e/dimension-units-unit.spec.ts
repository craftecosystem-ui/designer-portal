import { expect, test } from "@playwright/test";

import {
  CM_PER_INCH,
  cmTextFromInches,
  inchesTextFromCm,
  parseDimension,
  propagate
} from "@/components/forms/dimensionUnits";

const TABLE: ReadonlyArray<readonly [string, string, string]> = [
  ["1", "2.54", "0.39"],
  ["1.0", "2.54", "0.39"],
  [".5", "1.27", "0.2"],
  ["0.5", "1.27", "0.2"],
  ["2", "5.08", "0.79"],
  ["3", "7.62", "1.18"],
  ["10", "25.4", "3.94"],
  ["100", "254", "39.37"],
  ["2.54", "6.45", "1"],
  ["12.34", "31.34", "4.86"],
  ["0.1", "0.25", "0.04"],
  ["1.25", "3.18", "0.49"],
  ["0.125", "0.32", "0.05"],
  ["1.875", "4.76", "0.74"],
  ["6.25", "15.88", "2.46"],
  ["0.05", "0.13", "0.02"],
  ["1.005", "2.55", "0.4"]
];

const REFUSED = ["", "-", "-1", "1.2.3", "abc", "1e3", "0x1A", "1.5f", "Infinity", "NaN", "1,5", "1 000"];

test("the inch is exactly 2.54 cm, and the constant is named rather than inlined", () => {
  expect(CM_PER_INCH).toBe(2.54);
});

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

test("a partially typed decimal keeps converting instead of blanking its partner", () => {
  expect(cmTextFromInches("1")).toBe("2.54");
  expect(cmTextFromInches("1.")).toBe("2.54");
  expect(cmTextFromInches("1.5")).toBe("3.81");
  expect(cmTextFromInches("1.2")).toBe("3.05");
  expect(cmTextFromInches("1.2.")).toBeNull();
});

test("surrounding spaces and tabs are tolerated, and nothing else is", () => {
  expect(cmTextFromInches("  2  ")).toBe("5.08");
  expect(cmTextFromInches("\t2\t")).toBe("5.08");
  expect(cmTextFromInches("2\n")).toBeNull();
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

test("a round trip does not eat the value — which is why the write is one-directional", () => {
  const cm = inchesTextFromCm("1");
  expect(cm).toBe("0.39");
  expect(cmTextFromInches(cm as string)).toBe("0.99");
});
