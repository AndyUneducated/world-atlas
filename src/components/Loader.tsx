import clsx from "clsx";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import type { LoadError, LoadProgress } from "../lib/data";
import { t } from "../lib/i18n";
import QUOTES from "../lib/quotes.json";
import type { Lang } from "../lib/types";
import { useAtlas } from "../store";

/** How long a sentence stays. */
const QUOTE_MS = 6000;

const mb = (bytes: number) => (bytes / 1e6).toFixed(1);

/** A sentence from a card with the card's name under it, a new one every few seconds, in an order drawn afresh on
 * each visit. They come with the page (lib/quotes.json) and not with the data it is waiting for. */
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

/** The first screen (M288): while the data loads, something to read, how much has arrived of how much, and, once it
 * has all arrived, that it is being read; if a file fails, which one. A visit that finds the data in the browser's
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
          <div className="flex min-h-44 flex-col md:min-h-36 justify-end pb-5">{quotes && !progress?.parsing && <Quote lang={lang} />}</div>
          <div
            role="progressbar"
            aria-label={t("loading", lang)}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress?.total ? Math.floor(share * 100) : undefined}
            className="h-1 w-full overflow-hidden rounded-full bg-hover"
          >
            {/* full at once when all is here: reading the files stops the page, and an unfinished glide with it */}
            {progress && !progress.total && !progress.parsing ? (
              <div className="h-full w-full animate-pulse bg-accent" />
            ) : (
              <div className={clsx("h-full origin-left bg-accent", !progress?.parsing && "transition-transform duration-200 ease-linear")} style={{ transform: `scaleX(${progress?.parsing ? 1 : share})` }} />
            )}
          </div>
          <p className="mt-3 min-h-5 text-[12.5px] text-muted tabular-nums">
            {!progress ? (
              `${t("loading", lang)}…`
            ) : progress.parsing ? (
              t("loadParsing", lang)
            ) : progress.total ? (
              <>
                {lang === "zh" ? "已下载 " : ""}
                <span className="font-medium text-ink">{mb(progress.received)} MB</span>
                {lang === "zh" ? " / " : " of "}
                {mb(progress.total)} MB · {Math.floor(share * 100)}%
              </>
            ) : (
              <>
                {lang === "zh" ? "已下载 " : "Downloaded "}
                <span className="font-medium text-ink">{mb(progress.received)} MB</span>
              </>
            )}
          </p>
        </div>
      )}
    </motion.div>
  );
}
