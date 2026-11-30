import { useEffect, useState } from "react";
import { BREAK, HOURS, type Dict } from "@/content";

export type Status = {
  open: boolean;
  kind: "open" | "brk" | "today" | "tomorrow" | "day";
  time: string;
  day: number;
};

const fmt = (m: number) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
const WEEK = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

/** Weekday (0 = Sunday) and minutes after midnight in Tallinn, wherever the visitor is. */
export function tallinnNow(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Tallinn",
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(date);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "0";
  return { day: WEEK.indexOf(get("weekday")), min: (Number(get("hour")) % 24) * 60 + Number(get("minute")) };
}

/** The next open day after today in Tallinn, as a UTC-midnight Date (format it with timeZone "UTC"). */
export function nextOpenDay(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Tallinn",
    year: "numeric",
    month: "numeric",
    day: "numeric",
  }).formatToParts(date);
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value);
  for (let i = 1; i <= 7; i++) {
    const day = new Date(Date.UTC(get("year"), get("month") - 1, get("day") + i));
    if (HOURS[day.getUTCDay()]) return day;
  }
  return new Date(Date.UTC(get("year"), get("month") - 1, get("day") + 1));
}

export function getStatus(date = new Date()): Status {
  const { day, min } = tallinnNow(date);
  const today = HOURS[day];
  if (today) {
    const [opens, closes] = today;
    if (min < opens) return { open: false, kind: "today", time: fmt(opens), day };
    if (min < closes) {
      if (min >= BREAK[0] && min < BREAK[1]) return { open: false, kind: "brk", time: fmt(BREAK[1]), day };
      return { open: true, kind: "open", time: fmt(closes), day };
    }
  }
  for (let i = 1; i <= 7; i++) {
    const next = (day + i) % 7;
    const hours = HOURS[next];
    if (hours) return { open: false, kind: i === 1 ? "tomorrow" : "day", time: fmt(hours[0]), day: next };
  }
  return { open: false, kind: "day", time: "", day };
}

export function statusText(t: Dict, s: Status) {
  switch (s.kind) {
    case "open":
      return t.status.open(s.time);
    case "brk":
      return t.status.brk(s.time);
    case "today":
      return t.status.today(s.time);
    case "tomorrow":
      return t.status.tomorrow(s.time);
    default:
      return t.status.day(s.day, s.time);
  }
}

export function useStatus() {
  const [status, setStatus] = useState(() => getStatus());
  useEffect(() => {
    const id = window.setInterval(() => setStatus(getStatus()), 30_000);
    return () => window.clearInterval(id);
  }, []);
  return status;
}
