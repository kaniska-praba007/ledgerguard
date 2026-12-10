import { setRequestLocale } from "next-intl/server";
import { HomeRouter } from "@/components/session/HomeRouter";

/** "/" opens the signed-in person's own home, or the start screen. */
export default async function RootPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <HomeRouter />;
}
