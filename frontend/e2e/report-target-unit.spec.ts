import { expect, test } from "@playwright/test";

import {
  reportServerId
} from "@/app/(protected)/design-workshops/[id]/report/reportTarget";

const SERVER_ID = "cmsik2jg8000eh8xc1lcy661a";
const LOCAL_ID = "dwlocal-8f2c1d4a9b";

test("a synced offline-created workshop resolves to the id the server knows it by", () => {
  expect(reportServerId(LOCAL_ID, { remoteId: SERVER_ID })).toBe(SERVER_ID);
  expect(reportServerId(LOCAL_ID, { remoteId: SERVER_ID })).not.toBe(LOCAL_ID);
});

test("a workshop that has never reached the repository resolves to nothing at all", () => {
  expect(reportServerId(LOCAL_ID, { remoteId: null })).toBeNull();

  expect(reportServerId(LOCAL_ID, null)).toBeNull();
});
