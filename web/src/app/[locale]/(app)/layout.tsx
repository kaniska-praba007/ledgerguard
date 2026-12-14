import { DeskShell } from "@/components/story/DeskShell";

/** The bill list, upload and bill detail screens using the shared DeskShell chrome. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <DeskShell role="bookkeeper" guardRole={false}>
      {children}
    </DeskShell>
  );
}
