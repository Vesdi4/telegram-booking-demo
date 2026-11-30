import { useEffect, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { MapPin, Plus, Scissors, Star } from "lucide-react";

import CircularText from "@/components/CircularText";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/animate-ui/components/radix/accordion";
import { Highlight, HighlightItem } from "@/components/animate-ui/primitives/effects/highlight";
import { Marquee } from "@/components/ui/marquee";
import {
  MorphingDialog,
  MorphingDialogClose,
  MorphingDialogContainer,
  MorphingDialogContent,
  MorphingDialogDescription,
  MorphingDialogShape,
  MorphingDialogSubtitle,
  MorphingDialogTitle,
  MorphingDialogTrigger,
} from "@/components/ui/morphing-dialog";
import { TextLoop } from "@/components/ui/text-loop";
import { BARBERS, HOURS_GROUP, LANGS, SERVICES, SHOP, type Barber } from "@/content";
import { tallinnNow, useStatus } from "@/hooks/use-status";
import { useLang } from "@/lang";
import { cn } from "@/lib/utils";
import { BarberPole, BookButton, PoleMark, SectionTitle, StatusLine, Stripe, price } from "./parts";

const WRAP = "mx-auto w-full max-w-6xl px-4 sm:px-6";

export function DemoBar() {
  const { t } = useLang();
  return (
    <div className="bg-blue text-cream">
      <p className={cn(WRAP, "py-2 text-[0.85rem] leading-snug")}>
        {t.demoBar}{" "}
        <a href={SHOP.contact} target="_blank" rel="noopener noreferrer" className="whitespace-nowrap font-bold underline underline-offset-4">
          {t.demoLink}
        </a>
      </p>
    </div>
  );
}

function LangSwitch() {
  const { lang, setLang, t } = useLang();
  return (
    <div role="group" aria-label={t.langLabel} className="flex rounded-full bg-white/10 p-1">
      <Highlight
        value={lang}
        onValueChange={(v) => v && setLang(v as typeof lang)}
        controlledItems
        className="inset-0 rounded-full bg-cream"
        transition={{ type: "spring", stiffness: 420, damping: 36 }}
      >
        {LANGS.map((l) => (
          <HighlightItem key={l} value={l}>
            <button
              type="button"
              lang={l}
              aria-pressed={lang === l}
              className="rounded-full px-2.5 py-1 text-[0.8rem] font-bold uppercase text-cream/75 transition-colors hover:text-cream focus-visible:outline-2 focus-visible:outline-cream data-[active=true]:text-navy"
            >
              {l}
            </button>
          </HighlightItem>
        ))}
      </Highlight>
    </div>
  );
}

export function Header() {
  const { t } = useLang();
  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-navy/95 text-cream backdrop-blur">
      <div className={cn(WRAP, "flex h-16 items-center gap-4")}>
        <a href="#top" className="flex items-center gap-2.5 font-display text-[1.85rem] font-extrabold uppercase leading-none">
          <PoleMark />
          North Cut
        </a>
        <nav aria-label="Menu" className="ml-6 hidden gap-6 text-[0.95rem] font-semibold text-cream/75 md:flex">
          <a href="#prices" className="hover:text-cream">{t.nav.prices}</a>
          <a href="#barbers" className="hover:text-cream">{t.nav.barbers}</a>
          <a href="#visit" className="hover:text-cream">{t.nav.visit}</a>
        </nav>
        <div className="ml-auto flex items-center gap-3">
          <LangSwitch />
          <BookButton className="hidden h-10 md:inline-flex" />
        </div>
      </div>
    </header>
  );
}

export function Hero() {
  const { t, lang } = useLang();
  const reduce = useReducedMotion();
  const status = useStatus();
  return (
    <section id="top" className="relative overflow-hidden bg-navy text-cream">
      <div className={cn(WRAP, "grid gap-10 pb-14 pt-10 md:grid-cols-[1fr_auto] md:items-center md:pb-24 md:pt-16")}>
        <div>
          <StatusLine status={status} className="rounded-full bg-white/[0.07] px-3 py-1.5" />
          <h1 className="mt-8 md:mt-10">
            <span className="block text-lg font-semibold text-cream/75 md:text-xl">{t.hero.pre}</span>
            <span
              aria-hidden
              className="mt-2 block font-display text-[clamp(4.25rem,19vw,10.5rem)] font-extrabold uppercase leading-[0.9]"
            >
              <TextLoop
                key={lang}
                interval={2.4}
                trigger={!reduce}
                transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
                variants={{
                  initial: { y: "45%", opacity: 0 },
                  animate: { y: 0, opacity: 1 },
                  exit: { y: "-45%", opacity: 0 },
                }}
              >
                {t.hero.loop.map((w) => (
                  <span key={w}>{w}</span>
                ))}
              </TextLoop>
            </span>
            <span className="sr-only">{t.hero.loop.join(", ")}</span>
          </h1>
          <p className="mt-6 max-w-[38ch] text-lg leading-relaxed text-cream/80">{t.hero.lead}</p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <BookButton id="hero-book" className="h-12 px-7 text-base" />
            <a
              href="#prices"
              className="inline-flex h-12 items-center rounded-full border-2 border-cream/35 px-6 font-semibold transition-colors hover:border-cream focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cream"
            >
              {t.hero.prices}
            </a>
          </div>
          <p className="mt-4 text-sm text-cream/60">{t.hero.note}</p>
        </div>
        <BarberPole className="mr-6 hidden md:flex" />
      </div>
      <Stripe />
    </section>
  );
}

export function Prices() {
  const { t, lang } = useLang();
  return (
    <section id="prices" className="bg-mist">
      <div className={cn(WRAP, "grid gap-10 py-16 md:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)] md:py-24")}>
        <div>
          <SectionTitle>{t.prices.title}</SectionTitle>
          <p className="mt-4 max-w-[30ch] text-muted-foreground">{t.prices.note}</p>
          <BookButton className="mt-8 hidden md:inline-flex" />
        </div>
        <div>
          <ul className="rounded-[1.5rem] bg-white px-5 py-1 sm:px-8">
            {SERVICES.map((s) => (
              <li key={s.id} className="border-b border-navy/10 py-5 last:border-0">
                <div className="flex items-baseline gap-3">
                  <h3 className="text-lg font-bold leading-snug">{s.name[lang]}</h3>
                  <span aria-hidden className="min-w-6 flex-1 translate-y-[-0.3rem] border-b-2 border-dotted border-navy/25" />
                  <span className="font-display text-[2.6rem] font-bold leading-none">{price(lang, s.price)}</span>
                </div>
                <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted-foreground">
                  <span>{s.desc[lang]}</span>
                  <span className="rounded-full bg-mist px-2 py-0.5 text-xs font-semibold text-navy/70">
                    {s.min} {t.prices.min}
                  </span>
                </p>
              </li>
            ))}
          </ul>
          <BookButton className="mt-6 h-12 w-full text-base md:hidden" />
        </div>
      </div>
    </section>
  );
}

const TONE: Record<Barber["tone"], string> = { red: "bg-red", blue: "bg-blue", navy: "bg-navy" };

function Monogram({ barber, large }: { barber: Barber; large?: boolean }) {
  return (
    <MorphingDialogShape
      name="mono"
      className={cn(
        "grid place-items-center rounded-full text-cream shadow-[inset_0_0_0_3px_rgba(244,239,230,.35)]",
        TONE[barber.tone],
        large ? "size-24" : "size-16",
      )}
    >
      <span aria-hidden className={cn("font-display font-extrabold leading-none", large ? "text-6xl" : "text-[2.6rem]")}>
        {barber.name[0]}
      </span>
    </MorphingDialogShape>
  );
}

function BarberCard({ barber }: { barber: Barber }) {
  const { t, lang } = useLang();
  return (
    <MorphingDialog transition={{ type: "spring", bounce: 0.05, duration: 0.32 }}>
      <MorphingDialogTrigger
        ariaLabel={t.barbers.open(barber.name)}
        style={{ borderRadius: 24 }}
        className="flex h-full w-full flex-col items-start gap-5 border border-navy/10 bg-mist/70 p-6 text-left transition-colors hover:border-navy/30 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue"
      >
        <Monogram barber={barber} />
        <div>
          <MorphingDialogTitle className="font-display text-[2.6rem] font-extrabold uppercase leading-none">
            {barber.name}
          </MorphingDialogTitle>
          <MorphingDialogSubtitle className="mt-1.5 text-muted-foreground">{barber.role[lang]}</MorphingDialogSubtitle>
        </div>
        <span className="mt-auto inline-flex items-center gap-1.5 text-sm font-bold text-blue">
          <Plus className="size-4" />
          {t.barbers.more}
        </span>
      </MorphingDialogTrigger>
      <MorphingDialogContainer>
        <MorphingDialogContent style={{ borderRadius: 28 }} className="relative w-[min(92vw,28rem)] bg-white p-7 text-navy shadow-2xl sm:p-9">
          <Monogram barber={barber} large />
          <MorphingDialogTitle className="mt-6 font-display text-6xl font-extrabold uppercase leading-none">
            {barber.name}
          </MorphingDialogTitle>
          <MorphingDialogSubtitle className="mt-2 text-muted-foreground">{barber.role[lang]}</MorphingDialogSubtitle>
          <MorphingDialogDescription
            disableLayoutAnimation
            variants={{
              initial: { opacity: 0, y: 8 },
              animate: { opacity: 1, y: 0 },
              exit: { opacity: 0, y: 8 },
            }}
          >
            <p className="mt-5 text-[1.05rem] leading-relaxed">{barber.bio[lang]}</p>
            <BookButton className="mt-7 h-12 w-full text-base" />
          </MorphingDialogDescription>
          <MorphingDialogClose
            label={t.barbers.close}
            className="top-5 right-5 grid size-10 place-items-center rounded-full bg-mist text-navy hover:bg-muted focus-visible:outline-2 focus-visible:outline-blue"
          />
        </MorphingDialogContent>
      </MorphingDialogContainer>
    </MorphingDialog>
  );
}

export function Barbers() {
  const { t } = useLang();
  return (
    <section id="barbers" className="bg-white">
      <div className={cn(WRAP, "py-16 md:py-24")}>
        <div className="flex flex-wrap items-end justify-between gap-x-10 gap-y-4">
          <SectionTitle>{t.barbers.title}</SectionTitle>
          <p className="max-w-[36ch] text-muted-foreground">{t.barbers.note}</p>
        </div>
        <ul className="mt-10 grid gap-4 sm:grid-cols-3">
          {BARBERS.map((b) => (
            <li key={b.id}>
              <BarberCard barber={b} />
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
      <div className={cn(WRAP, "grid items-center gap-14 py-16 md:grid-cols-[1.25fr_1fr] md:py-24")}>
        <div>
          <SectionTitle>{t.how.title}</SectionTitle>
          <ol className="mt-10 space-y-6">
            {t.how.steps.map((s, i) => (
              <li key={i} className="flex gap-4">
                <span className="grid size-10 shrink-0 place-items-center rounded-full bg-cream font-display text-2xl font-extrabold text-navy">
                  {i + 1}
                </span>
                <p className="pt-1.5 text-lg leading-snug text-cream/90">{s}</p>
              </li>
            ))}
          </ol>
          <p className="mt-8 text-cream/65">{t.how.note}</p>
          <BookButton className="mt-8 h-12 px-7 text-base" />
        </div>
        <div className="mx-auto w-[16.5rem] rotate-2 overflow-hidden rounded-[2.6rem] border-[10px] border-[#0d1422] bg-[#efeff4] shadow-[0_40px_80px_rgba(5,10,20,.45)] md:w-[18.5rem]">
          <img src={`./shots/${lang}-confirm.webp`} alt={t.how.alt} width={390} height={780} loading="lazy" className="block h-auto w-full" />
        </div>
      </div>
    </section>
  );
}

function ReviewCard({ text, name }: { text: string; name: string }) {
  return (
    <figure className="w-[18rem] shrink-0 rounded-[1.25rem] bg-white p-5 sm:w-[21rem]">
      <div className="flex gap-0.5 text-brass" role="img" aria-label="5/5">
        {Array.from({ length: 5 }, (_, i) => (
          <Star key={i} className="size-4 fill-current" aria-hidden />
        ))}
      </div>
      <blockquote className="mt-3 text-[0.98rem] leading-relaxed">{text}</blockquote>
      <figcaption className="mt-3 text-sm font-semibold text-muted-foreground">{name}</figcaption>
    </figure>
  );
}

export function Reviews() {
  const { t } = useLang();
  const items = t.reviews.items;
  const rows = [items.slice(0, 3), items.slice(3)];
  return (
    <section id="reviews" className="bg-mist py-16 md:py-24">
      <div className={WRAP}>
        <SectionTitle>{t.reviews.title}</SectionTitle>
      </div>
      <div className="mt-10 [mask-image:linear-gradient(to_right,transparent,black_5%,black_95%,transparent)]">
        {rows.map((row, i) => (
          <Marquee key={i} data-marquee pauseOnHover reverse={i === 1} repeat={3} className={i ? "[--duration:62s]" : "[--duration:54s]"}>
            {row.map((r) => (
              <ReviewCard key={r.name} {...r} />
            ))}
          </Marquee>
        ))}
      </div>
    </section>
  );
}

export function Visit() {
  const { t } = useLang();
  const status = useStatus();
  const today = HOURS_GROUP[tallinnNow().day];
  return (
    <section id="visit" className="bg-white">
      <div className={cn(WRAP, "grid gap-10 py-16 md:grid-cols-2 md:py-24")}>
        <div>
          <SectionTitle>{t.visit.title}</SectionTitle>
          <p className="mt-8 font-display text-[2.6rem] font-bold leading-none">{SHOP.address}</p>
          <StatusLine status={status} className="mt-3" />
          <dl className="mt-8 divide-y divide-navy/10 border-y border-navy/10">
            {t.visit.hours.map(([days, time], i) => (
              <div key={days} className={cn("flex items-center justify-between py-3", i === today && "font-bold")}>
                <dt className="flex items-center gap-2">
                  {days}
                  {i === today && (
                    <span className="rounded-full bg-navy px-2 py-0.5 text-xs font-semibold text-cream">{t.visit.today}</span>
                  )}
                </dt>
                <dd>{time}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-sm text-muted-foreground">{t.visit.brk}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <a
              href={SHOP.route}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex h-12 items-center gap-2 rounded-full border-2 border-navy px-6 font-semibold transition-colors hover:bg-navy hover:text-cream focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue"
            >
              <MapPin className="size-4" aria-hidden />
              {t.visit.route}
            </a>
            <BookButton className="h-12 px-7 text-base" />
          </div>
        </div>
        <div className="min-h-[20rem] overflow-hidden rounded-[1.5rem] bg-mist">
          <iframe
            title={t.visit.map}
            src={SHOP.map}
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
            className="h-full min-h-[20rem] w-full border-0 grayscale-[.7] md:min-h-[28rem]"
          />
        </div>
      </div>
    </section>
  );
}

export function Faq() {
  const { t } = useLang();
  return (
    <section id="faq" className="bg-mist">
      <div className={cn(WRAP, "grid gap-8 py-16 md:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)] md:py-24")}>
        <SectionTitle>{t.faq.title}</SectionTitle>
        <Accordion type="single" collapsible className="rounded-[1.5rem] bg-white px-5 sm:px-8">
          {t.faq.items.map((item, i) => (
            <AccordionItem key={item.q} value={`q${i}`} className="border-navy/10">
              <AccordionTrigger className="py-5 text-base font-bold hover:no-underline sm:text-lg [&>svg]:text-navy">
                {item.q}
              </AccordionTrigger>
              <AccordionContent className="pb-5 text-[0.98rem] leading-relaxed text-navy/80">{item.a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
      </div>
    </section>
  );
}

export function Footer() {
  const { t } = useLang();
  return (
    <footer className="bg-navy-deep pb-24 text-cream md:pb-0">
      <Stripe />
      <div className={cn(WRAP, "flex flex-col gap-8 py-12 md:flex-row md:items-center md:justify-between")}>
        <div className="flex items-center gap-6">
          <CircularText
            text="NORTH CUT ★ BARBERS ★ TALLINN ★ "
            size={124}
            fontSize={14}
            fontWeight={700}
            spinDuration={28}
            onHover="slowDown"
            className="m-0 shrink-0 font-display text-cream"
          >
            <Scissors className="size-6 text-cream/80" aria-hidden />
          </CircularText>
          <div>
            <p className="font-display text-3xl font-extrabold uppercase leading-none">North Cut Barbers</p>
            <p className="mt-2 text-cream/70">{SHOP.address}</p>
          </div>
        </div>
        <div className="max-w-sm text-sm leading-relaxed text-cream/60">
          <p>{t.footer.demo}</p>
          <p className="mt-2">
            {t.footer.credit} {t.footer.author},{" "}
            <a href={SHOP.contact} target="_blank" rel="noopener noreferrer" className="font-semibold text-cream underline underline-offset-4">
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
    <AnimatePresence>
      {show && (
        <motion.div
          initial={{ y: 96 }}
          animate={{ y: 0 }}
          exit={{ y: 96 }}
          transition={{ type: "spring", stiffness: 380, damping: 34 }}
          className="fixed inset-x-0 bottom-0 z-40 border-t border-navy/10 bg-white/95 p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] backdrop-blur md:hidden"
        >
          <BookButton className="h-12 w-full text-base" />
        </motion.div>
      )}
    </AnimatePresence>
  );
}
