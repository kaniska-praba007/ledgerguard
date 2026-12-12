import { setRequestLocale } from "next-intl/server";
import { ConnectionsScreen } from "@/components/story/ConnectionsScreen";

export default async function ConnectionsPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <ConnectionsScreen />;
}
