import { DeskShell } from "@/components/story/DeskShell";

/** Lakshmi's screens (M1): desktop, Tamil with GST terms in English. */
export default function MunimLayout({ children }: { children: React.ReactNode }) {
  return <DeskShell persona="munim">{children}</DeskShell>;
}
