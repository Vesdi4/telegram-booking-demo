// Demo content for "North Cut Barbers". Services, prices, barbers and hours
// match docs/config.json, so the site and the Telegram booking bot agree.

export type Lang = "ru" | "et" | "en";
export const LANGS: Lang[] = ["ru", "et", "en"];
type L10n = Record<Lang, string>;

export const SHOP = {
  name: "North Cut Barbers",
  address: "Telliskivi 60, Tallinn",
  bot: "https://t.me/arseni_devbot",
  // where salon owners reach Arseni (never the bot)
  contact: "https://t.me/DevSeny",
  handle: "@DevSeny",
  route: "https://www.google.com/maps/dir/?api=1&destination=Telliskivi+60%2C+Tallinn",
  map: "https://maps.google.com/maps?q=Telliskivi%2060%2C%20Tallinn&z=15&output=embed",
};

// Opening hours in minutes after midnight, index 0 = Sunday (closed).
export const HOURS: ([number, number] | null)[] = [
  null,
  [600, 1200],
  [600, 1200],
  [600, 1200],
  [600, 1200],
  [600, 1200],
  [600, 1080],
];
export const BREAK: [number, number] = [810, 840];

export type Service = { id: string; min: number; price: number; name: L10n; desc: L10n };
export const SERVICES: Service[] = [
  {
    id: "cut", min: 45, price: 25,
    name: { ru: "Мужская стрижка", et: "Meeste juukselõikus", en: "Men's haircut" },
    desc: { ru: "Мытьё, стрижка, укладка", et: "Pesu, lõikus ja viimistlus", en: "Wash, cut and style" },
  },
  {
    id: "fade", min: 60, price: 30,
    name: { ru: "Фейд", et: "Fade-lõikus", en: "Skin fade" },
    desc: { ru: "Машинка по бокам, ножницы сверху", et: "Küljed masinaga, pealt kääridega", en: "Clipper fade, scissor top" },
  },
  {
    id: "beard", min: 30, price: 18,
    name: { ru: "Оформление бороды", et: "Habeme hooldus", en: "Beard trim" },
    desc: { ru: "Форма, контур, горячее полотенце", et: "Kuju, kontuur, kuum rätik", en: "Shape, line-up, hot towel" },
  },
  {
    id: "combo", min: 90, price: 40,
    name: { ru: "Стрижка + борода", et: "Lõikus + habe", en: "Haircut + beard" },
    desc: { ru: "Стрижка и полное оформление бороды", et: "Juukselõikus koos habeme hooldusega", en: "Full haircut and beard trim" },
  },
  {
    id: "kids", min: 30, price: 15,
    name: { ru: "Детская стрижка", et: "Lastelõikus", en: "Kids haircut" },
    desc: { ru: "До 12 лет", et: "Kuni 12 aastat", en: "Up to 12 years" },
  },
];

export type Barber = { id: string; name: string; role: L10n; bio: L10n };
export const BARBERS: Barber[] = [
  {
    id: "mark", name: "Mark",
    role: { ru: "Классика, стаж 12 лет", et: "Klassika, 12 aastat", en: "Classic cuts, 12 years" },
    bio: {
      ru: "Стрижёт с 2014 года. Любит классику: чёткий пробор, работа ножницами и никаких сюрпризов.",
      et: "Lõikab juukseid alates 2014. aastast. Armastab klassikat: korralik lahk, kääritöö ja ei mingeid üllatusi.",
      en: "Cutting hair since 2014. Loves the classics: a clean part, scissor work and no surprises.",
    },
  },
  {
    id: "liis", name: "Liis",
    role: { ru: "Фейды и текстура", et: "Fade'id ja tekstuur", en: "Fades and texture" },
    bio: {
      ru: "Фейды, кроп и текстура. Подберёт форму, которая держится без укладки.",
      et: "Fade'id, crop ja tekstuur. Leiab kuju, mis püsib ka ilma viimistluseta.",
      en: "Fades, crops and texture. Finds a shape that holds without styling.",
    },
  },
  {
    id: "artur", name: "Artur",
    role: { ru: "Бороды и бритьё", et: "Habemed ja raseerimine", en: "Beards and shaves" },
    bio: {
      ru: "Бороды, контур и бритьё опасной бритвой с горячим полотенцем.",
      et: "Habemed, kontuurid ja raseerimine habemenoaga koos kuuma rätikuga.",
      en: "Beards, line-ups and straight-razor shaves with a hot towel.",
    },
  },
];

// The booking shown on the hero ticket, the same card the Mini App shows after booking.
export const SAMPLE = { service: "fade", barber: "Liis", start: 16 * 60 };

type QA = { q: string; a: string };
type Review = { text: string; name: string };

export type Dict = {
  title: string;
  locale: string;
  demoBar: string;
  demoLink: string;
  nav: { prices: string; barbers: string; visit: string };
  langLabel: string;
  book: string;
  status: {
    open: (t: string) => string;
    brk: (t: string) => string;
    today: (t: string) => string;
    tomorrow: (t: string) => string;
    day: (d: number, t: string) => string;
  };
  hero: { title: string; lead: string; prices: string; ticket: string; what: (service: string, barber: string) => string };
  prices: { title: string; note: string; min: string };
  barbers: { title: string; note: string };
  how: { title: string; steps: string[]; note: string; alt: string };
  reviews: { title: string; quote: [string, string]; items: Review[] };
  visit: { title: string; route: string; hours: [string, string][]; today: string; brk: string; map: string };
  faq: { title: string; items: QA[] };
  footer: { demo: string; credit: string; author: string };
};

const RU_DAYS = ["в воскресенье", "в понедельник", "во вторник", "в среду", "в четверг", "в пятницу", "в субботу"];
const ET_DAYS = ["pühapäeval", "esmaspäeval", "teisipäeval", "kolmapäeval", "neljapäeval", "reedel", "laupäeval"];
const EN_DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

export const DICT: Record<Lang, Dict> = {
  ru: {
    title: "North Cut Barbers: барбершоп на Теллискиви (демо)",
    locale: "ru-RU",
    demoBar: "Это демо: так может выглядеть сайт вашего салона с записью в Telegram.",
    demoLink: "Хочу такой: @DevSeny",
    nav: { prices: "Цены", barbers: "Мастера", visit: "Контакты" },
    langLabel: "Язык сайта",
    book: "Записаться",
    status: {
      open: (t) => `Открыто до ${t}`,
      brk: (t) => `Перерыв до ${t}`,
      today: (t) => `Откроемся сегодня в ${t}`,
      tomorrow: (t) => `Откроемся завтра в ${t}`,
      day: (d, t) => `Откроемся ${RU_DAYS[d]} в ${t}`,
    },
    hero: {
      title: "Барбершоп на Теллискиви",
      lead: "Мужские стрижки, фейды и борода. Записаться можно в Telegram, без звонков и регистрации.",
      prices: "Цены",
      ticket: "Так выглядит запись в Telegram",
      what: (s, b) => `${s}, мастер ${b}`,
    },
    prices: { title: "Цены", note: "Цена окончательная. Оплата картой или наличными.", min: "мин" },
    barbers: {
      title: "Мастера",
      note: "Мастера можно выбрать при записи или доверить выбор нам",
    },
    how: {
      title: "Как записаться",
      steps: [
        "Нажмите «Записаться», и откроется Telegram",
        "Выберите услугу, мастера и свободное время",
        "Получите подтверждение, а за 2 часа до визита придёт напоминание",
      ],
      note: "Перенести или отменить запись можно одной кнопкой в чате",
      alt: "Экран подтверждения записи в Telegram",
    },
    reviews: {
      title: "Отзывы",
      quote: ["«", "»"],
      items: [
        { text: "Записался за минуту прямо в телеграме, за два часа пришло напоминание. Очень удобно.", name: "Дмитрий" },
        { text: "Лучший фейд за последние годы. Liis знает своё дело.", name: "Артём" },
        { text: "Сына стригли первый раз: без слёз и капризов.", name: "Ольга" },
        { text: "Больше не надо звонить и ждать, пока ответят.", name: "Сергей" },
        { text: "Бороду оформили аккуратно, с горячим полотенцем. Вернусь.", name: "Илья" },
        { text: "Опаздывал на 10 минут, написал в чат, и меня подождали.", name: "Ян" },
      ],
    },
    visit: {
      title: "Как нас найти",
      route: "Маршрут",
      hours: [["Пн–Пт", "10:00–20:00"], ["Сб", "10:00–18:00"], ["Вс", "выходной"]],
      today: "сегодня",
      brk: "Перерыв 13:30–14:00",
      map: "Карта: Telliskivi 60, Tallinn",
    },
    faq: {
      title: "Вопросы",
      items: [
        { q: "Можно прийти без записи?", a: "Да, если мастер свободен. С записью вас примут точно в назначенное время." },
        { q: "Как перенести или отменить запись?", a: "В Telegram, кнопками под вашей записью. Перенести можно не позже чем за 2 часа до визита." },
        { q: "Нужно что-то устанавливать?", a: "Нет. Запись открывается прямо в Telegram, без регистрации." },
        { q: "Как оплатить?", a: "Картой или наличными на месте." },
      ],
    },
    footer: {
      demo: "Демо-сайт: название, мастера, цены и отзывы придуманы для примера.",
      credit: "Сайт и запись в Telegram:",
      author: "Арсений",
    },
  },
  et: {
    title: "North Cut Barbers: barbershop Telliskivi tänaval (demo)",
    locale: "et-EE",
    demoBar: "See on demo: nii võib välja näha sinu salongi koduleht koos Telegrami broneeringuga.",
    demoLink: "Tahan sellist: @DevSeny",
    nav: { prices: "Hinnad", barbers: "Meistrid", visit: "Kontakt" },
    langLabel: "Lehe keel",
    book: "Broneeri aeg",
    status: {
      open: (t) => `Avatud kuni ${t}`,
      brk: (t) => `Paus kuni ${t}`,
      today: (t) => `Avame täna kell ${t}`,
      tomorrow: (t) => `Avame homme kell ${t}`,
      day: (d, t) => `Avame ${ET_DAYS[d]} kell ${t}`,
    },
    hero: {
      title: "Barbershop Telliskivi tänaval",
      lead: "Meeste juukselõikus, fade ja habemehooldus. Aja saab broneerida Telegramis, ilma helistamata ja registreerimiseta.",
      prices: "Hinnad",
      ticket: "Nii näeb broneering Telegramis välja",
      what: (s, b) => `${s}, meister ${b}`,
    },
    prices: { title: "Hinnad", note: "Hind on lõplik. Tasuda saab kaardi või sularahaga.", min: "min" },
    barbers: {
      title: "Meistrid",
      note: "Meistri saab valida broneerimisel või jätta valiku meile",
    },
    how: {
      title: "Kuidas broneerida",
      steps: [
        "Vajuta „Broneeri aeg“ ja avaneb Telegram",
        "Vali teenus, meister ja vaba aeg",
        "Saad kinnituse ja 2 tundi enne külastust meeldetuletuse",
      ],
      note: "Aega saab muuta või tühistada ühe nupuga vestluses",
      alt: "Broneeringu kinnitamise ekraan Telegramis",
    },
    reviews: {
      title: "Arvustused",
      quote: ["„", "“"],
      items: [
        { text: "Broneerisin Telegramis minutiga, meeldetuletus tuli kaks tundi enne.", name: "Kristjan" },
        { text: "Parim fade, mis mul viimastel aastatel olnud on.", name: "Marten" },
        { text: "Poeg käis esimest korda ja jäi väga rahule.", name: "Kadri" },
        { text: "Ei pea enam helistama ja ootama, et keegi vastaks.", name: "Rasmus" },
        { text: "Habe sai korralik, kuuma rätikuga. Tulen tagasi.", name: "Siim" },
        { text: "Jäin 10 minutit hiljaks, kirjutasin vestlusesse ja mind oodati.", name: "Janek" },
      ],
    },
    visit: {
      title: "Kuidas meid leida",
      route: "Teekond",
      hours: [["E–R", "10:00–20:00"], ["L", "10:00–18:00"], ["P", "suletud"]],
      today: "täna",
      brk: "Paus 13:30–14:00",
      map: "Kaart: Telliskivi 60, Tallinn",
    },
    faq: {
      title: "Küsimused",
      items: [
        { q: "Kas saab tulla ilma broneeringuta?", a: "Jah, kui meister on vaba. Broneeringuga võetakse sind vastu täpselt kokkulepitud ajal." },
        { q: "Kuidas aega muuta või tühistada?", a: "Telegramis, nuppudega sinu broneeringu all. Aega saab muuta kuni 2 tundi enne külastust." },
        { q: "Kas midagi on vaja installida?", a: "Ei. Broneering avaneb otse Telegramis, ilma registreerimiseta." },
        { q: "Kuidas maksta?", a: "Kaardi või sularahaga kohapeal." },
      ],
    },
    footer: {
      demo: "Demoleht: nimi, meistrid, hinnad ja arvustused on näitlikud.",
      credit: "Koduleht ja Telegrami broneerimine:",
      author: "Arseni",
    },
  },
  en: {
    title: "North Cut Barbers: barbershop on Telliskivi (demo)",
    locale: "en-IE",
    demoBar: "This is a demo: your salon's site could look like this, with booking in Telegram.",
    demoLink: "I want one: @DevSeny",
    nav: { prices: "Prices", barbers: "Barbers", visit: "Contact" },
    langLabel: "Site language",
    book: "Book a visit",
    status: {
      open: (t) => `Open until ${t}`,
      brk: (t) => `On a break until ${t}`,
      today: (t) => `Opens today at ${t}`,
      tomorrow: (t) => `Opens tomorrow at ${t}`,
      day: (d, t) => `Opens ${EN_DAYS[d]} at ${t}`,
    },
    hero: {
      title: "Barbershop on Telliskivi",
      lead: "Men's haircuts, fades and beard trims. Book in Telegram, with no calls and no sign-up.",
      prices: "Prices",
      ticket: "This is what a booking looks like in Telegram",
      what: (s, b) => `${s} with ${b}`,
    },
    prices: { title: "Prices", note: "Final prices. Pay by card or cash.", min: "min" },
    barbers: {
      title: "Barbers",
      note: "Pick a barber when you book, or let us choose",
    },
    how: {
      title: "How booking works",
      steps: [
        "Tap “Book a visit” and Telegram opens",
        "Pick a service, a barber and a free time",
        "Get a confirmation, then a reminder 2 hours before",
      ],
      note: "Move or cancel with one button in the chat",
      alt: "Booking confirmation screen in Telegram",
    },
    reviews: {
      title: "Reviews",
      quote: ["“", "”"],
      items: [
        { text: "Booked in a minute right in Telegram, and got a reminder two hours before.", name: "Daniel" },
        { text: "Best fade I've had in years.", name: "Martin" },
        { text: "My son's first haircut, and not a single tear.", name: "Olga" },
        { text: "No more calling and waiting for someone to pick up.", name: "Sergei" },
        { text: "Clean beard line-up with a hot towel. I'll be back.", name: "Ilja" },
        { text: "Ran 10 minutes late, wrote in the chat, and they waited.", name: "Jan" },
      ],
    },
    visit: {
      title: "Find us",
      route: "Directions",
      hours: [["Mon–Fri", "10:00–20:00"], ["Sat", "10:00–18:00"], ["Sun", "closed"]],
      today: "today",
      brk: "Break 13:30–14:00",
      map: "Map: Telliskivi 60, Tallinn",
    },
    faq: {
      title: "Questions",
      items: [
        { q: "Can I walk in without booking?", a: "Yes, if a barber is free. With a booking you're seen right on time." },
        { q: "How do I move or cancel?", a: "In Telegram, with the buttons under your booking. You can move it up to 2 hours before." },
        { q: "Do I need to install anything?", a: "No. Booking opens right in Telegram, no sign-up." },
        { q: "How do I pay?", a: "Card or cash at the shop." },
      ],
    },
    footer: {
      demo: "Demo site: the name, barbers, prices and reviews are examples.",
      credit: "Site and Telegram booking:",
      author: "Arseni",
    },
  },
};

// Which group in visit.hours a weekday belongs to (0 = Sunday).
export const HOURS_GROUP = [2, 0, 0, 0, 0, 0, 1];
