import { candidates } from "./flags";
import Workspace from "./workspace";
export default async function Learn({
  searchParams,
}: {
  searchParams: Promise<{ demo?: string }>;
}) {
  return (
    <Workspace candidates={candidates} demo={(await searchParams).demo === "1"} />
  );
}
