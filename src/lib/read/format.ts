import type { Lang } from "../types";

/** How the site writes a number, a quantity and a date (M312): one function for each, used wherever a card's
 * figures are shown, so that the same value reads the same on a card, in a list, in search and in the explore
 * panel. Nothing else in src/ calls toLocaleString or builds a date by hand (src/lib/read/layer.json). */

const LOCALE: Record<Lang, string> = { zh: "zh-CN", en: "en-US" };

/** A plain number with its thousands grouped: a count, or a figure with at most `digits` decimals. */
export function formatNumber(n: number, lang: Lang, digits = 0): string {
  return n.toLocaleString(LOCALE[lang], { maximumFractionDigits: digits });
}

/** The units a card's figures come in. One rule for all of them: a metric unit is its symbol, the same in both
 * languages (km, m, mm, km², ha, t, km/h, °C, %, ‰); a span of time or an age is a word of the language (小时 /
 * hours, 天 / days, 岁 / years). */
const UNITS = {
  km: { zh: "km", en: "km" },
  m: { zh: "m", en: "m" },
  mm: { zh: "mm", en: "mm" },
  km2: { zh: "km²", en: "km²" },
  ha: { zh: "ha", en: "ha" },
  t: { zh: "t", en: "t" },
  kmh: { zh: "km/h", en: "km/h" },
  celsius: { zh: "°C", en: "°C" },
  degree: { zh: "°", en: "°" },
  percent: { zh: "%", en: "%" },
  permille: { zh: "‰", en: "‰" },
  perKm2: { zh: "人/km²", en: "/km²" },
  hours: { zh: "小时", en: "hours", one: "hour" },
  days: { zh: "天", en: "days", one: "day" },
  years: { zh: "岁", en: "years", one: "year" },
  yearSpan: { zh: "年", en: "years", one: "year" },
} as const satisfies Record<string, Record<Lang, string> & { one?: string }>;
export type Unit = keyof typeof UNITS;
/** Units written against the figure, with no space between. */
const TIGHT: ReadonlySet<Unit> = new Set(["percent", "permille", "degree"]);

/** A unit's name, for a heading that gives the unit of what is under it; `n`: the figure it follows, where there
 * is one (English writes "1 year"). */
export function unitName(unit: Unit, lang: Lang, n?: number): string {
  const u: Record<Lang, string> & { one?: string } = UNITS[unit];
  return lang === "en" && n === 1 && u.one ? u.one : u[lang];
}

/** A measured figure, whatever its unit: three significant digits below a hundred (0.0561, 1.23, 12.3, 8) and whole
 * from a hundred up (649.6 is written 650, 2,159.1 is 2,159). One rule for every quantity the atlas shows. */
function figure(n: number, lang: Lang): string {
  return Math.abs(n) >= 100 ? formatNumber(n, lang) : n.toLocaleString(LOCALE[lang], { maximumSignificantDigits: 3 });
}

/** A measured figure and its unit apart, for a place that sets them in two sizes. */
export function quantity(n: number, unit: Unit, lang: Lang): { value: string; unit: string } {
  return { value: figure(n, lang), unit: unitName(unit, lang, n) };
}

/** A measured figure with its unit: "12.4 km", "1,235 km²", "35.5%". */
export function formatQuantity(n: number, unit: Unit, lang: Lang): string {
  const q = quantity(n, unit, lang);
  return `${q.value}${TIGHT.has(unit) ? "" : " "}${q.unit}`;
}

/** A range of one quantity: "80–120 km/h"; one figure where both ends are the same. */
export function formatQuantityRange(lo: number, hi: number, unit: Unit, lang: Lang): string {
  const span = lo === hi ? figure(lo, lang) : `${figure(lo, lang)}–${figure(hi, lang)}`;
  return `${span}${TIGHT.has(unit) ? "" : " "}${unitName(unit, lang)}`;
}

/** A distance measured on the map: in metres under a kilometre, else in kilometres. */
export function formatDistance(km: number, lang: Lang): string {
  return km < 1 ? formatQuantity(Math.round(km * 1000), "m", lang) : formatQuantity(km, "km", lang);
}

const NUMBER_SCALES: Record<Lang, [number, string][]> = {
  zh: [[1e12, "万亿"], [1e8, "亿"], [1e4, "万"]],
  en: [[1e12, "trillion"], [1e9, "billion"], [1e6, "million"]],
};

/** A large number on the largest scale it reaches, to three significant figures: { value: "22.8", unit: "万亿" } /
 * { value: "22.8", unit: "trillion" }. Below the smallest scale, the number itself and no unit, unless `always`. */
export function scaleNumber(n: number, lang: Lang, always = false): { value: string; unit: string } {
  const steps = NUMBER_SCALES[lang];
  const step = steps.find(([div]) => n >= div) ?? (always ? steps[steps.length - 1] : undefined);
  if (!step) return { value: formatNumber(n, lang), unit: "" };
  const v = n / step[0];
  return { value: formatNumber(v, lang, v >= 100 ? 0 : v >= 10 ? 1 : 2), unit: step[1] };
}

/** US dollars at a readable precision: "31.2 亿美元" / "US$3.12 billion". */
export function formatUsd(n: number, lang: Lang): string {
  const { value, unit } = scaleNumber(n, lang);
  return lang === "zh" ? `${value} ${unit}美元` : `US$${value}${unit && ` ${unit}`}`;
}

const TIME_UNITS = { hour: { zh: "小时", en: "h" }, minute: { zh: "分钟", en: "min" } };

/** A time on the road or the rails: "2 小时 5 分钟" / "2 h 5 min"; never less than a minute. */
export function formatDuration(minutes: number, lang: Lang): string {
  const total = Math.round(minutes);
  const h = Math.floor(total / 60);
  const m = total % 60;
  return h ? `${h} ${TIME_UNITS.hour[lang]} ${m} ${TIME_UNITS.minute[lang]}` : `${Math.max(m, 1)} ${TIME_UNITS.minute[lang]}`;
}

/** A count of people, vehicles or journeys on a short scale: "12.3 万", "14.1 亿" / "123.4 k", "1.23 M". */
export function formatPopulation(n: number, lang: Lang): string {
  if (lang === "zh") return n >= 1e8 ? `${formatNumber(n / 1e8, lang, 2)} 亿` : n >= 10000 ? `${formatNumber(n / 10000, lang, 1)} 万` : formatNumber(n, lang);
  if (n >= 1_000_000) return `${formatNumber(n / 1_000_000, lang, 2)} M`;
  if (n >= 1000) return `${formatNumber(n / 1000, lang, 1)} k`;
  return formatNumber(n, lang);
}

/** A date as the data writes it: a year (2047 or "2047"), a year and month ("2047.10"), or a day ("2047-10-03"). */
export type DateValue = string | number;
type DateParts = { y: number; m?: number; d?: number };

const DATE = /^(\d{4})(?:\.(0[1-9]|1[0-2])|-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))?$/;
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

/** The parts of a date, or null for a value written in none of the three forms. */
export function parseDate(value: DateValue): DateParts | null {
  const m = DATE.exec(String(value));
  if (!m) return null;
  const month = m[2] ?? m[3];
  return { y: Number(m[1]), ...(month ? { m: Number(month) } : {}), ...(m[4] ? { d: Number(m[4]) } : {}) };
}

function parts(value: DateValue): DateParts {
  const p = parseDate(value);
  if (!p) throw new Error(`not a date the atlas writes (YYYY, YYYY.MM or YYYY-MM-DD): ${JSON.stringify(value)}`);
  return p;
}

/** The year of a date. */
export function yearOf(value: DateValue): number {
  return parts(value).y;
}

/** How a date is written: in full ("2047 年 10 月 3 日" / "3 October 2047", "2047 年 10 月" / "October 2047",
 * "2047 年" / "2047"), or in figures for a narrow column ("2047-10-03", "2047.10", "2047"), the same in both
 * languages. */
export type DateStyle = "long" | "figures";

export function formatDate(value: DateValue, lang: Lang, style: DateStyle = "long"): string {
  const { y, m, d } = parts(value);
  const two = (n: number) => String(n).padStart(2, "0");
  if (style === "figures") return m === undefined ? String(y) : d === undefined ? `${y}.${two(m)}` : `${y}-${two(m)}-${two(d)}`;
  if (lang === "zh") return `${y} 年${m === undefined ? "" : ` ${m} 月`}${d === undefined ? "" : ` ${d} 日`}`;
  return [d, m === undefined ? undefined : MONTHS[m - 1], y].filter((x) => x !== undefined).join(" ");
}

/** A span of time from one date to another, or from a date to the present where `end` is left out: in full
 * "2041 年 3 月 – 2047 年 10 月" / "March 2041 – October 2047" and "2047 年 10 月起" / "since October 2047"; in
 * figures "2041.03–2047.10" and "2047.10–今" / "2047.10–now". */
export function formatSpan(start: DateValue, end: DateValue | undefined, lang: Lang, style: DateStyle = "long"): string {
  const from = formatDate(start, lang, style);
  if (style === "figures") return `${from}–${end === undefined ? (lang === "zh" ? "今" : "now") : formatDate(end, lang, style)}`;
  if (end === undefined) return lang === "zh" ? `${from}起` : `since ${from}`;
  return `${from} – ${formatDate(end, lang, style)}`;
}

/** The present, as a career line's data writes the open end of a span ("2019.05–今"). */
const PRESENT = "今";

/** A career line's `when` as the person cards write it (pipeline/atlas/people.py WHEN): one date, or two joined
 * by an en dash, the second of which may be the present. Written in figures: it heads a narrow column. */
export function formatWhen(when: string, lang: Lang): string {
  const [start, end] = when.split("–");
  if (end === undefined) return formatDate(start, lang, "figures");
  return formatSpan(start, end === PRESENT ? undefined : end, lang, "figures");
}
