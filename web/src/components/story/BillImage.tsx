import { cn } from "cn";
import { SampleMark } from "./SampleMark";

/**
 * The stored original of a bill, shown small. The sample bills are synthetic HTML renderings
 * (no scripts), framed with an empty sandbox so nothing in them can run.
 */
export function BillImage({
  src,
  title,
  className,
  height = 220,
}: {
  src: string;
  title: string;
  className?: string;
  height?: number;
}) {
  const scale = 0.42;
  return (
    <figure className={cn("relative overflow-hidden border border-ink/15 bg-white", className)} style={{ height }}>
      <iframe
        src={src}
        title={title}
        sandbox=""
        loading="lazy"
        tabIndex={-1}
        className="pointer-events-none origin-top-left border-0"
        style={{ width: `${100 / scale}%`, height: height / scale, transform: `scale(${scale})` }}
      />
      <SampleMark className="absolute top-1.5 right-1.5 bg-white text-ink" />
    </figure>
  );
}
