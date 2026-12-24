import { expect, test } from "@playwright/test";

import {
  DwCreateNotPermittedError,
  createLocalDraft,
  createMustBeDeclined,
  setDraftSessionUser
} from "@/lib/designWorkshopStore";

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

test("a designer's draft is never posted, whoever minted it", () => {
  expect(createMustBeDeclined({ alreadyOnServer: false, sessionMayCreate: false })).toBe(true);
  expect(createMustBeDeclined({ alreadyOnServer: true, sessionMayCreate: false })).toBe(false);
});
