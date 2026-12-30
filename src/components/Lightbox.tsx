import { AnimatePresence, motion } from "motion/react";
import { useEffect, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { t } from "../lib/i18n";
import { useAtlas } from "../store";

/** A picture shown large over the page (a flag, a portrait): a click anywhere or Escape closes it, and Escape
 * closes only this, not the card under it. */
export function Lightbox({ open, onClose, caption, children }: { open: boolean; onClose: () => void; caption?: string; children: ReactNode }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopImmediatePropagation();
      onClose();
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [open, onClose]);
  return createPortal(
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="fixed inset-0 z-50 grid cursor-zoom-out place-items-center bg-black/55 p-6 backdrop-blur-sm"
        >
          <motion.div initial={{ scale: 0.92 }} animate={{ scale: 1 }} exit={{ scale: 0.95 }} transition={{ type: "spring", stiffness: 320, damping: 28 }}>
            {children}
            {caption && <p className="mt-3 text-center text-[13px] font-medium text-white/85">{caption}</p>}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
}

/** A picture on a card that opens large over the page (a portrait, an order, an insignia, a conflict's painting): the
 * small picture is the button, and the same file is shown at `large`. A file that does not load is left out. */
export function ZoomImage({
  src,
  caption,
  className,
  thumb,
  large,
}: {
  src: string;
  caption: string;
  /** The button's classes. */
  className: string;
  thumb: { className: string; width?: number; height?: number; lazy?: boolean };
  large: { width: number; height: number; className?: string };
}) {
  const [open, setOpen] = useState(false);
  const [failed, setFailed] = useState<string | null>(null);
  const lang = useAtlas((s) => s.lang);
  if (failed === src) return null;
  const size = thumb.width !== undefined ? { width: thumb.width, height: thumb.height } : undefined;
  return (
    <>
      <button onClick={() => setOpen(true)} className={className} aria-label={t("enlarge", lang)}>
        <img src={src} alt="" loading={thumb.lazy ? "lazy" : undefined} {...size} className={thumb.className} style={size} onError={() => setFailed(src)} />
      </button>
      <Lightbox open={open} onClose={() => setOpen(false)} caption={caption}>
        <img src={src} alt="" width={large.width} height={large.height} className={large.className ?? "rounded-2xl shadow-[0_12px_40px_rgba(0,0,0,0.45)]"} style={{ width: large.width, height: large.height }} />
      </Lightbox>
    </>
  );
}
