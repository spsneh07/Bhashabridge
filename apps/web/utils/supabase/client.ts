import { createBrowserClient } from "@supabase/ssr";
import { credentials } from "./config";

export const createClient = () => createBrowserClient(...credentials());
