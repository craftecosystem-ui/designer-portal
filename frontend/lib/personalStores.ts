import { DESIGNER_PREFILL_STORAGE_PREFIX } from "@/lib/designerPrefill";

export const START_LISTS_STORAGE_KEY = "design_workshop_qv2_start_lists";
export const APP_SEARCH_RECENT_KEY = "app_search_recent";

export function forgetPersonalStores(storage: Pick<Storage, "length" | "key" | "removeItem">): void {
  try {
    const doomed: string[] = [START_LISTS_STORAGE_KEY, APP_SEARCH_RECENT_KEY];
    for (let i = 0; i < storage.length; i += 1) {
      const key = storage.key(i);
      if (key && key.startsWith(DESIGNER_PREFILL_STORAGE_PREFIX)) doomed.push(key);
    }
    for (const key of doomed) storage.removeItem(key);
  } catch {
  }
}
