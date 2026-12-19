import { expect, test } from "@playwright/test";

import { forgetPersonalStores, forgetStoresOfPreviousUser } from "@/lib/personalStores";

function fakeStorage(seed: Record<string, string>) {
  const data = new Map(Object.entries(seed));
  return {
    data,
    get length() {
      return data.size;
    },
    key: (index: number) => Array.from(data.keys())[index] ?? null,
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => {
      data.set(key, value);
    },
    removeItem: (key: string) => {
      data.delete(key);
    }
  };
}

test("sign-out removes the start lists, every designer prefill and the recent searches, and nothing else", () => {
  const storage = fakeStorage({
    design_workshop_qv2_start_lists: "{}",
    "dw_designer_prefill_v1:w-1": "{}",
    "dw_designer_prefill_v1:w-2": "{}",
    "field_repo_qv2_snapshot:q-1:w-1": "{}",
    "field_repo_dw_quality_findings:w-1": "[]",
    app_search_recent: "[]",
    theme: "dark"
  });
  forgetPersonalStores(storage);
  expect(Array.from(storage.data.keys())).toEqual(["theme"]);
});

test("a different person signing in finds the previous person's stores gone, and the same person keeps theirs", () => {
  const storage = fakeStorage({
    dw_last_signed_in_user: "researcher-a",
    "field_repo_qv2_snapshot:q-1:w-1": "{}",
    app_search_recent: "[]"
  });
  forgetStoresOfPreviousUser(storage, "researcher-a");
  expect(Array.from(storage.data.keys())).toEqual([
    "dw_last_signed_in_user",
    "field_repo_qv2_snapshot:q-1:w-1",
    "app_search_recent"
  ]);
  forgetStoresOfPreviousUser(storage, "researcher-b");
  expect(Array.from(storage.data.entries())).toEqual([["dw_last_signed_in_user", "researcher-b"]]);
});
