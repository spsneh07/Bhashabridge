import { createServerClient } from "@supabase/ssr";
import type { cookies } from "next/headers";
import { credentials } from "./config";

export const createClient = (store: Awaited<ReturnType<typeof cookies>>) =>
  createServerClient(...credentials(), {
    cookies: {
      getAll: () => store.getAll(),
      setAll(changes) {
        try {
          for (const { name, value, options } of changes)
            store.set(name, value, options);
        } catch (error) {
          // The proxy persists refreshes for read-only Server Components.
          if (!(
            error instanceof Error &&
            error.message.includes("Cookies can only be modified")
          ))
            throw error;
        }
      },
    },
  });
