import { OwnerShell } from "@/components/story/OwnerShell";

/** Ramesh's screens (O1–O7): phone-first, Tamil by default. */
export default function OwnerLayout({ children }: { children: React.ReactNode }) {
  return <OwnerShell>{children}</OwnerShell>;
}
