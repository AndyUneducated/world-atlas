import { AnimatePresence, motion } from "motion/react";
import { useEffect, type ReactNode } from "react";
import { createPortal } from "react-dom";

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
