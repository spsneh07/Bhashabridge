import { test, expect } from "@playwright/test";
import { NextRequest } from "next/server";

test("refresh updates both downstream and browser cookies", async () => {
  const original = global.fetch;
  const env = process.env;
  process.env = {
    ...env,
    NEXT_PUBLIC_SUPABASE_URL: "https://fixture.supabase.co",
    NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: "fixture",
  };
  const encode = (value: unknown) =>
    Buffer.from(JSON.stringify(value)).toString("base64url");
  const name = "sb-fixture-auth-token";
  const old =
    "base64-" +
    encode({
      access_token: "expired",
      refresh_token: "previous",
      expires_at: 1,
      user: { id: "fixture" },
    });
  const request = new NextRequest("http://localhost/learn", {
    headers: { cookie: name + "=" + old + "; bb_language=hi" },
  });
  let refreshed = false;
  try {
    global.fetch = async (input) => {
      if (String(input).includes("/token?grant_type=refresh_token")) {
        refreshed = true;
        return Response.json({
          access_token: [
            encode({ alg: "HS256" }),
            encode({ exp: Math.floor(Date.now() / 1000) + 3600 }),
            "AAAA",
          ].join("."),
          refresh_token: "renewed",
          expires_in: 3600,
          user: { id: "fixture" },
        });
      }
      return Response.json({ id: "fixture" });
    };
    const { updateSession } = await import("../utils/supabase/middleware");
    const result = await updateSession(request);
    expect(refreshed).toBeTruthy();
    const value = result.cookies.get(name)?.value;
    expect(value).toBeTruthy();
    expect(value).not.toBe(old);
    expect(request.cookies.get(name)?.value).toBe(value);
    expect(request.cookies.get("bb_language")?.value).toBe("hi");
    expect(result.headers.get("cache-control")).toContain("no-store");
  } finally {
    global.fetch = original;
    process.env = env;
  }
});
