import { setRequestLocale } from "next-intl/server";
import { UploadClient } from "@/components/UploadClient";

export default async function UploadPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);

  return <UploadClient />;
}
