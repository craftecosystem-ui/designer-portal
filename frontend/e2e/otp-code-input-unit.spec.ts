import { expect, test } from "@playwright/test";

import { isCompleteCode, normaliseCode, pasteInto, typeInto } from "@/components/ui/otpCode";

test("typing a digit fills the box and moves the caret on; the last box keeps the caret", () => {
  let value = "";
  let focus = 0;
  for (const digit of "482913") {
    const edit = typeInto(value, focus, digit);
    expect(edit.accepted).toBe(true);
    value = edit.value;
    focus = edit.focus;
  }
  expect(value).toBe("482913");
  expect(focus).toBe(5);
  expect(isCompleteCode(value)).toBe(true);
});

test("a paste of the six-digit code fills every box, from whichever box it lands in", () => {
  for (const box of [0, 2, 5]) {
    expect(pasteInto("", box, "739104")).toEqual({ value: "739104", focus: 5, accepted: true });
    expect(pasteInto("11", box, "739104")).toEqual({ value: "739104", focus: 5, accepted: true });
  }
  expect(pasteInto("", 0, "739 104").value).toBe("739104");
  expect(pasteInto("", 0, "739-104").value).toBe("739104");
  expect(pasteInto("", 0, " Your code is 739104. ").value).toBe("739104");
  expect(pasteInto("", 0, "73910455").value).toBe("739104");
  expect(pasteInto("12", 2, "abc")).toEqual({ value: "12", focus: 2, accepted: false });
});

test("an autofill of the whole code into the first box fills all six (autocomplete=one-time-code)", () => {
  expect(typeInto("", 0, "905512")).toEqual({ value: "905512", focus: 5, accepted: true });
});

test("complete means exactly six ASCII digits — the moment onComplete fires", () => {
  expect(isCompleteCode("12345")).toBe(false);
  expect(isCompleteCode("123456")).toBe(true);
  expect(isCompleteCode("1234567")).toBe(false);
  expect(isCompleteCode("12345a")).toBe(false);
  expect(normaliseCode("12-34-56-78")).toBe("123456");
});
