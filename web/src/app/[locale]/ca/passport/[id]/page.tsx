import { setRequestLocale } from "next-intl/server";
import { PassportScreen } from "@/components/story/PassportScreen";

export default async function PassportPage({ params }: { params: Promise<{ locale: string; id: string }> }) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  return <PassportScreen passportId={decodeURIComponent(id)} />;
}
