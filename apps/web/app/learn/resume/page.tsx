"use client";
import { useEffect, useState } from "react";
import { Feedback } from "../../ui";
import { explanation, protectHistory, readFailure } from "../check/request";

export default function Resume() {
  const [error, warn] = useState("");
  useEffect(protectHistory, []);
  useEffect(() => {
    let active = true;
    async function restore() {
      try {
        const response = await fetch("/api/resume", {
          cache: "no-store",
          signal: AbortSignal.timeout(20000),
        });
        if (!response.ok) throw await readFailure(response);
        const { destination } = await response.json();
        if (destination === "setup") {
          if (active) window.location.replace("/learn");
          return;
        }
        if (destination !== "check" && destination !== "lesson") throw Error();
        if (active) window.location.replace("/learn/" + destination);
      } catch (e) {
        if (active) warn(explanation(e));
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, []);
  return (
    <section className="wrap focusMode check">
      {error ? (
        <Feedback state="error">
          {error} <a href="/learn/resume">Retry</a> ·{" "}
          <a href="/learn">Set up a check</a>
        </Feedback>
      ) : (
        <Feedback state="loading">Restoring your session…</Feedback>
      )}
    </section>
  );
}
