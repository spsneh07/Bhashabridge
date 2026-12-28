import assert from "node:assert/strict";
import { createRequire } from "node:module";
import test from "node:test";
import { createCheck } from "./create_check.mjs";

const { chromium } = createRequire(new URL("../apps/web/package.json", import.meta.url))("@playwright/test");

for (const status of [422, 200]) {
  test("BridgeCheck create HTTP " + status, { timeout: 15000 }, async t => {
    const browser = await chromium.launch({ channel: "chrome" });
    t.after(() => browser.close());
    const page = await browser.newPage();
    await page.route("**/*", route => {
      const req = route.request();
      if (req.method() === "POST") {
        return route.fulfill({ status: req.postDataJSON().action === "create" ? status : 409,
          body: "private response" });
      }
      return route.fulfill({ contentType: "text/html", body: req.url().endsWith("/learn/check")
        ? '<div id="question">Ready</div>'
        : `<button>Generate BridgeCheck</button><script>
          const send = action => fetch("/api/check", { method: "POST",
            headers: {"Content-Type":"application/json"}, body: JSON.stringify({action}) });
          document.querySelector("button").onclick = async () => {
            await send("other");
            if ((await send("create")).ok) location.replace("/learn/check");
          };
        </script>` });
    });
    await page.goto("http://127.0.0.1:13000/learn");
    if (status === 422) {
      await assert.rejects(createCheck(page), { message: "BridgeCheck creation failed HTTP 422" });
    } else {
      await createCheck(page);
      assert.equal(await page.locator("#question").innerText(), "Ready");
    }
  });
}

test("browser failures suppress arbitrary details", async () => {
  const { safeFailure } = await import("./create_check.mjs");
  assert.equal(safeFailure(Error("private input")), "Browser journey failed");
  const status = "BridgeCheck creation failed HTTP 422";
  assert.equal(safeFailure(Error(status)), status);
});
