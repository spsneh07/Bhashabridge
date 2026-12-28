import OfflineDemo from "./offline-demo";
import { connection } from "next/server";
import { restrictedDemo } from "../../demo-mode";

export default async function OfflineDemoPage() {
  await connection();
  return <OfflineDemo restricted={restrictedDemo()} />;
}
