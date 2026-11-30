import type { ComponentProps } from "react";
import { Button } from "@/components/ui/button";
import { SHOP } from "@/content";
import { statusText, type Status } from "@/hooks/use-status";
import { useLang } from "@/lang";
import { cn } from "@/lib/utils";

const BAND =
  "repeating-linear-gradient(-45deg, var(--red) 0 12px, var(--cream) 12px 18px, var(--blue) 18px 30px, var(--cream) 30px 36px)";
const POLE =
  "repeating-linear-gradient(-38deg, var(--red) 0 20px, var(--cream) 20px 30px, var(--blue) 30px 50px, var(--cream) 50px 60px)";
const METAL = "linear-gradient(90deg, #4f5d75, #c9d2df 42%, #eef2f7 52%, #7d8aa1)";

/** Barber-pole stripe band, the same stub the Mini App ticket uses. */
export function Stripe({ className }: { className?: string }) {
  return <div aria-hidden className={cn("h-3 w-full", className)} style={{ backgroundImage: BAND }} />;
}

export function PoleMark({ className }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={cn("inline-block h-7 w-2.5 shrink-0 rounded-full", className)}
      style={{
        backgroundImage:
          "repeating-linear-gradient(-50deg, var(--red) 0 4px, var(--cream) 4px 6px, var(--blue) 6px 10px, var(--cream) 10px 12px)",
      }}
    />
  );
}

export function BarberPole({ className }: { className?: string }) {
  return (
    <div aria-hidden className={cn("flex-col items-center", className)}>
      <div className="h-9 w-20 rounded-t-full" style={{ background: METAL }} />
      <div className="h-3 w-24 rounded-[3px]" style={{ background: METAL }} />
      <div className="relative h-[22rem] w-[4.5rem] overflow-hidden" style={{ backgroundImage: POLE }}>
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(90deg, rgba(10,16,28,.5), rgba(10,16,28,0) 28%, rgba(255,255,255,.42) 44%, rgba(255,255,255,0) 58%, rgba(10,16,28,.55))",
          }}
        />
      </div>
      <div className="h-3 w-24 rounded-[3px]" style={{ background: METAL }} />
      <div className="h-7 w-20 rounded-b-[45%]" style={{ background: METAL }} />
    </div>
  );
}

/** Every booking button opens the Telegram bot. */
export function BookButton({ className, children, ...rest }: ComponentProps<"a">) {
  const { t } = useLang();
  return (
    <Button
      asChild
      className={cn(
        "h-11 rounded-full bg-red px-6 text-[0.95rem] font-bold text-white hover:bg-red-deep focus-visible:ring-0 focus-visible:shadow-[0_0_0_2px_#fff,0_0_0_5px_var(--blue)]",
        className,
      )}
    >
      <a href={SHOP.bot} target="_blank" rel="noopener noreferrer" {...rest}>
        {children ?? t.book}
      </a>
    </Button>
  );
}

export function StatusLine({ status, className }: { status: Status; className?: string }) {
  const { t } = useLang();
  return (
    <p className={cn("inline-flex items-center gap-2 text-sm font-semibold", className)}>
      <span aria-hidden className={cn("size-2 rounded-full", status.open ? "bg-[#41c472]" : "bg-[#e3594f]")} />
      {statusText(t, status)}
    </p>
  );
}

export function SectionTitle({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <h2 className={cn("font-display text-[clamp(3.25rem,11vw,4.75rem)] font-extrabold uppercase leading-[0.88]", className)}>
      {children}
    </h2>
  );
}

export function price(lang: string, value: number) {
  const locale = lang === "et" ? "et-EE" : lang === "ru" ? "ru-RU" : "en-IE";
  return new Intl.NumberFormat(locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(value);
}
