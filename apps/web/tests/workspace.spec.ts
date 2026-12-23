import { expect, test } from "@playwright/test";
import examples from "../../../docs/insights-examples.json";

test("PDF setup UI registers a private workspace and replay stays revoked", async ({
  page,
  browser,
  context,
  baseURL,
}) => {
  const source = await context.newPage();
  await source.setContent(
    "<p>Osmosis is the net movement of water through a selectively permeable membrane toward a more concentrated solution.</p>",
  );
  const pdf = await source.pdf();
  await source.close();

  await page.goto("/learn");
  await page.getByRole("button", { name: "Upload PDF" }).click();
  await page.locator('input[type="file"]').setInputFiles({
    name: "synthetic-osmosis.pdf",
    mimeType: "application/pdf",
    buffer: pdf,
  });
  const registration = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/material") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Check material" }).click();
  const response = await registration;
  expect(response.status()).toBe(200);
  const receipt = await response.json();
  expect(Object.keys(receipt).sort()).toEqual([
    "language",
    "page_count",
    "title",
  ]);
  expect(receipt.page_count).toBe(1);

  const setupId = response.headers()["x-setup-id"];
  expect(setupId).toMatch(/^[0-9a-f]{32}$/);
  const cookies = await context.cookies(baseURL);
  const material = cookies.find((cookie) => cookie.name === "bb_material")!;
  const language = cookies.find((cookie) => cookie.name === "bb_language")!;
  const secure = new URL(baseURL!).protocol === "https:";
  const expiresAfter = Math.floor(Date.now() / 1000) + 3500;
  for (const cookie of [material, language]) {
    expect(cookie.httpOnly).toBeTruthy();
    expect(cookie.sameSite).toBe("Strict");
    expect(cookie.path).toBe("/");
    expect(cookie.secure).toBe(secure);
    expect(cookie.expires).toBeGreaterThan(expiresAfter);
  }
  expect(material.value).toMatch(/^[0-9a-f]{64}$/);
  expect(language.value).toBe("en");
  expect(JSON.stringify(receipt)).not.toContain(material.value);
  expect(page.url()).not.toContain(material.value);
  expect(await page.locator("body").innerText()).not.toContain(material.value);
  const storage = await page.evaluate(() => [
    JSON.stringify(localStorage),
    JSON.stringify(sessionStorage),
  ]);
  expect(JSON.stringify(storage)).not.toContain(material.value);

  const unrelated = await browser.newContext({ baseURL });
  expect((await unrelated.request.get("/api/material")).status()).toBe(404);
  const unrelatedResume = await unrelated.request.get("/api/resume");
  expect(unrelatedResume.status()).toBe(404);
  expect((await unrelatedResume.json()).code).toBe("missing_session");
  await unrelated.close();

  const deleted = await page.request.delete("/api/material", {
    headers: { Origin: baseURL!, "X-Setup-Id": setupId },
  });
  expect(deleted.status()).toBe(200);
  expect(
    (await context.cookies(baseURL)).some((cookie) =>
      ["bb_material", "bb_language"].includes(cookie.name),
    ),
  ).toBeFalsy();
  await context.addCookies([material, language]);
  const replay = await page.request.get("/api/resume");
  expect(replay.status()).toBe(404);
  expect((await replay.json()).code).toBe("expired_session");
});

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

test("refresh restores locked assessment, intervention, BridgeBack and Insights without writes", async ({
  page,
  baseURL,
}) => {
  await page.goto("/learn?demo=1");
  const materialResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/material") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Check material" }).click();
  expect((await materialResponse).status()).toBe(200);
  await page.getByRole("button", { name: "Generate BridgeCheck" }).click();
  await expect(page).toHaveURL(/\/learn\/check$/);

  const http = page.request;
  const headers = { Origin: baseURL! };
  const initial = await (await http.get("/api/check")).json();
  for (const [action, text] of [
    ["application", "Synthetic answer: water moves toward B."],
    ["reveal", ""],
    ["terminology", "osmosis"],
  ]) {
    const response = await http.post("/api/check", {
      headers,
      data: { id: initial.id, action, text },
    });
    expect(response.status()).toBe(200);
  }
  const locked = await (await http.get("/api/check")).json();
  expect(locked.state).toBe("TERMINOLOGY_SUBMITTED");
  const cookieBefore = (await page.context().cookies(baseURL)).find(
    (cookie) => cookie.name === "bb_material",
  )!;

  const apiWrites: string[] = [];
  page.on("request", (request) => {
    if (
      request.url().includes("/api/") &&
      request.method() !== "GET"
    )
      apiWrites.push(request.url());
  });
  await page.goto("/learn/resume");
  await expect(page).toHaveURL(/\/learn\/check$/);
  await expect(
    page.getByRole("heading", { name: "Your responses are locked" }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Your responses are locked" }),
  ).toBeVisible();
  expect(await (await http.get("/api/check")).json()).toEqual(locked);

  const resultSnapshot = {
    ...locked,
    state: "INTERVENTION_READY",
    diagnosis: {
      concept: 0,
      terminology: 2,
      outcome: "POSSIBLE_CONCEPT_GAP",
      uncertain: false,
      evidence: { application: "Synthetic answer", terminology: "osmosis" },
      responses: {
        application: "Synthetic answer: water moves toward B.",
        terminology: "osmosis",
        clarification: null,
        axis: null,
      },
      reasoning: "because of the concentration difference",
      misconception: "Water moves toward the lower concentration.",
      selected: "concept",
      format: "story",
      readOnly: false,
      source: {
        id: "synthetic-source",
        quote:
          "Osmosis is the net movement of water through a selectively permeable membrane.",
        term: "osmosis",
      },
      recommendation: {
        recommended: "concept",
        choices: ["term_only", "concept", "both", "extension", "learner_choice"],
        formats: ["story", "visual", "steps"],
        available: true,
        enforced: false,
        provisional: true,
      },
    },
  };
  await page.route("**/api/check", (route) =>
    route.request().method() === "GET"
      ? route.fulfill({ json: resultSnapshot })
      : route.fulfill({ status: 500, json: { error: "unexpected write" } }),
  );
  await page.route("**/api/resume", (route) =>
    route.fulfill({ json: { destination: "check" } }),
  );
  await page.goto("/learn/resume");
  await expect(page.getByText("Choose your next step")).toBeVisible();
  await expect(page.getByText("because of the concentration difference")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Choose your next step")).toBeVisible();

  let lessonSnapshot: Record<string, unknown> = {
    id: locked.id,
    title: "Biology",
    page: 1,
    stage: "support",
    selected: "concept",
    demonstration: true,
    language: "en",
    term: "osmosis",
    format: "story",
    lesson: {
      mode: "story",
      source_id: "synthetic-source",
      sources: {
        rule: "Water moves net toward the more concentrated solution.",
        example: "Jar A has 1% sugar; jar B has 5% sugar.",
        terms: "Osmosis is net water movement through a selective membrane.",
      },
      blocks: [
        {
          kind: "fact",
          text: "This is a synthetic intervention fixture.",
          math: null,
          refs: ["rule"],
        },
      ],
      usage: [],
    },
    cached: ["story"],
    completed: [],
    canStart: false,
    original: "Synthetic answer: water moves toward B.",
    clarification: null,
    terminology: "osmosis",
  };
  await page.route("**/api/lesson", (route) =>
    route.request().method() === "GET"
      ? route.fulfill({ json: lessonSnapshot })
      : route.fulfill({ status: 500, json: { error: "unexpected write" } }),
  );
  await page.route("**/api/resume", (route) =>
    route.fulfill({ json: { destination: "lesson" } }),
  );
  await page.goto("/learn/resume");
  await expect(page.getByRole("heading", { name: "osmosis" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "osmosis" })).toBeVisible();

  const bridgeBackSnapshot = {
    id: locked.id,
    title: "Biology",
    page: 1,
    stage: "bridgeback",
    assessment: {
      ...locked,
      state: "TERMINOLOGY_SUBMITTED",
      question: "Explain the fresh synthetic scenario.",
    },
  };
  lessonSnapshot = bridgeBackSnapshot;
  await page.goto("/learn/resume");
  await expect(
    page.getByRole("heading", { name: "Your responses are locked" }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Your responses are locked" }),
  ).toBeVisible();

  await page.route("**/api/insights", (route) =>
    route.fulfill({
      json: JSON.parse(JSON.stringify(examples.complete)),
    }),
  );
  await page.goto("/learn/insights");
  await expect(
    page.getByRole("heading", { name: "Learning Insights" }),
  ).toBeVisible();
  await expect(page.getByText("Both scores were higher on the new example.")).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Learning Insights" }),
  ).toBeVisible();

  expect(apiWrites).toEqual([]);
  const cookieAfter = (await page.context().cookies(baseURL)).find(
    (cookie) => cookie.name === "bb_material",
  )!;
  expect(cookieAfter.value).toBe(cookieBefore.value);
  expect(cookieAfter.expires).toBe(cookieBefore.expires);
});
