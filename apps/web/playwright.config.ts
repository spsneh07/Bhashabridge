import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig } from "@playwright/test";
mkdirSync(resolve(process.cwd(), "../../.runtime/qa"), { recursive: true });
export default defineConfig({
  use: { channel: "chrome", baseURL: process.env.PLAYWRIGHT_BASE_URL || "http://127.0.0.1:3000" },
  testDir: "tests",
  workers: 1,
});
