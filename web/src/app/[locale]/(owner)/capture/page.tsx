import { setRequestLocale } from "next-intl/server";
import { CaptureScreen } from "@/components/story/CaptureScreen";

export default async function CapturePage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ want?: string }>;
}) {
  const { locale } = await params;
  const { want } = await searchParams;
  setRequestLocale(locale);
  return <CaptureScreen wantFor={want} />;
}
