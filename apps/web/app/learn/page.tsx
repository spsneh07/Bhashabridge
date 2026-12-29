import { cookies } from "next/headers";
import { candidates, providerFreeLocal } from "./flags";
import Workspace from "./workspace";
export default async function Learn({
  searchParams,
}: {
  searchParams: Promise<{ demo?: string }>;
}) {
  return (
    <Workspace
      hasMaterial={(await cookies()).has("bb_material")}
      candidates={candidates}
      providerFreeLocal={providerFreeLocal}
      demo={(await searchParams).demo === "1"}
    />
  );
}
