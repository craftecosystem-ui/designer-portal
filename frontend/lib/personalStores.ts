import { DESIGNER_PREFILL_STORAGE_PREFIX } from "@/lib/designerPrefill";

export const START_LISTS_STORAGE_KEY = "design_workshop_qv2_start_lists";
export const APP_SEARCH_RECENT_KEY = "app_search_recent";
export const LAST_USER_STORAGE_KEY = "dw_last_signed_in_user";

const PERSONAL_KEY_PREFIXES = [
  DESIGNER_PREFILL_STORAGE_PREFIX,
  "field_repo_qv2_snapshot:",
  "field_repo_dw_quality_findings:"
];

type ForgettableStorage = Pick<Storage, "length" | "key" | "removeItem">;

export function forgetPersonalStores(storage: ForgettableStorage): void {
  try {
    const doomed: string[] = [START_LISTS_STORAGE_KEY, APP_SEARCH_RECENT_KEY];
    for (let i = 0; i < storage.length; i += 1) {
      const key = storage.key(i);
      if (key && PERSONAL_KEY_PREFIXES.some((prefix) => key.startsWith(prefix))) doomed.push(key);
    }
    for (const key of doomed) storage.removeItem(key);
  } catch (error) {
    void error;
  }
}

export function forgetStoresOfPreviousUser(
  storage: ForgettableStorage & Pick<Storage, "getItem" | "setItem">,
  userId: string
): void {
  try {
    const previous = storage.getItem(LAST_USER_STORAGE_KEY);
    if (previous && previous !== userId) forgetPersonalStores(storage);
    storage.setItem(LAST_USER_STORAGE_KEY, userId);
  } catch (error) {
    void error;
  }
}
