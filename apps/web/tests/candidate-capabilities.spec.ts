import { expect, test } from "@playwright/test";

// Run against the local mock with both public flags set at build time.
const expected = process.env.QA_CANDIDATES;
test.skip(expected !== "enabled" && expected !== "disabled", "Candidate profile QA only");

for (const subject of ["Physics", "Chemistry"]) {
  test(`${subject} visibility matches material access`, async ({ page, baseURL }) => {
    const origin = new URL(baseURL!);
    expect(origin.hostname).toBe("127.0.0.1");
    const enabled = expected === "enabled";
    for (const path of ["/learn", "/pilot"]) {
      await page.goto(path, { waitUntil: "networkidle" });
      await expect(page.getByText("Biology", { exact: true })).toBeVisible();
      const choice = page.getByText(subject, { exact: true });
      if (enabled) await expect(choice).toBeVisible();
      else await expect(choice).toHaveCount(0);
    }
    const response = await page.request.post("/api/material", {
      headers: { Origin: origin.origin },
      multipart: { language: "en", kind: subject.toLowerCase() },
    });
    expect(response.status()).toBe(enabled ? 200 : 422);
    if (!enabled) await expect(response.json()).resolves.toEqual({ error: "Choose a lesson." });
  });
}
