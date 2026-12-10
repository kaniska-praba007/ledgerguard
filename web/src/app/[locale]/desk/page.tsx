import { setRequestLocale } from "next-intl/server";
import { UploadsScreen } from "@/components/story/UploadsScreen";

/** The bookkeeper's home (work queue and checklist arrive in P4; uploads for now). */
export default async function DeskPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <UploadsScreen />;
}
