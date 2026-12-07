import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { BillDetailClient } from "@/components/BillDetailClient";

export default async function BillDetailPage({
  params,
}: {
  params: Promise<{ locale: string; id: string }>;
}) {
  const { locale, id } = await params;
  setRequestLocale(locale);

  const documentId = Number(id);
  if (!Number.isInteger(documentId) || documentId <= 0) {
    notFound();
  }

  return <BillDetailClient documentId={documentId} />;
}
