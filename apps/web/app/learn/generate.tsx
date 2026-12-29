"use client";
import { useRef, useState } from "react";
import type { Receipt } from "./api";
import { Button, Feedback } from "../ui";
import { request, explanation } from "./check/request";
export function Generate({
  receipt,
  upload,
}: {
  receipt: Receipt;
  upload: boolean;
}) {
  const pending = useRef(false);
  const [busy, set] = useState(false),
    [error, warn] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (pending.current) return;
    const form = new FormData(e.currentTarget);
    pending.current = true;
    set(true);
    warn("");
    try {
      await request({
        action: "create",
        id: receipt.id,
        page: Number(form.get("page") || 1),
        concept: String(form.get("concept") || ""),
      });
      window.location.replace("/learn/check");
    } catch (code) {
      warn(explanation(code, receipt.language, false, "setup"));
      pending.current = false;
      set(false);
    }
  }
  return (
    <form className="panel mt-6" onSubmit={submit}>
      <fieldset disabled={busy}>
        {upload && (
          <>
            <label>
              Topic to assess
              <input
                required
                name="concept"
                maxLength={100}
                placeholder="Describe one idea from your source"
              />
            </label>
            <label>
              Page number (1–{receipt.page_count})
              <input
                required
                name="page"
                type="number"
                defaultValue={1}
                min={1}
                max={receipt.page_count}
              />
            </label>
            <small>
              Choose a readable page with at most 12,000 characters.
            </small>
          </>
        )}
        <p>
          Gemini reviews sample material and responses. Omit personal details.
          Saved answers are available on this browser for up to an hour.
        </p>
        <Button className="mt-4">Generate BridgeCheck</Button>
        {busy && (
          <Feedback state="loading">
            <strong>Preparing your questions…</strong>
            <small>
              Generating your initial scenario from the selected material. No
              answers have been submitted yet.
            </small>
          </Feedback>
        )}
        {error && (
          <Feedback state="error">
            {error}{" "}
            <a className="underline" href="/learn/resume">
              Resume
            </a>
          </Feedback>
        )}
      </fieldset>
    </form>
  );
}
