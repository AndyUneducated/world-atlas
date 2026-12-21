import clsx from "clsx";
import { Ellipsis, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { t } from "../lib/i18n";
import { useAtlas } from "../store";
import { MapPanel } from "./menu/MapPanel";


/** The one map button: layers, tools and settings in one list (M242), so only one popover is ever open. */
export function MapMenu() {
  const lang = useAtlas((s) => s.lang);
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: PointerEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false);
    };
    // Capture phase, so Escape closes the menu without also clearing the selection.
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      setOpen(false);
    };
    window.addEventListener("pointerdown", onDown);
    window.addEventListener("keydown", onKey, true);
    return () => {
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("keydown", onKey, true);
    };
  }, [open]);

  return (
    <div ref={root} className="pointer-events-auto relative">
      <button
        onClick={() => setOpen((o) => !o)}
        className={clsx("glass grid size-10 place-items-center rounded-xl transition-colors", open ? "text-accent" : "text-ink")}
        aria-label={t("menu", lang)}
        title={t("menu", lang)}
        aria-expanded={open}
      >
        <AnimatePresence mode="wait" initial={false}>
          <motion.span
            key={open ? "x" : "menu"}
            initial={{ rotate: -90, opacity: 0 }}
            animate={{ rotate: 0, opacity: 1 }}
            exit={{ rotate: 90, opacity: 0 }}
            transition={{ duration: 0.14 }}
            className="grid"
          >
            {open ? <X className="size-[18px]" /> : <Ellipsis className="size-[18px]" />}
          </motion.span>
        </AnimatePresence>
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -6, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.96 }}
            transition={{ type: "spring", stiffness: 520, damping: 34 }}
            style={{ transformOrigin: "top right" }}
            className={clsx(
              "glass scrollbar-thin absolute top-12 right-0 flex max-h-[calc(100dvh-76px)] flex-col overflow-hidden rounded-3xl",
              // English labels and buttons are longer: a wider panel keeps every row on one line, as in Chinese
              lang === "en" ? "w-[min(384px,calc(100vw-24px))]" : "w-[min(312px,calc(100vw-24px))]",
            )}
            role="dialog"
            aria-label={t("menu", lang)}
          >
            <div className="scrollbar-thin min-h-0 overflow-y-auto p-1.5">
              <MapPanel onDone={() => setOpen(false)} />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
