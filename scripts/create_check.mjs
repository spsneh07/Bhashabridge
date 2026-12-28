export async function createCheck(page) {
  const deadline = Date.now() + 105000;
  const endpoint = new URL("/api/check", page.url()).href;
  const [response] = await Promise.all([
    page.waitForResponse(res => {
      const req = res.request();
      return res.url() === endpoint && req.method() === "POST" &&
        req.postDataJSON()?.action === "create";
    }, { timeout: 105000 }),
    page.getByRole("button", { name: "Generate BridgeCheck" }).click(),
  ]);
  if (!response.ok()) throw Error("BridgeCheck creation failed HTTP " + response.status());
  await page.locator("#question").waitFor({ timeout: Math.max(1, deadline - Date.now()) });
}

export function safeFailure(error) {
  return /^BridgeCheck creation failed HTTP [345]\d\d$/.test(error?.message)
    ? error.message : "Browser journey failed";
}
