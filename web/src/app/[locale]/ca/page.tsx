import { setRequestLocale } from "next-intl/server";
import { PassportScreen } from "@/components/story/PassportScreen";

/** The CA's home. One sample client for now; the cross-client workspace arrives in P4. */
export default async function CaHomePage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <PassportScreen />;
}
