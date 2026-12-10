import { DeskShell } from "@/components/story/DeskShell";

/** Prakash's screens (C2): desktop, English by default. */
export default function CaLayout({ children }: { children: React.ReactNode }) {
  return <DeskShell persona="ca">{children}</DeskShell>;
}
