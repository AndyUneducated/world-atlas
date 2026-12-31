import clsx from "clsx";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import type { LoadError, LoadProgress } from "../lib/data";
import { t, type StringKey } from "../lib/i18n";
import QUOTES from "../../world/quotes.json";
import type { Lang } from "../lib/types";
import { useAtlas } from "../store";
import { formatQuantity } from "../lib/read";

/** How long a sentence stays. */
const QUOTE_MS = 6000;

const mb = (bytes: number) => (bytes / 1e6).toFixed(1);
const speed = (rate: number) => (rate >= 950e3 ? `${mb(rate)} MB/s` : rate < 500 ? "<1 KB/s" : `${Math.round(rate / 1e3)} KB/s`);

/** Amber for a download that is not receiving, dark enough on the light canvas and light enough on the dark one
 * (amber-700 on #c4dceb 3.6 to 1, amber-400 on #05080f 11.7 to 1); the words under the bar say the same, so the colour is never alone in saying it. */
const AMBER = "bg-amber-700 [[data-theme=dark]_&]:bg-amber-400";

/** How the download is going, in words: the line under the figures, and what a screen reader is told. The
 * line counts seconds and changes with the speed; what is announced changes only when the state does. */
function status(p: LoadProgress, lang: Lang, troubled: boolean): { line: string; said: string } {
  const n = (key: StringKey, value: number | string) => t(key, lang).replace("{n}", String(value));
  const same = (said: string) => ({ line: said, said });
  if (p.parsing) return same("");
  switch (p.state) {
    case "offline":
      return same(t("loadOffline", lang));
    case "renewing":
      return same(n("loadRenewing", p.attempt) + (p.lost ? ` · ${t("loadRestart", lang)}` : ""));
    case "stalled":
      return { line: n("loadStalled", p.idle), said: t("loadStalledSaid", lang) };
    case "renewed":
      return same(t("loadRenewed", lang));
  }
  const said = p.state === "slow" ? t("loadSlow", lang) : troubled && p.received ? t("loadResumed", lang) : "";
  // the time left is wanted most where it is longest
  const left = p.rate && p.total ? (p.total - p.received) / p.rate : 0;
  const time = left < 59.5 ? n("loadSeconds", Math.max(1, Math.round(left))) : left < 5970 ? n("loadMinutes", Math.round(left / 60)) : n("loadHours", Math.round(left / 3600));
  const pace = p.rate && p.received ? speed(p.rate) + (p.total ? ` · ${n("loadLeft", time)}` : "") : "";
  return { line: p.state === "slow" ? [t("loadSlow", lang), pace].filter(Boolean).join(" · ") : pace, said };
}

/** A sentence from a card with the card's name under it, a new one every few seconds, in an order drawn afresh on
 * each visit. They come with the page (world/quotes.json, data: the build holds each to its card) and not with the data it is waiting for. */
function Quote({ lang }: { lang: Lang }) {
  const still = useReducedMotion();
  const [order] = useState(() => QUOTES.map((_, i) => [Math.random(), i]).sort((a, b) => a[0] - b[0]).map(([, i]) => i));
  const [at, setAt] = useState(0);
  useEffect(() => {
    const next = setInterval(() => setAt((i) => (i + 1) % order.length), QUOTE_MS);
    return () => clearInterval(next);
  }, [order]);
  const quote = QUOTES[order[at]];
  return (
    <AnimatePresence mode="wait">
      <motion.figure
        key={quote.id}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: still ? 0 : 0.6 }}
        className="m-0"
      >
        <blockquote className="m-0 text-[15px] leading-relaxed text-balance text-ink">{lang === "zh" ? `「${quote.zh}」` : `“${quote.en}”`}</blockquote>
        <figcaption className="mt-2 text-[12.5px] text-muted">{quote.name[lang]}</figcaption>
      </motion.figure>
    </AnimatePresence>
  );
}

/** The first screen (M288): while the data loads, something to read, how much has arrived of how much, how fast or
 * why not, and, once it has all arrived, that it is being read; if a file fails for good, which one. A visit that finds the data in the browser's
 * cache is over before a sentence could be read, so sentences start only once the wait is plainly a long one. */
export function Loader({ progress, error }: { progress: LoadProgress | null; error: LoadError | null }) {
  const lang = useAtlas((s) => s.lang);
  const [quotes, setQuotes] = useState(false);
  const latest = useRef(progress);
  latest.current = progress;
  useEffect(() => {
    const began = performance.now();
    const check = setInterval(() => {
      const p = latest.current;
      const elapsed = performance.now() - began;
      const done = p?.total ? p.received / p.total : 0;
      // a second in, with more than two seconds to go at this rate; three seconds in where there is no rate to go by
      if (!p?.parsing && (p?.total ? elapsed > 1000 && elapsed * (1 - done) > 2000 * done : elapsed > 3000)) {
        setQuotes(true);
        clearInterval(check);
      }
    }, 250);
    return () => clearInterval(check);
  }, []);

  const share = progress?.total ? progress.received / progress.total : 0;
  // nothing to count yet: the manifest is still on its way
  const begun = !!progress && (!!progress.total || progress.received > 0 || progress.parsing);
  const waiting = !!progress && !progress.parsing && (progress.state === "stalled" || progress.state === "offline" || progress.state === "renewing");
  const troubled = useRef(false);
  // only a download that stopped can be said to have started again
  if (waiting) troubled.current = true;
  const { line, said } = progress ? status(progress, lang, troubled.current) : { line: "", said: "" };
  return (
    <motion.div exit={{ opacity: 0 }} transition={{ duration: 0.4 }} className="absolute inset-0 z-50 grid place-items-center bg-canvas px-6">
      {error ? (
        <div role="alert" className="flex max-w-md flex-col items-center gap-2 text-center">
          <p className="text-[15px] font-semibold text-ink">{t("loadFailed", lang)}</p>
          <p className="text-[13px] break-all text-muted">
            {error.file} · {error.status ? `HTTP ${error.status}` : t(error.broken ? "loadBroken" : "loadLost", lang)}
          </p>
          <button onClick={() => window.location.reload()} className="mt-2 rounded-full bg-accent px-4 py-1.5 text-[13px] font-medium text-on-accent">
            {t("loadRetry", lang)}
          </button>
        </div>
      ) : (
        <div className="flex w-full max-w-md flex-col items-center text-center">
          {/* room for the longest sentence and a name, so the bar stays where it is as sentences change */}
          <div className="flex min-h-52 flex-col md:min-h-36 justify-end pb-5">{quotes && !progress?.parsing && <Quote lang={lang} />}</div>
          <div
            role="progressbar"
            aria-label={t("loading", lang)}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress?.total ? Math.floor(share * 100) : undefined}
            className="h-1 w-full overflow-hidden rounded-full bg-hover"
          >
            {/* no glide between steps: they come ten a second, and a page in the background or busy reading would leave
                the bar behind the figure under it */}
            {begun && !progress?.total && !progress?.parsing ? (
              <div className={clsx("h-full w-full", waiting ? AMBER : "animate-pulse bg-accent")} />
            ) : (
              <div className={clsx("h-full origin-left", waiting ? AMBER : "bg-accent")} style={{ transform: `scaleX(${progress?.parsing ? 1 : waiting ? Math.max(share, 0.02) : share})` }} />
            )}
          </div>
          <p className="mt-3 min-h-5 text-[12.5px] text-muted tabular-nums">
            {!progress || !begun ? (
              `${t("loading", lang)}…`
            ) : progress.parsing ? (
              t("loadParsing", lang)
            ) : progress.total ? (
              <>
                {lang === "zh" ? "已下载 " : ""}
                <span className="font-medium text-ink">{mb(progress.received)} MB</span>
                {lang === "zh" ? " / " : " of "}
                {mb(progress.total)} MB · {formatQuantity(Math.floor(share * 100), "percent", lang)}
              </>
            ) : (
              <>
                {lang === "zh" ? "已下载 " : "Downloaded "}
                <span className="font-medium text-ink">{mb(progress.received)} MB</span>
              </>
            )}
          </p>
          {/* room for two lines, so nothing moves when the words change or a narrow screen breaks them */}
          <p className="mt-0.5 min-h-10 text-[12.5px] text-muted tabular-nums">{line}</p>
          <p role="status" className="sr-only">
            {said}
          </p>
        </div>
      )}
    </motion.div>
  );
}
