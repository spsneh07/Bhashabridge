import { candidates } from "../learn/flags";
import Workspace from "../learn/workspace";

export const dynamic = "force-dynamic";

export default function Pilot() {
  return <Workspace candidates={candidates} demo={false} pilot />;
}
