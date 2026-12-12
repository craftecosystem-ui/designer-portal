import { expect, test } from "@playwright/test";

import { ROW_REFUSAL_KEY, rowRefusal } from "@/components/designworkshop/EntityForm";
import {
  countRefusedAnswers,
  placeStageErrors,
  refusedAnswersToShow,
  strandedRefusals,
  type DwRowKey
} from "@/lib/designWorkshopStore";

const ROW_KEYS: DwRowKey[] = [
  null,
  { entityKey: "tool", rowIndex: 0 },
  { entityKey: "tool", rowIndex: 1 },
  { entityKey: "tool", rowIndex: 2 }
];

test("placed and unplaceable refusals in one response are both accounted for", () => {
  const { decoded, unplaced } = placeStageErrors(
    {
      "tool[1]": { name: "This field is required" },
      "tool[9]": { cost: "Must be a number" },
      traditionalProcess: { stepCount: "Must be a whole number" }
    },
    ROW_KEYS
  );

  expect(decoded).toEqual({
    "tool[0]": { name: "This field is required" },
    traditionalProcess: { stepCount: "Must be a whole number" }
  });
  expect(unplaced).toEqual(["tool[9].cost: Must be a number"]);
  expect(Object.keys(decoded).length + unplaced.length).toBe(3);
});

const ENTITIES = [
  { key: "traditionalProcess", cardinality: "SINGLETON" },
  { key: "tool", cardinality: "COLLECTION" },
  { key: "rawMaterial", cardinality: "COLLECTION" }
];

const ROWS = { tool: [{}, {}, {}], rawMaterial: [{}] };

test("a refusal whose row was DELETED under it is reported instead of vanishing", () => {
  const afterDelete = { tool: [{}, {}], rawMaterial: [{}] };
  expect(strandedRefusals({ "tool[2]": { name: "This field is required" } }, ENTITIES, afterDelete)).toEqual([
    "tool[2].name: This field is required"
  ]);
});

test("a response captured from the running API decodes as expected", () => {
  const twoRowsOneFieldEach = {
    "tool[1]": { cost: "Cost is not a valid money" },
    "tool[2]": { cost: "Cost is not a valid money" }
  };
  const { decoded, unplaced } = placeStageErrors(twoRowsOneFieldEach, [
    null,
    { entityKey: "tool", rowIndex: 0 },
    { entityKey: "tool", rowIndex: 1 }
  ]);
  expect(decoded).toEqual({
    "tool[0]": { cost: "Cost is not a valid money" },
    "tool[1]": { cost: "Cost is not a valid money" }
  });
  expect(unplaced).toEqual([]);
  expect(countRefusedAnswers(twoRowsOneFieldEach)).toBe(2);

  const oneRowTwoFields = {
    "tool[0]": {
      toolFamily: "Tool family: 'NOT_A_REAL_FAMILY' is not a valid option",
      cost: "Cost is not a valid money"
    }
  };
  expect(countRefusedAnswers(oneRowTwoFields)).toBe(2);
  expect(Object.keys(oneRowTwoFields).length).toBe(1);
});

test("a scope refused with an empty field map is never reported as a clean save", () => {
  const emptyMap = { costing: {} };
  expect(countRefusedAnswers(emptyMap)).toBe(1);
  expect(refusedAnswersToShow(0, emptyMap)).toBe(1);
});

const ROW_CONFLICT = "Someone else saved this row first — reopen the stage to see the latest before saving again.";

test("the reserved key is the wire constant, spelled the same on all three clients", () => {
  expect(ROW_REFUSAL_KEY).toBe("_row");
});

test("a row refusal is counted as an answer, and now has somewhere to be drawn", () => {
  const errors = { "tool[1]": { [ROW_REFUSAL_KEY]: ROW_CONFLICT } };
  expect(countRefusedAnswers(errors)).toBe(1);
  expect(strandedRefusals(errors, ENTITIES, ROWS)).toEqual([]);
  expect(rowRefusal(errors["tool[1]"])).toBe(ROW_CONFLICT);
});
