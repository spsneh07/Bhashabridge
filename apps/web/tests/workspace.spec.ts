import { expect, test } from "@playwright/test";

test("workspace recovery is read-only and revocation survives cookie replay", async ({
  page, baseURL,
}) => {
  const http = page.request;
  const headers = { Origin: baseURL! };
  const setup = await http.post("/api/material", {
    headers, multipart: { language: "hi", kind: "biology" },
  });
  expect(setup.ok()).toBeTruthy();
  const id = setup.headers()["x-setup-id"];
  const cookies = await page.context().cookies();
  const handle = cookies.find(c => c.name === "bb_material")!;
  expect(handle.httpOnly).toBeTruthy();
  expect(handle.sameSite).toBe("Strict");
  expect(await (await http.get("/api/resume")).json()).toEqual({ destination: "setup" });
  for (const [action, text] of [
    ["create", ""], ["application", "Synthetic answer"], ["reveal", ""],
    ["terminology", "filtration"],
  ]) {
    const response = await http.post("/api/check", { headers, data: { id, action, text } });
    expect(response.ok()).toBeTruthy();
    expect(await response.text()).not.toMatch(/sessionKey|session_key|material_key|ws\./);
  }
  const read = async () => (await http.get("/api/check")).json();
  const saved = await read();
  expect(saved).toMatchObject({ state: "TERMINOLOGY_SUBMITTED", applicationLocked: true, termLocked: true });
  const writes: string[] = [];
  page.on("request", r => {
    if (r.method() !== "GET" && r.url().includes("/api/")) writes.push(r.url());
  });
  await page.goto("/learn/resume");
  await expect(page).toHaveURL(/learn\/check$/);
  await expect(page.locator("main button").first()).toBeVisible();
  expect(writes).toEqual([]);
  expect(await read()).toEqual(saved);
  expect((await http.delete("/api/material", { headers })).status()).toBe(409);
  expect((await http.delete("/api/material", {
    headers: { ...headers, "X-Setup-Id": id },
  })).ok()).toBeTruthy();
  await page.context().addCookies(cookies);
  expect((await http.get("/api/check")).status()).toBe(404);
});
