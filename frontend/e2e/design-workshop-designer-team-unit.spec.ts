import { expect, test } from "@playwright/test";

import {
  newLocalDraft
} from "@/lib/designWorkshopStore";
import { designerCreateFields, namedDesignerTeam } from "@/lib/designWorkshops";

const A = "ckuser0000000000000000aaa";
const B = "ckuser0000000000000000bbb";
const C = "ckuser0000000000000000ccc";

test("the lead is put first, so the wire says which one it is rather than implying it", () => {
  expect(namedDesignerTeam({ chosen: [A, B, C], lead: B })).toEqual({ lead: B, team: [B, A, C] });
});

test("unticking the lead promotes the first ticked — it does NOT put them back", () => {
  expect(namedDesignerTeam({ chosen: [B, C], lead: A })).toEqual({ lead: B, team: [B, C] });
});

test("blanks are absent and duplicates collapse, and the ticked order is otherwise kept", () => {
  expect(namedDesignerTeam({ chosen: ["", " ", C, A, C], lead: "" })).toEqual({ lead: C, team: [C, A] });
});

test("nobody named sends NEITHER key, which is the only shape an older API can answer", () => {
  expect(designerCreateFields({ chosen: [], lead: "" })).toEqual({});
});

test("ONE designer sends the singular key alone — byte-identical to the body before this wave", () => {
  expect(designerCreateFields({ chosen: [A], lead: "" })).toEqual({ designerUserId: A });
  expect(designerCreateFields({ chosen: [], lead: A })).toEqual({ designerUserId: A });
});

test("several designers send both keys, lead first", () => {
  expect(designerCreateFields({ chosen: [A, B], lead: B })).toEqual({
    designerUserId: B,
    designerUserIds: [B, A]
  });
});

test("a workshop started in a courtyard keeps the designers the admin picked before the signal went", () => {
  const draft = newLocalDraft(
    { title: "Bhujodi", designerUserId: B, designerUserIds: [B, A] },
    { ownerUserId: "u1" }
  );
  expect(draft.header.designerUserId).toBe(B);
  expect(draft.header.designerUserIds).toEqual([B, A]);
  expect(
    designerCreateFields({
      chosen: draft.header.designerUserIds,
      lead: draft.header.designerUserId ?? ""
    })
  ).toEqual({ designerUserId: B, designerUserIds: [B, A] });
});
