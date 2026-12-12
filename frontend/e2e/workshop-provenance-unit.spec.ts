import { test, expect } from "@playwright/test";
import { canAccessRoute } from "../lib/permissions";
import type { User } from "../lib/types";

const user = (role: string): User => ({ id: "u1", email: "a@b.c", name: "A", role } as User);

test.describe("who may open it", () => {
  const path = "/design-workshops/dw_123/provenance";

  test("a designer is refused, and still keeps the workshop itself", () => {
    expect(canAccessRoute(user("DESIGNER"), path)).toBe(false);
    expect(canAccessRoute(user("DESIGNER"), "/design-workshops/dw_123")).toBe(true);
    expect(canAccessRoute(user("DESIGNER"), "/design-workshops/dw_123/stages/WORKSHOP_SETUP")).toBe(true);
  });

  test("an admin and the master admin may open it", () => {
    expect(canAccessRoute(user("ADMIN"), path)).toBe(true);
    expect(canAccessRoute(user("MASTER_ADMIN"), path)).toBe(true);
  });

  test("a professor is refused too, which is the line isAdmin draws everywhere else", () => {
    expect(canAccessRoute(user("PROFESSOR"), path)).toBe(false);
  });
});
