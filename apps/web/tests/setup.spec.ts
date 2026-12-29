import { test, expect } from "@playwright/test";

for (const width of [1440, 390]) {
  test("Learning setup " + width, async ({ page, context }) => {
    await page.setViewportSize({ width, height: width === 390 ? 844 : 940 });
    const capture = async (name: string) => {
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(() => document.documentElement.scrollWidth),
      ).toBe(width);
      await page.screenshot({
        path: "../../.runtime/qa/" + name + "-" + width + ".png",
        fullPage: true,
      });
    };
    await page.goto("/");
    await capture("home");
    await page.getByText("Concept gap", { exact: true }).click();
    await expect(page.locator(".suggest")).toContainText("PersonaClass");
    await page.locator(".hero").getByRole("link", { name: "Start Learning" }).click();
    await page.getByText("Biology", { exact: true }).click();
    await page.getByText("हिन्दी", { exact: true }).click();
    await capture("workspace");
    await expect(page.getByRole("radio", { name: /^हिन्दी/ })).toBeChecked();
    const submit = page.locator("form .solid");
    for (const name of ["Biology", "Mathematics"]) {
      if (name === "Mathematics") await page.getByText("Mathematics", { exact: true }).click();
      const response = page.waitForResponse(
        (r) =>
          r.url().endsWith("/api/material") && r.request().method() === "POST",
      );
      await submit.click();
      const data = await (await response).json();
      expect(Object.keys(data).sort()).toEqual([
        "language",
        "page_count",
        "title",
      ]);
      expect(data.language).toBe("hi");
      await expect(page.locator(".success")).toContainText(name);
      expect(
        (await context.cookies()).some(
          (c) => c.name === "bb_material" && c.httpOnly,
        ),
      ).toBeTruthy();
    }
    await page.getByText("Paste text").click();
    await page.getByText("Hinglish", { exact: true }).click();
    await page.getByLabel("Lesson title").fill("Practice");
    await page.locator("textarea").fill("a".repeat(70));
    await submit.click();
    await expect(page.locator(".error")).toContainText("Inadequate");
    await page
      .locator("textarea")
      .fill(
        "A selectively permeable membrane lets some substances cross while blocking others.",
      );
    await submit.click();
    await expect(page.locator(".success")).toContainText("Hinglish");
    await page.getByText("Upload PDF").click();
    await page.locator("input[type=file]").setInputFiles({
      name: "bad.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("invalid"),
    });
    await submit.click();
    await expect(page.locator(".error")).toContainText("Expected a PDF");
    await page.getByText("English", { exact: true }).click();
    const source = await context.newPage();
    await source.setContent(
      "<p>Water passes through the selective membrane. Sugar particles remain on their original side of the membrane.</p>",
    );
    const pdf = await source.pdf();
    await source.close();
    await page.locator("input[type=file]").setInputFiles({
      name: "sample.pdf",
      mimeType: "application/pdf",
      buffer: pdf,
    });
    await submit.click();
    await expect(page.locator(".success")).toContainText("Uploaded PDF");
  });
}

test("Keyboard navigation and network recovery", async ({ page }) => {
  await page.goto("/");
  await page.locator("nav").getByText("Languages").press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.locator("nav").getByText("Start Learning").press("Enter");
  await page.locator("form .solid").press("Enter");
  await expect(page.locator(".error")).toContainText("Select Biology");
  await page.getByText("Biology", { exact: true }).click();
  await page.route("**/api/material", (route) => route.abort(), { times: 1 });
  await page.locator("form .solid").press("Enter");
  await expect(page.locator(".error")).toContainText("retry");
  await page.locator("form .solid").press("Enter");
  await expect(page.locator(".success")).toContainText("Biology");
});
