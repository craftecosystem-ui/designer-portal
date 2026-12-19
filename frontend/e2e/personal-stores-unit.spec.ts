import { expect, test } from "@playwright/test";

import { forgetPersonalStores } from "@/lib/personalStores";

function fakeStorage(seed: Record<string, string>) {
  const data = new Map(Object.entries(seed));
  return {
    data,
    get length() {
      return data.size;
    },
    key: (index: number) => Array.from(data.keys())[index] ?? null,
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
    app_search_recent: "[]",
    theme: "dark"
  });
  forgetPersonalStores(storage);
  expect(Array.from(storage.data.keys())).toEqual(["theme"]);
});
