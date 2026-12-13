import { AppHeader } from "@/components/AppHeader";
import { MascotSurface } from "@/components/story/KaavalMascot";

/** The bill list, upload and bill detail screens (wired to the real API). */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <MascotSurface mode="head-only">
      <AppHeader />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        {children}
      </main>
    </MascotSurface>
  );
}
