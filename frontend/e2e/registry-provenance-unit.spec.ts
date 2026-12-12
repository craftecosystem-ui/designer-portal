import { expect, test } from "@playwright/test";

import { registryProvenanceNotice } from "@/lib/registryProvenance";

test("a registry fetched on this render says nothing", () => {
  expect(registryProvenanceNotice("network")).toBe("");
});

test("a registry that has not resolved yet says nothing", () => {
  expect(registryProvenanceNotice(null)).toBe("");
});

test("a registry served from this tab's memory says so, and names the reload that fixes it", () => {
  const sentence = registryProvenanceNotice("memory");

  expect(sentence, "this is the state that used to be silent").not.toBe("");
  expect(sentence).toContain("may be out of date");
  expect(sentence).toContain("Reload the page");
  expect(sentence).toContain("fields added since");
});

test("a registry read off disk after a failed fetch says it is the copy saved on this device", () => {
  const sentence = registryProvenanceNotice("cache");

  expect(sentence).toContain("Couldn't connect, so this is the copy of the form saved on this device");
  expect(sentence).toContain("the last time you were online");
});

test("the two stale states do not print the same sentence", () => {
  expect(registryProvenanceNotice("memory")).not.toBe(registryProvenanceNotice("cache"));
});
