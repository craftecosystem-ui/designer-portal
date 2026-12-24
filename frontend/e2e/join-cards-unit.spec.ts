import { expect, test } from "@playwright/test";
import {
  decodeJoinCard
} from "@/lib/joinCards";
import { workshopCodeCheck } from "@/lib/workshopCodes";

const WORKSHOP_ID = "cmsik2jg8000eh8xc1lcy661a";
const SECRET = "9TQ4V0KZ7BXMHR3NDPJ2WY";
const CARD = "DPW2:J:CMSIK2JG8000EH8XC1LCY661A.9TQ4V0KZ7BXMHR3NDPJ2WY:7AWF";

test.describe("decoding a join card", () => {
  test("a genuine card decodes to its workshop and its canonical string", () => {
    expect(workshopCodeCheck(CARD.slice(0, CARD.lastIndexOf(":")))).toBe("7AWF");
    expect(decodeJoinCard(CARD)).toEqual({ ok: true, workshopId: WORKSHOP_ID, code: CARD });
  });

  test("each damaged shape is refused with a sentence that never repeats the card", () => {
    const cases = [
      "DPW3:J:CMSIK2JG8000EH8XC1LCY661A.9TQ4V0KZ7BXMHR3NDPJ2WY:7AWF",
      "DPW2:J:DWLOCAL-3F2504E04F8911D39A0C0305.9TQ4V0KZ7BXMHR3NDPJ2WY:XXXX",
      CARD.slice(0, -1) + "G"
    ];
    for (const input of cases) {
      const decoded = decodeJoinCard(input);
      expect(decoded.ok, input).toBe(false);
      if (!decoded.ok) {
        expect(decoded.message.length).toBeGreaterThan(10);
        expect(decoded.message).not.toContain(SECRET);
        expect(decoded.message.toLowerCase()).not.toMatch(/server|endpoint|http|not yet|coming soon/);
      }
    }
    expect((decodeJoinCard("DPW3:J:CMSIK2JG8000EH8XC1LCY661A.9TQ4V0KZ7BXMHR3NDPJ2WY:7AWF") as { message: string }).message).toContain(
      "newer format"
    );
    expect((decodeJoinCard("DPW2:J:DWLOCAL-3F2504E04F8911D39A0C0305.9TQ4V0KZ7BXMHR3NDPJ2WY:XXXX") as { message: string }).message).toContain(
      "before the workshop synced"
    );
    expect((decodeJoinCard(CARD.slice(0, -1) + "G") as { message: string }).message).toContain("does not check out");
  });
});
