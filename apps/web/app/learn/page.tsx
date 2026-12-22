import Workspace from "./workspace";
export default async function Learn({
  searchParams,
}: {
  searchParams: Promise<{ demo?: string }>;
}) {
  return <Workspace demo={(await searchParams).demo === "1"} />;
}
