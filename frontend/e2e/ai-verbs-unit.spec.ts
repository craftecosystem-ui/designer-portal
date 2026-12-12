import { readFileSync } from "node:fs";
import path from "node:path";

import { expect, test } from "@playwright/test";

import {
  layerLanguagePair,
  type DwAiLayer
} from "@/lib/aiLayers";
import {
  WORKSHOP_NOT_ON_SERVER_YET,
  captionDesignWorkshopMedia,
  consentNotGranted,
  expandDesignWorkshopNote,
  proofreadDesignWorkshopText,
  subtitleDesignWorkshopMedia,
  translateDesignWorkshopText,
  verbWorkshopRefusal
} from "@/lib/aiVerbs";
import { mergeDraftConsent } from "@/lib/designWorkshopStore";

const VERB_201 = JSON.parse(`
{
  "layer": {
    "id": "cmlayer00000000000proofread",
    "designWorkshopId": "cmworkshop0000000000000a",
    "kind": "PROOFREAD",
    "tier": "TIER_3",
    "source": { "kind": "SUPPLIED_TEXT", "id": null, "text": "warp sized w/ rice paste, 2 dips" },
    "provider": "OPENAI",
    "modelId": "gpt-6-luna",
    "modelVersion": null,
    "language": null,
    "sourceLanguage": null,
    "targetLanguage": null,
    "producedAt": "2026-08-19T05:12:00+00:00",
    "createdAt": "2026-08-19T05:12:01+00:00",
    "createdById": "cmuser00000000000000001",
    "accepted": false,
    "acceptedAt": null,
    "acceptedById": null,
    "textChars": 33,
    "preview": "Warp sized with rice paste, two dips.",
    "payload": null,
    "textWithheld": false,
    "deletedAt": null,
    "text": "Warp sized with rice paste, two dips."
  },
  "accepted": false,
  "acceptanceRequired": true,
  "aiVerbsLimit": 40,
  "aiVerbsUsed": 6,
  "aiVerbsRemaining": 34,
  "aiVerbDay": "2026-08-19",
  "aiVerbsByVerb": { "PROOFREAD": 4, "CAPTION": 2 }
}
`);

function layerOf(overrides: Partial<DwAiLayer>): DwAiLayer {
  return { ...(VERB_201.layer as DwAiLayer), ...overrides };
}

type Sent = { url: string; body: Record<string, unknown> };

async function capture(run: () => Promise<unknown>): Promise<Sent> {
  const original = globalThis.fetch;
  let seen: Sent | null = null;
  globalThis.fetch = (async (url: string, init: RequestInit) => {
    seen = { url: String(url), body: JSON.parse(String(init?.body ?? "{}")) };
    return new Response(JSON.stringify(VERB_201), {
      status: 201,
      headers: { "content-type": "application/json" }
    });
  }) as unknown as typeof fetch;
  try {
    await run();
  } finally {
    globalThis.fetch = original;
  }
  if (!seen) throw new Error("nothing was sent");
  return seen;
}

test("a verb body names exactly one source, and expand cannot name a layer at all", async () => {
  const expanded = await capture(() => expandDesignWorkshopNote("w1", "warp sized w/ rice paste"));
  expect(Object.keys(expanded.body)).toEqual(["text"]);
  expect(expanded.body).not.toHaveProperty("sourceLayerId");
  expect(expanded.url).toContain("/ai-layers/expand");

  const proofreadText = await capture(() => proofreadDesignWorkshopText("w1", { text: "a note" }));
  expect(proofreadText.body).toEqual({ text: "a note" });

  const proofreadLayer = await capture(() => proofreadDesignWorkshopText("w1", { sourceLayerId: "L1" }));
  expect(proofreadLayer.body).toEqual({ sourceLayerId: "L1" });

  const translated = await capture(() => translateDesignWorkshopText("w1", { sourceLayerId: "L1" }, "Odia"));
  expect(translated.body).toEqual({ sourceLayerId: "L1", targetLanguage: "Odia" });
  expect("text" in translated.body).toBe(false);
});

test("every key of the 201 is read, including the two the client never declared", async () => {
  let decoded: Awaited<ReturnType<typeof proofreadDesignWorkshopText>> | null = null;
  await capture(async () => {
    decoded = await proofreadDesignWorkshopText("w1", { text: "a note" });
  });
  const answer = decoded as unknown as Record<string, unknown> & { layer: Record<string, unknown> };

  expect(answer.accepted).toBe(false);
  expect(answer.acceptanceRequired).toBe(true);

  expect(answer.aiVerbsLimit).toBe(40);
  expect(answer.aiVerbsUsed).toBe(6);
  expect(answer.aiVerbsRemaining).toBe(34);
  expect(answer.aiVerbDay).toBe("2026-08-19");
  expect(answer.aiVerbsByVerb).toEqual({ PROOFREAD: 4, CAPTION: 2 });

  expect(layerLanguagePair(answer.layer as unknown as DwAiLayer)).toBeNull();
  expect(
    layerLanguagePair(layerOf({ sourceLanguage: "multi", targetLanguage: "English" }))
  ).toEqual({ from: "multi — mixed, code-switched speech", into: "English" });
  expect(layerLanguagePair(layerOf({ sourceLanguage: "UNRECORDED", targetLanguage: "Odia" }))).toEqual({
    from: "not recorded",
    into: "Odia"
  });

  expect((answer.layer.source as Record<string, unknown>).text).toBe("warp sized w/ rice paste, 2 dips");
  expect(answer.layer.text).toBe("Warp sized with rice paste, two dips.");
});

test("a media verb sends the media id, and subtitles cannot be asked for in a language", async () => {
  const caption = await capture(() => captionDesignWorkshopMedia("w1", "m1"));
  expect(caption.body).toEqual({ sourceMediaId: "m1" });
  expect(caption.url).toContain("/ai-layers/caption");

  const subtitles = await capture(() => subtitleDesignWorkshopMedia("w1", "m1"));
  expect(subtitles.body).toEqual({ sourceMediaId: "m1" });
  expect(subtitles.url).toContain("/ai-layers/subtitles");
});

test("a consent recorded in a courtyard survives the next server read", () => {
  const unsent = {
    decision: "GRANTED",
    recordedAt: "2026-08-19T09:00:00.000Z",
    recordedById: "u1",
    recordedByName: "Meera Joshi",
    synced: false
  };
  const serverStillBlank = { dictationConsent: "NOT_RECORDED", dictationConsentAt: null, dictationConsentById: null };
  expect(mergeDraftConsent(unsent, serverStillBlank)).toEqual(unsent);

  const echoed = mergeDraftConsent(unsent, {
    dictationConsent: "GRANTED",
    dictationConsentAt: "2026-08-19T09:00:00.000Z",
    dictationConsentById: "u1"
  });
  expect(echoed?.synced).toBe(true);

  const laterRefusal = mergeDraftConsent(unsent, {
    dictationConsent: "REFUSED",
    dictationConsentAt: "2026-08-20T11:00:00.000Z",
    dictationConsentById: "u2"
  });
  expect(laterRefusal?.decision).toBe("REFUSED");

  const earlierRefusal = mergeDraftConsent(unsent, {
    dictationConsent: "REFUSED",
    dictationConsentAt: "2026-08-18T11:00:00.000Z",
    dictationConsentById: "u2"
  });
  expect(earlierRefusal?.decision).toBe("GRANTED");
});

test("an unorderable consent disagreement fails closed", () => {
  const unsent = {
    decision: "GRANTED",
    recordedAt: "not-a-date",
    recordedById: "u1",
    recordedByName: null,
    synced: false
  };
  const merged = mergeDraftConsent(unsent, {
    dictationConsent: "REFUSED",
    dictationConsentAt: null,
    dictationConsentById: "u2"
  });
  expect(merged?.decision).toBe("REFUSED");
});

test("the sync push refuses to invent a grant out of a token it does not recognise", () => {
  const store = codeWithoutComments(readFileSync(path.join(process.cwd(), "lib/designWorkshopStore.ts"), "utf8"));
  expect(store, "the push is where this spec thinks it is").toMatch(
    /recordDesignWorkshopDictationConsent\(remoteId, answer,/
  );
  expect(store, "an unrecognised token must not be coerced into a grant").not.toMatch(/\?\s*"REFUSED"\s*:\s*"GRANTED"/);
  expect(store, "both answers must be named before anything is sent").toMatch(
    /answer === "GRANTED" \|\| answer === "REFUSED"/
  );
  expect(store, "only a landed push may mark the record synced").toMatch(
    /if \(landed\) draft = \(await markDraftConsentSynced/
  );
});

test("there is no way to write a verb's output into a field", () => {
  const surfaces = [
    "components/designworkshop/AiVerbReviewDialog.tsx",
    "components/designworkshop/AiVerbSelectionMenu.tsx",
    "components/designworkshop/MediaAiVerbs.tsx"
  ];
  const forbidden = ["onChange(", "navigator.clipboard", "commit(", "document.execCommand", "StoredRichDoc"];

  for (const file of surfaces) {
    const code = codeWithoutComments(readFileSync(path.join(process.cwd(), file), "utf8"));
    for (const token of forbidden) {
      expect(code, `${file} must not contain ${token} — see AiVerbReviewDialog's header`).not.toContain(token);
    }
  }
});

function codeWithoutComments(source: string): string {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .split("\n")
    .filter((line) => !line.trim().startsWith("//"))
    .join("\n");
}

test("a workshop that exists only on this device refuses every verb, and says which fact is missing", () => {
  const granted = { ready: true, decision: "GRANTED" };

  expect(
    verbWorkshopRefusal({ ...granted, serverId: null }),
    "consent granted in a courtyard, workshop never synced — the exact shipped defect"
  ).toBe(WORKSHOP_NOT_ON_SERVER_YET);

  expect(verbWorkshopRefusal({ ...granted, serverId: "cmworkshop0000000000000a" }), "the ordinary case").toBeNull();

  expect(
    verbWorkshopRefusal({ ready: true, decision: "REFUSED", serverId: null }),
    "REFUSED and unsynced must NOT promise that syncing makes the verbs available"
  ).toBe(consentNotGranted("REFUSED"));

  expect(verbWorkshopRefusal({ ready: true, decision: "NOT_RECORDED", serverId: null })).toBe(WORKSHOP_NOT_ON_SERVER_YET);
  expect(verbWorkshopRefusal({ ready: true, decision: "NOT_RECORDED", serverId: "cmw1" })).toBeNull();
  expect(verbWorkshopRefusal({ ready: true, decision: "PENDING_REVIEW", serverId: "cmw1" })).toBeNull();
  expect(verbWorkshopRefusal({ ready: true, decision: "REFUSED", serverId: "cmw1" })).toBe(consentNotGranted("REFUSED"));
});
