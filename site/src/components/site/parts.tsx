import type { ComponentProps, ReactNode } from "react";
import { SAMPLE, SERVICES, SHOP } from "@/content";
import { nextOpenDay, statusText, type Status } from "@/hooks/use-status";
import { useLang } from "@/lang";
import { cn } from "@/lib/utils";

const MARK =
  "repeating-linear-gradient(-50deg, var(--red) 0 4px, var(--cream) 4px 6px, var(--blue) 6px 10px, var(--cream) 10px 12px)";
const STUB =
  "repeating-linear-gradient(135deg, var(--red) 0 12px, var(--cream) 12px 24px, var(--blue) 24px 36px, var(--cream) 36px 48px)";

/** The striped pole in the logo. The stripe appears only here and on the ticket stub. */
export function PoleMark({ className }: { className?: string }) {
  return (
    <span aria-hidden className={cn("inline-block h-7 w-2.5 shrink-0 rounded-full", className)} style={{ backgroundImage: MARK }} />
  );
}

const SIZE = {
  sm: "h-9 px-4 text-sm",
  md: "h-11 px-5 text-[15px]",
  lg: "h-12 px-6 text-base",
};

/** Every booking button opens the Telegram bot. */
export function BookButton({
  size = "md",
  className,
  children,
  ...rest
}: ComponentProps<"a"> & { size?: keyof typeof SIZE }) {
  const { t } = useLang();
  return (
    <a
      href={SHOP.bot}
      target="_blank"
      rel="noopener noreferrer"
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap rounded-[10px] bg-red font-semibold text-white",
        "shadow-[inset_0_1px_0_rgb(255_255_255/0.14)] transition-[background-color,transform] duration-150 ease-out",
        "hover:bg-red-deep active:scale-[0.98] focus-visible:outline-none focus-visible:shadow-[0_0_0_2px_#fff,0_0_0_4px_var(--blue)]",
        SIZE[size],
        className,
      )}
      {...rest}
    >
      {children ?? t.book}
    </a>
  );
}

/** Quiet secondary action next to a booking button. */
export const SECONDARY =
  "inline-flex h-12 items-center justify-center gap-2 whitespace-nowrap rounded-[10px] border border-line bg-white px-5 font-medium text-ink transition-colors duration-150 ease-out hover:bg-raised focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue";

export function StatusLine({ status, className }: { status: Status; className?: string }) {
  const { t } = useLang();
  return (
    <p className={cn("inline-flex items-center gap-2 text-[15px] font-medium", className)}>
      <span aria-hidden className={cn("size-2 rounded-full", status.open ? "bg-ok" : "bg-shut")} />
      {statusText(t, status)}
    </p>
  );
}

export function SectionTitle({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <h2 className={cn("font-display text-[44px] font-semibold leading-none text-balance md:text-[56px]", className)}>
      {children}
    </h2>
  );
}

export function price(lang: string, value: number) {
  const locale = lang === "et" ? "et-EE" : lang === "ru" ? "ru-RU" : "en-IE";
  return new Intl.NumberFormat(locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(value);
}

const hhmm = (m: number) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

/** The appointment card the Mini App shows after booking: next open day, 16:00, a fade with Liis. */
export function Ticket({ className }: { className?: string }) {
  const { t, lang } = useLang();
  const service = SERVICES.find((s) => s.id === SAMPLE.service) ?? SERVICES[0];
  const date = new Intl.DateTimeFormat(t.locale, { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" }).format(
    nextOpenDay(),
  );
  return (
    <div className={cn("ticket relative flex overflow-hidden rounded-2xl bg-navy text-cream", className)}>
      <div className="min-w-0 flex-1 px-6 pb-5 pt-6 sm:px-8 sm:pb-7 sm:pt-8">
        <p className="font-display text-2xl font-semibold leading-none text-cream-2 sm:text-[28px]">{SHOP.name}</p>
        <p className="mt-5 flex items-baseline gap-3 font-display font-semibold leading-[0.9] tabular-nums">
          <span className="text-[72px] sm:text-[104px]">{hhmm(SAMPLE.start)}</span>
          <span className="text-[28px] text-cream-3 sm:text-[36px]">–{hhmm(SAMPLE.start + service.min)}</span>
        </p>
        <p className="mt-3 text-base sm:text-lg">{date.charAt(0).toUpperCase() + date.slice(1)}</p>
        <div className="mt-6 flex items-baseline justify-between gap-4 border-t border-cream/20 pt-4">
          <span className="text-[15px] text-cream-2">{t.hero.what(service.name[lang], SAMPLE.barber)}</span>
          <span className="text-lg font-semibold tabular-nums">{price(lang, service.price)}</span>
        </div>
      </div>
      <div aria-hidden className="w-9 shrink-0 border-l-2 border-dashed border-cream/45 sm:w-11" style={{ backgroundImage: STUB }} />
    </div>
  );
}
