import { DeskShell } from "@/components/story/DeskShell";

/** The bookkeeper's screens: Tamil by default, GST terms in English. */
export default function DeskLayout({ children }: { children: React.ReactNode }) {
  return <DeskShell role="bookkeeper">{children}</DeskShell>;
}
