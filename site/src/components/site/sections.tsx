import { useEffect, useState } from "react";
import { ChevronDown, MapPin } from "lucide-react";

import { BARBERS, HOURS_GROUP, LANGS, SERVICES, SHOP } from "@/content";
import { tallinnNow, useStatus } from "@/hooks/use-status";
import { useLang } from "@/lang";
import { cn } from "@/lib/utils";
import { BookButton, PoleMark, SECONDARY, SectionTitle, StatusLine, Ticket, price } from "./parts";

const WRAP = "mx-auto w-full max-w-6xl px-4 sm:px-6 lg:px-8";
// Light sections share one background, so each one only pads its top. The one before a navy band pads both.
const TOP = "pt-14 md:pt-24";
const SECTION = "py-14 md:py-24";
const FOCUS = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue";

export function DemoBar() {
  const { t } = useLang();
  return (
    <div className="bg-blue text-cream">
      <p className={cn(WRAP, "py-2 text-sm leading-5")}>
        {t.demoBar}{" "}
        <a
          href={SHOP.contact}
          target="_blank"
          rel="noopener noreferrer"
          className="whitespace-nowrap font-semibold underline decoration-cream/50 underline-offset-4 transition-colors hover:decoration-cream focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cream"
        >
          {t.demoLink}
        </a>
      </p>
    </div>
  );
}

function LangSwitch() {
  const { lang, setLang, t } = useLang();
  return (
    <div role="group" aria-label={t.langLabel} className="flex rounded-[10px] bg-raised p-0.5">
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={lang === l}
          onClick={() => setLang(l)}
          className={cn(
            "h-8 rounded-lg px-2.5 text-[13px] font-medium uppercase transition-colors duration-150 ease-out",
            FOCUS,
            lang === l ? "bg-white text-ink shadow-[0_1px_2px_rgb(29_43_69/0.12)]" : "text-ink-2 hover:text-ink",
          )}
        >
          {l}
        </button>
      ))}
    </div>
  );
}

export function Header() {
  const { t } = useLang();
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-page">
      <div className={cn(WRAP, "flex h-16 items-center gap-8")}>
        <a href="#top" className={cn("flex items-center gap-2.5 rounded-sm font-display text-[28px] font-semibold leading-none", FOCUS)}>
          <PoleMark />
          North Cut
        </a>
        <nav aria-label="Menu" className="hidden gap-6 text-[15px] font-medium text-ink-2 md:flex">
          <a href="#prices" className={cn("rounded-sm transition-colors hover:text-ink", FOCUS)}>{t.nav.prices}</a>
          <a href="#barbers" className={cn("rounded-sm transition-colors hover:text-ink", FOCUS)}>{t.nav.barbers}</a>
          <a href="#visit" className={cn("rounded-sm transition-colors hover:text-ink", FOCUS)}>{t.nav.visit}</a>
        </nav>
        <div className="ml-auto flex items-center gap-3">
          <LangSwitch />
          <BookButton size="sm" className="hidden md:inline-flex" />
        </div>
      </div>
    </header>
  );
}

export function Hero() {
  const { t } = useLang();
  const status = useStatus();
  return (
    <section id="top" className="border-b border-line">
      <div
        className={cn(
          WRAP,
          "grid items-center gap-12 pb-12 pt-10 md:grid-cols-2 md:gap-16 md:py-24",
        )}
      >
        <div className="rise">
          <StatusLine status={status} />
          <h1 className="mt-5 font-display text-[56px] font-semibold leading-[0.95] text-balance md:text-[88px]">{t.hero.title}</h1>
          <p className="mt-6 max-w-[34rem] text-lg leading-7 text-ink-2 md:text-xl md:leading-8">{t.hero.lead}</p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <BookButton id="hero-book" size="lg" />
            <a href="#prices" className={SECONDARY}>
              {t.hero.prices}
            </a>
          </div>
        </div>
        <figure className="rise w-full max-w-[30rem] justify-self-center [animation-delay:80ms] md:justify-self-end">
          <div className="-rotate-2 drop-shadow-[0_24px_28px_rgb(19_29_49/0.22)]">
            <Ticket />
          </div>
          <figcaption className="mt-5 text-sm text-ink-3">{t.hero.ticket}</figcaption>
        </figure>
      </div>
    </section>
  );
}

export function Prices() {
  const { t, lang } = useLang();
  return (
    <section id="prices">
      <div className={cn(WRAP, TOP, "grid gap-8 md:grid-cols-[minmax(0,1fr)_minmax(0,1.75fr)] md:gap-16")}>
        <div>
          <SectionTitle>{t.prices.title}</SectionTitle>
          <p className="mt-4 max-w-[28ch] leading-7 text-ink-2">{t.prices.note}</p>
        </div>
        <ul className="border-t border-line">
          {SERVICES.map((s) => (
            <li key={s.id} className="border-b border-line py-5">
              <div className="flex items-baseline gap-3">
                <h3 className="text-lg font-medium leading-6">{s.name[lang]}</h3>
                <span aria-hidden className="min-w-8 flex-1 border-b border-dotted border-ink/30" />
                <span className="font-display text-[40px] font-semibold leading-none tabular-nums">{price(lang, s.price)}</span>
              </div>
              <p className="mt-1 flex flex-wrap gap-x-3 text-[15px] leading-6 text-ink-2">
                <span>{s.desc[lang]}</span>
                <span className="tabular-nums text-ink-3">
                  {s.min} {t.prices.min}
                </span>
              </p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export function Barbers() {
  const { t, lang } = useLang();
  return (
    <section id="barbers">
      <div className={cn(WRAP, SECTION)}>
        <div className="flex flex-wrap items-end justify-between gap-x-12 gap-y-3">
          <SectionTitle>{t.barbers.title}</SectionTitle>
          <p className="max-w-[36ch] leading-7 text-ink-2">{t.barbers.note}</p>
        </div>
        <ul className="mt-8 grid border-t border-line md:mt-10 md:grid-cols-3">
          {BARBERS.map((b, i) => (
            <li
              key={b.id}
              className={cn(
                "border-b border-line py-6 md:border-b-0 md:pb-2 md:pt-8",
                i > 0 && "md:border-l md:pl-8",
                i < BARBERS.length - 1 && "md:pr-8",
              )}
            >
              <h3 className="font-display text-[40px] font-semibold leading-none">{b.name}</h3>
              <p className="mt-2 text-[15px] font-medium text-ink-2">{b.role[lang]}</p>
              <p className="mt-4 leading-7">{b.bio[lang]}</p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export function HowTo() {
  const { t, lang } = useLang();
  return (
    <section id="how" className="bg-navy text-cream">
      <div className={cn(WRAP, SECTION, "grid items-center gap-12 md:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)] md:gap-16")}>
        <div>
          <SectionTitle>{t.how.title}</SectionTitle>
          <ol className="mt-8 space-y-5">
            {t.how.steps.map((s, i) => (
              <li key={i} className="grid grid-cols-[2rem_minmax(0,1fr)] items-baseline gap-3">
                <span aria-hidden className="font-display text-[32px] font-semibold leading-none tabular-nums text-cream-3">
                  {i + 1}
                </span>
                <p className="text-lg leading-7">{s}</p>
              </li>
            ))}
          </ol>
          <p className="mt-6 pl-11 leading-7 text-cream-2">{t.how.note}</p>
          <BookButton size="lg" className="mt-8" />
        </div>
        <div className="mx-auto w-[16.5rem] overflow-hidden rounded-[40px] border-[10px] border-[#0d1422] bg-[#efeff4] shadow-[0_24px_48px_-8px_rgb(5_10_20/0.5)] md:w-72">
          <img src={`./shots/${lang}-confirm.webp`} alt={t.how.alt} width={390} height={780} loading="lazy" className="block h-auto w-full" />
        </div>
      </div>
    </section>
  );
}

export function Reviews() {
  const { t } = useLang();
  const [first, ...rest] = t.reviews.items;
  const [open, close] = t.reviews.quote;
  return (
    <section id="reviews">
      <div className={cn(WRAP, TOP)}>
        <SectionTitle>{t.reviews.title}</SectionTitle>
        <figure className="mt-8 md:mt-10">
          <blockquote className="max-w-[42rem] font-display text-[36px] font-semibold leading-[1.05] text-balance md:text-[48px]">
            {open}
            {first.text}
            {close}
          </blockquote>
          <figcaption className="mt-4 text-[15px] font-medium text-ink-2">{first.name}</figcaption>
        </figure>
        <ul className="mt-10 gap-x-10 border-t border-line sm:columns-2 lg:columns-3">
          {rest.map((r) => (
            <li key={r.name} className="break-inside-avoid border-b border-line py-5">
              <figure>
                <blockquote className="leading-7">{r.text}</blockquote>
                <figcaption className="mt-2 text-sm font-medium text-ink-3">{r.name}</figcaption>
              </figure>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

export function Visit() {
  const { t } = useLang();
  const status = useStatus();
  const today = HOURS_GROUP[tallinnNow().day];
  return (
    <section id="visit">
      <div className={cn(WRAP, TOP, "grid gap-10 md:grid-cols-2 md:gap-16")}>
        <div>
          <SectionTitle>{t.visit.title}</SectionTitle>
          <p className="mt-8 font-display text-[40px] font-semibold leading-none">{SHOP.address}</p>
          <StatusLine status={status} className="mt-3" />
          <dl className="mt-8 border-t border-line">
            {t.visit.hours.map(([days, time], i) => (
              <div
                key={days}
                className={cn("flex h-12 items-center justify-between border-b border-line", i === today ? "font-medium" : "text-ink-2")}
              >
                <dt className="flex items-baseline gap-3">
                  {days}
                  {i === today && <span className="text-sm font-normal text-ink-3">{t.visit.today}</span>}
                </dt>
                <dd className="tabular-nums">{time}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-sm tabular-nums text-ink-3">{t.visit.brk}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a href={SHOP.route} target="_blank" rel="noopener noreferrer" className={SECONDARY}>
              <MapPin aria-hidden strokeWidth={1.5} className="size-[18px] text-ink-3" />
              {t.visit.route}
            </a>
            <BookButton size="lg" />
          </div>
        </div>
        <div className="min-h-80 overflow-hidden rounded-2xl bg-raised md:min-h-[28rem]">
          <iframe
            title={t.visit.map}
            src={SHOP.map}
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
            className="h-full min-h-80 w-full border-0 grayscale-[.6] md:min-h-[28rem]"
          />
        </div>
      </div>
    </section>
  );
}

export function Faq() {
  const { t } = useLang();
  return (
    <section id="faq">
      <div className={cn(WRAP, SECTION, "grid gap-8 md:grid-cols-[minmax(0,1fr)_minmax(0,1.75fr)] md:gap-16")}>
        <SectionTitle>{t.faq.title}</SectionTitle>
        <div className="border-t border-line">
          {t.faq.items.map((item) => (
            <details key={item.q} name="faq" className="group border-b border-line">
              <summary
                className={cn(
                  "flex cursor-pointer list-none items-center justify-between gap-4 rounded-sm py-5 text-lg font-medium leading-6 [&::-webkit-details-marker]:hidden",
                  FOCUS,
                )}
              >
                {item.q}
                <ChevronDown
                  aria-hidden
                  strokeWidth={1.5}
                  className="size-[18px] shrink-0 text-ink-3 transition-transform duration-200 ease-out group-open:rotate-180"
                />
              </summary>
              <p className="max-w-[60ch] pb-5 leading-7 text-ink-2">{item.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  const { t } = useLang();
  return (
    <footer className="bg-navy-deep pb-24 text-cream md:pb-0">
      <div className={cn(WRAP, "grid gap-8 py-12 md:grid-cols-2 md:items-end md:gap-16")}>
        <div>
          <p className="flex items-center gap-2.5 font-display text-[28px] font-semibold leading-none">
            <PoleMark />
            {SHOP.name}
          </p>
          <p className="mt-3 text-cream-2">{SHOP.address}</p>
        </div>
        <div className="max-w-md text-sm leading-6 text-cream-3 md:justify-self-end">
          <p>{t.footer.demo}</p>
          <p className="mt-2">
            {t.footer.credit} {t.footer.author},{" "}
            <a
              href={SHOP.contact}
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-cream underline decoration-cream/40 underline-offset-4 transition-colors hover:decoration-cream focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cream"
            >
              {SHOP.handle}
            </a>
          </p>
        </div>
      </div>
    </footer>
  );
}

/** Phone-only booking bar that appears once the hero button has scrolled away. */
export function StickyBook() {
  const [show, setShow] = useState(false);
  useEffect(() => {
    const target = document.getElementById("hero-book");
    if (!target) return;
    const io = new IntersectionObserver(([e]) => setShow(!e.isIntersecting && e.boundingClientRect.top < 0));
    io.observe(target);
    return () => io.disconnect();
  }, []);
  return (
    <div
      inert={!show}
      className={cn(
        "fixed inset-x-0 bottom-0 z-40 border-t border-line bg-white p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] transition-[transform,opacity] duration-300 ease-out md:hidden",
        show ? "translate-y-0 opacity-100" : "translate-y-full opacity-0",
      )}
    >
      <BookButton size="lg" className="w-full" />
    </div>
  );
}
