import { expect, test } from "@playwright/test";

import {
  DwCreateNotPermittedError,
  classifyDraftStart,
  createLocalDraft,
  createMustBeDeclined,
  setDraftSessionUser
} from "@/lib/designWorkshopStore";

test("an account that may create is answered CREATE, connection or not", () => {
  expect(classifyDraftStart({ mayCreate: true, mayRunWorkshops: true, reachable: true })).toBe("create");
  expect(classifyDraftStart({ mayCreate: true, mayRunWorkshops: true, reachable: false })).toBe("create");
});

test("a designer WITH a connection is refused — the create rule is untouched online", () => {
  expect(classifyDraftStart({ mayCreate: false, mayRunWorkshops: true, reachable: true })).toBe("refused");
});

test("a designer with NO connection is answered LINK-LATER — the owner's clause", () => {
  expect(classifyDraftStart({ mayCreate: false, mayRunWorkshops: true, reachable: false })).toBe("link-later");
});

test("an account that may not run a workshop at all is refused, reachable or not", () => {
  expect(classifyDraftStart({ mayCreate: false, mayRunWorkshops: false, reachable: false })).toBe("refused");
  expect(classifyDraftStart({ mayCreate: false, mayRunWorkshops: false, reachable: true })).toBe("refused");
});

test("createLocalDraft still refuses a designer on a device that can reach the repository", async () => {
  setDraftSessionUser("designer-1", "DESIGNER");
  await expect(createLocalDraft({ title: "Ikat, Barpali" })).rejects.toThrow(DwCreateNotPermittedError);
});

test("with the caller's own unreachable evidence, the same designer gets PAST the gate", async () => {
  setDraftSessionUser("designer-1", "DESIGNER");
  const thrown = await createLocalDraft({ title: "Ikat, Barpali" }, { serverUnreachable: true }).catch(
    (err: unknown) => err
  );
  expect(thrown).toBeInstanceOf(Error);
  expect(thrown).not.toBeInstanceOf(DwCreateNotPermittedError);
});

test("`serverUnreachable` cannot let an account outside the workshop set through", async () => {
  setDraftSessionUser("researcher-1", "RESEARCHER");
  await expect(
    createLocalDraft({ title: "Ikat, Barpali" }, { serverUnreachable: true })
  ).rejects.toThrow(DwCreateNotPermittedError);
});

test("a signed-out browser is refused even with no connection", async () => {
  setDraftSessionUser(null, null);
  await expect(
    createLocalDraft({ title: "Ikat, Barpali" }, { serverUnreachable: true })
  ).rejects.toThrow(DwCreateNotPermittedError);
});

test("a designer's draft is never posted, whoever minted it", () => {
  expect(createMustBeDeclined({ alreadyOnServer: false, sessionMayCreate: false })).toBe(true);
  expect(createMustBeDeclined({ alreadyOnServer: true, sessionMayCreate: false })).toBe(false);
});
