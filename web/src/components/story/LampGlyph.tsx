import { cn } from "cn";

/** Kanakku Kaaval's mark: a small brass lamp (agal vilakku). No face, never a mascot (R9 §1). */
export function LampGlyph({ className, lit = true }: { className?: string; lit?: boolean }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={cn("size-6", className)}>
      {lit && (
        <path
          d="M16 3c2.6 3.4 3.6 5.8 3.6 7.6a3.6 3.6 0 0 1-7.2 0C12.4 8.8 13.4 6.4 16 3Z"
          fill="#e9a23b"
        />
      )}
      {lit && <path d="M16 7.5c1 1.6 1.4 2.6 1.4 3.3a1.4 1.4 0 0 1-2.8 0c0-.7.4-1.7 1.4-3.3Z" fill="#fff3c4" />}
      <path
        d="M3.5 16.5h25c-.6 5.8-5.9 10-12.5 10S4.1 22.3 3.5 16.5Z"
        fill="var(--brass)"
      />
      <path d="M3.5 16.5h25" stroke="var(--bahi-deep)" strokeWidth="1.2" strokeLinecap="round" />
      <path d="M11 26.2 9.5 29h13L21 26.2" fill="var(--brass)" />
    </svg>
  );
}
