import { setRequestLocale } from "next-intl/server";
import { LandingScreen } from "@/components/session/LandingScreen";

/** "/[locale]" serves the three-door landing page. */
export default async function RootPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <LandingScreen />;
}
