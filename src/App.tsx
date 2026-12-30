import clsx from "clsx";
import { AnimatePresence } from "motion/react";
import { useEffect, useState } from "react";
import { GraticulePanel } from "./components/GraticulePanel";
import { InfoCard } from "./components/InfoCard";
import { Loader } from "./components/Loader";
import { Legend } from "./components/Legend";
import { MapControls } from "./components/MapControls";
import { MapMenu } from "./components/MapMenu";
import { MapView } from "./components/MapView";
import { MeasurePanel } from "./components/MeasurePanel";
import { RoutePanel } from "./components/RoutePanel";
import { SearchBox } from "./components/SearchBox";
import { StatusBar } from "./components/StatusBar";
import { loadAtlas, LoadError, type LoadProgress } from "./lib/data";
import { useAtlas } from "./store";
import { t } from "./lib/i18n";
import { ErrorBoundary } from "./components/ErrorBoundary";

export default function App() {
  const data = useAtlas((s) => s.data);
  const setData = useAtlas((s) => s.setData);
  const theme = useAtlas((s) => s.theme);
  const lang = useAtlas((s) => s.lang);
  const selectedId = useAtlas((s) => s.selectedId);
  const sidePanel = useAtlas((s) => !!(s.selectedId || s.route.from || s.route.to));
  const [progress, setProgress] = useState<LoadProgress | null>(null);
  const [error, setError] = useState<LoadError | null>(null);

  useEffect(() => {
    // leaving (the development double mount) stops the downloads and silences what they still report
    const leave = new AbortController();
    const here = () => !leave.signal.aborted;
    loadAtlas((p) => here() && setProgress(p), leave.signal)
      .then((d) => here() && setData(d))
      .catch((e: unknown) => here() && setError(e instanceof LoadError ? e : new LoadError(String(e), undefined, true)));
    return () => leave.abort();
  }, [setData]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
    document.title = lang === "zh" ? "世界地图" : "World Atlas";
  }, [lang]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const s = useAtlas.getState();
      if (e.key === "Escape" && !(e.target instanceof HTMLInputElement) && !s.measure) s.select(null);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="relative h-full w-full overflow-hidden select-none">
      {data && <MapView />}

      {data && (
        <div className="pointer-events-none absolute inset-0 z-10">
          <aside className="absolute top-3 bottom-14 left-3 flex w-[min(400px,calc(100vw-76px))] flex-col gap-2">
            <ErrorBoundary name={t("searchBroken", lang)} resetKey="search" retry={t("loadRetry", lang)}>
              <SearchBox />
            </ErrorBoundary>
            <RoutePanel />
            <ErrorBoundary name={t("cardBroken", lang)} resetKey={selectedId ?? ""} retry={t("loadRetry", lang)}>
              <InfoCard />
            </ErrorBoundary>
          </aside>

          <div className="absolute top-3 right-3 z-20">
            <MapMenu />
          </div>

          {/* Beside the side panel while it holds a card, so the two never overlap. */}
          <div className={clsx("absolute bottom-3 flex flex-col items-start gap-2 transition-[left] duration-300", sidePanel ? "left-[calc(min(400px,100vw-76px)+24px)]" : "left-3")}>
            <GraticulePanel />
            <Legend />
          </div>

          <div className="absolute bottom-3 left-1/2 -translate-x-1/2 max-md:bottom-14">
            <MeasurePanel />
          </div>

          <div className="absolute right-3 bottom-3 flex flex-col items-end gap-2">
            <div className="max-md:fixed max-md:top-16 max-md:right-3">
              <MapControls />
            </div>
            <div className={clsx(selectedId && "max-md:hidden")}>
              <StatusBar />
            </div>
          </div>
        </div>
      )}

      <AnimatePresence>{!data && <Loader progress={progress} error={error} />}</AnimatePresence>
    </div>
  );
}
