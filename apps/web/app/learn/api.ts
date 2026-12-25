export const languages = { en: "English", hi: "हिन्दी", hinglish: "Hinglish" };
export type Language = keyof typeof languages;
export type Material =
  | { kind: "biology" | "math" | "physics" | "chemistry" }
  | { kind: "text"; title: string; text: string }
  | { kind: "pdf"; file: File };
export type Receipt = {
  id: string;
  title: string;
  page_count: number;
  language: Language;
};
export type BackendReceipt = Omit<Receipt, "language" | "id"> & {
  material_key: string;
  origin: string;
  document_id: string;
};
export async function prepare(
  input: Material,
  language: Language,
): Promise<Receipt> {
  const body = new FormData();
  body.set("kind", input.kind);
  body.set("language", language);
  if (input.kind === "pdf") body.set("file", input.file);
  if (input.kind === "text") {
    body.set("title", input.title);
    body.set("text", input.text);
  }
  const response = await fetch("/api/material", {
    method: "POST",
    body,
    signal: AbortSignal.timeout(30000),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return { ...data, id: response.headers.get("X-Setup-Id") };
}
