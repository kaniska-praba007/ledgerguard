import { DeskShell } from "@/components/story/DeskShell";

/** The CA's screens: desktop, English by default. */
export default function CaLayout({ children }: { children: React.ReactNode }) {
  return <DeskShell role="ca">{children}</DeskShell>;
}
