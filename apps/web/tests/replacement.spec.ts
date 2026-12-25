import { test, expect } from "@playwright/test";
import { NextRequest, NextResponse } from "next/server";
import { register, type Setup } from "../app/api/gateway";

for (const status of [200, 409, 503]) {
  test(`atomic replacement returns ${status} without a second mutation`, async () => {
    const original = global.fetch;
    const token = process.env.BRIDGE_GATEWAY_TOKEN;
    const response = NextResponse.json({});
    let calls = 0;
    try {
      process.env.BRIDGE_GATEWAY_TOKEN = "offline";
      global.fetch = async (url, init) => {
        calls++;
        expect(String(url)).not.toContain("old-secret");
        expect(init?.method).toBe("POST");
        const headers = new Headers(init?.headers);
        expect(headers.get("X-Workspace-Key")).toBe("old-secret");
        expect(headers.get("X-Material-Key")).toBe("material");
        expect(JSON.parse(String(init?.body))).toEqual({ language: "en", previous_revision: 7 });
        return Response.json({ handle: "new", id: "id" }, { status });
      };
      const result = register(new NextRequest("http://localhost/"), response,
        { key: "material", language: "en" }, { key: "old-secret", revision: 7 } as Setup);
      if (status === 200) await result;
      else await expect(result).rejects.toMatchObject({ status });
      expect(response.cookies.get("bb_material")?.value).toBe(status === 200 ? "new" : undefined);
      expect(calls).toBe(1);
    } finally {
      global.fetch = original;
      if (token === undefined) delete process.env.BRIDGE_GATEWAY_TOKEN;
      else process.env.BRIDGE_GATEWAY_TOKEN = token;
    }
  });
}
