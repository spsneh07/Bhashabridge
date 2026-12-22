export const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
export const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY;

export function credentials(): [string, string] {
  if (!url || !key) throw new Error("Missing Supabase public configuration");
  return [url, key];
}
