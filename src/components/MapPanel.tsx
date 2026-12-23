import clsx from "clsx";
import { Grid3x3, Monitor, Moon, Navigation2, Ruler, Sun } from "lucide-react";
import type { ReactNode } from "react";
import { t, type StringKey } from "../lib/i18n";
import { THEMES, type MapTheme } from "../lib/themes";
import type { Appearance, Lang } from "../lib/types";
import { storageGet, storageSet, useAtlas, useCursor, type DisplayToggles, type LayerToggles } from "../store";
import { Switch } from "./Switch";

const REPO_URL = "https://github.com/AndyUneducated/world-atlas";
/** Which levels each row had on when its name switched it off (M245). */
const ROW_MEMORY = "atlas.rowMemory.v1";
/** The levels a row's name brings back the first time, where that is not all of them: the defence zones start off,
 * and switching them on shows the two outer tiers. */
const ROW_FIRST: Record<string, string[]> = { zones: ["zones1", "zones2"] };

type Chip = { key: keyof LayerToggles | `display.${keyof DisplayToggles}`; label: StringKey };
type Row = { label: StringKey; sample: (m: MapTheme) => ReactNode; chips?: Chip[]; toggle?: keyof LayerToggles; hint?: StringKey };

/** A short line the way the map draws it: the sample beside a row is the row's own legend. */
const line = (color: string, width: number, dash?: string, y = 8) => <path d={`M1 ${y}h24`} stroke={color} strokeWidth={width} strokeDasharray={dash} strokeLinecap={dash?.startsWith("0") ? "round" : "butt"} fill="none" />;

const SECTIONS: { title: StringKey; rows: Row[] }[] = [
  {
    title: "menuBorders",
    rows: [
      {
        label: "boundaries",
        sample: (m) => (
          <>
            {line(m.admin, 2.2, undefined, 3.5)}
            {line(m.admin, 1.4, "5 1.6 0.8 1.6", 8)}
            {line(m.admin, 1, "0.1 2.4", 12.5)}
          </>
        ),
        chips: [
          { key: "nationLines", label: "lineNation" },
          { key: "provinceLines", label: "lineProvince" },
          { key: "cityLines", label: "lineCity" },
          { key: "districtLines", label: "lineDistrict" },
        ],
      },
      {
        label: "zones",
        hint: "zoneTiersHint",
        sample: (m) => <rect x="1.5" y="2.5" width="23" height="11" rx="2" fill={m.zone.land} fillOpacity={0.18} stroke={m.zone.land} strokeWidth="1.5" strokeDasharray="4 1.8" />,
        chips: [
          { key: "zones1", label: "zoneTier1" },
          { key: "zones2", label: "zoneTier2" },
          { key: "zones3", label: "zoneTier3" },
        ],
      },
      {
        label: "choropleth",
        toggle: "choropleth",
        sample: (m) => <rect x="0" y="0" width="26" height="16" fill={`url(#choro-${m.choropleth.length})`} />,
      },
    ],
  },
  {
    title: "menuTransport",
    rows: [
      {
        label: "roads",
        sample: (m) => (
          <>
            {line(m.nationalExpressway.fill, 2.6, undefined, 3.5)}
            {line(m.territorialExpressway.fill, 1.8, undefined, 8)}
            {line(m.cityRoad.fill === "#ffffff" ? m.cityRoad.casing : m.cityRoad.fill, 1.3, undefined, 12.5)}
          </>
        ),
        chips: [
          { key: "nationalExpressway", label: "chipNational" },
          { key: "territorialExpressway", label: "chipTerritorial" },
          { key: "territorialHighway", label: "chipHighway" },
          { key: "cityRoads", label: "chipCity" },
        ],
      },
      {
        label: "menuRail",
        sample: (m) => (
          <>
            {line(m.rail.fill === "#ffffff" ? m.rail.casing : m.rail.casing, 2.2, "4 3", 5)}
            <path d="M1 11.5h8" stroke="#E4453A" strokeWidth="2.2" />
            <path d="M9 11.5h8" stroke="#2F80ED" strokeWidth="2.2" />
            <path d="M17 11.5h8" stroke="#F2A33A" strokeWidth="2.2" />
          </>
        ),
        chips: [
          { key: "railways", label: "railways" },
          { key: "metro", label: "metro" },
        ],
      },
    ],
  },
  {
    title: "menuBase",
    rows: [
      {
        label: "menuSurface",
        sample: (m) => (
          <>
            <rect width="26" height="16" fill={m.landcover.colors.forest} />
            <path d="M0 16 L9 6 L14 11 L19 4 L26 12 V16 Z" fill={m.terrain.relief[m.terrain.relief.length - 1][1]} opacity="0.75" />
            <rect x="15" y="10" width="4" height="4" fill={m.building.fill.residential} />
            <rect x="20" y="9" width="3.5" height="5" fill={m.building.fill.commercial} />
          </>
        ),
        chips: [
          { key: "terrain", label: "terrain" },
          { key: "landcover", label: "chipLand" },
          { key: "buildings", label: "chipBuildings" },
          { key: "skyways", label: "skyways" },
        ],
      },
    ],
  },
];

const DISPLAY_CHIPS: Chip[] = [
  { key: "display.legend", label: "legend" },
  { key: "display.scalePosition", label: "chipScale" },
  { key: "display.zoomButtons", label: "chipZoom" },
];

const APPEARANCES: { id: Appearance; icon: typeof Sun; label: StringKey }[] = [
  { id: "auto", icon: Monitor, label: "appearanceAutoShort" },
  { id: "light", icon: Sun, label: "appearanceLightShort" },
  { id: "dark", icon: Moon, label: "appearanceDarkShort" },
];
const LANGS: { id: Lang; label: string }[] = [
  { id: "zh", label: "中" },
  { id: "en", label: "EN" },
];

function Segmented({ children, label }: { children: ReactNode; label: string }) {
  return (
    <span role="group" aria-label={label} className="ml-auto inline-flex shrink-0 flex-wrap justify-end gap-px rounded-lg bg-hover p-0.5">
      {children}
    </span>
  );
}

function ChipButton({ on, onClick, children, label, role }: { on: boolean; onClick: () => void; children: ReactNode; label?: string; role?: "radio" }) {
  return (
    <button
      onClick={onClick}
      role={role}
      aria-pressed={role ? undefined : on}
      aria-checked={role ? on : undefined}
      aria-label={label}
      title={label}
      className={clsx(
        "inline-flex items-center gap-1 whitespace-nowrap rounded-md px-1.5 py-px text-[11.5px] leading-[18px] transition-colors outline-none focus-visible:ring-2 focus-visible:ring-accent",
        on ? "bg-panel-solid font-medium text-ink shadow-sm ring-1 ring-line" : "text-faint hover:text-ink",
      )}
    >
      {children}
    </button>
  );
}

/** The map menu (M242): one list, a row per kind of layer with the layer's own line as its sample and a chip for each
 * level it has (the row's name switches them all); then what is shown on screen, and the tools, appearance and
 * language along the bottom. */
export function MapPanel({ onDone }: { onDone: () => void }) {
  const lang = useAtlas((s) => s.lang);
  const setLang = useAtlas((s) => s.setLang);
  const appearance = useAtlas((s) => s.appearance);
  const setAppearance = useAtlas((s) => s.setAppearance);
  const layers = useAtlas((s) => s.layers);
  const toggleLayer = useAtlas((s) => s.toggleLayer);
  const display = useAtlas((s) => s.display);
  const toggleDisplay = useAtlas((s) => s.toggleDisplay);
  const map = useAtlas((s) => s.map);
  const measuring = useAtlas((s) => s.measure !== null);
  const setMeasure = useAtlas((s) => s.setMeasure);
  const gridOn = useAtlas((s) => s.graticule !== null);
  const setGraticule = useAtlas((s) => s.setGraticule);
  const bearing = useCursor((s) => s.bearing);
  const m = THEMES[useAtlas((s) => s.theme)].map;

  const isOn = (k: Chip["key"]) => (k.startsWith("display.") ? display[k.slice(8) as keyof DisplayToggles] : layers[k as keyof LayerToggles]);
  const flip = (k: Chip["key"]) => (k.startsWith("display.") ? toggleDisplay(k.slice(8) as keyof DisplayToggles) : toggleLayer(k as keyof LayerToggles));
  const chips = (list: Chip[], label: string) => (
    <Segmented label={label}>
      {list.map((c) => (
        <ChipButton key={c.key} on={isOn(c.key)} onClick={() => flip(c.key)}>
          {t(c.label, lang)}
        </ChipButton>
      ))}
    </Segmented>
  );
  /** A row's name switches the whole row (M245): any level on, all go off and the row remembers which were on; all
   * off, the remembered ones come back (if none were remembered, the row's first set, else every level). Kept
   * across visits where the browser allows it; without storage the row still switches, it just forgets. */
  const toggleRow = (key: string, list: Chip[]) => {
    const onNow = list.filter((c) => isOn(c.key)).map((c) => c.key);
    let memory: Record<string, string[]> = {};
    try {
      memory = JSON.parse(storageGet(ROW_MEMORY) ?? "{}");
    } catch {
      memory = {};
    }
    if (onNow.length) {
      memory[key] = onNow;
      for (const k of onNow) flip(k);
    } else {
      const back = (memory[key] ?? ROW_FIRST[key] ?? []).filter((k) => list.some((c) => c.key === k));
      for (const c of list) if ((back.length ? back.includes(c.key) : true) && !isOn(c.key)) flip(c.key);
    }
    storageSet(ROW_MEMORY, JSON.stringify(memory));
  };
  const rowName = (key: string, list: Chip[], on: boolean, label: string, sample?: ReactNode) => (
    <button
      onClick={() => toggleRow(key, list)}
      aria-pressed={on}
      aria-label={`${label}: ${t(on ? "rowAllOff" : "rowRestore", lang)}`}
      title={t(on ? "rowAllOff" : "rowRestore", lang)}
      className="mr-auto flex min-w-0 items-center gap-2 rounded-lg text-left outline-none focus-visible:ring-2 focus-visible:ring-accent"
    >
      {sample}
      <span className={clsx("text-[13px]", on ? "text-ink" : "text-muted")}>{label}</span>
    </button>
  );
  const run = (fn: () => void) => () => {
    fn();
    onDone();
  };
  const tools: { key: StringKey; icon: ReactNode; on: boolean; onClick: () => void }[] = [
    { key: "measure", icon: <Ruler className="size-[15px]" />, on: measuring, onClick: run(() => setMeasure(measuring ? null : [])) },
    { key: "graticule", icon: <Grid3x3 className="size-[15px]" />, on: gridOn, onClick: run(() => setGraticule(gridOn ? null : "auto")) },
    {
      key: "resetNorth",
      icon: <Navigation2 className="size-[15px] fill-current" style={{ transform: `rotate(${-bearing}deg)` }} />,
      on: false,
      onClick: run(() => map?.easeTo({ bearing: 0, pitch: 0, duration: 500 })),
    },
  ];

  return (
    <div className="px-0.5 pb-0.5">
      <svg width="0" height="0" className="absolute" aria-hidden>
        <defs>
          <linearGradient id={`choro-${m.choropleth.length}`} x1="0" y1="1" x2="1" y2="0">
            {m.choropleth.map((c, i) => (
              <stop key={i} offset={i / (m.choropleth.length - 1)} stopColor={c} />
            ))}
          </linearGradient>
        </defs>
      </svg>
      {SECTIONS.map((sec) => (
        <section key={sec.title} aria-label={t(sec.title, lang)}>
          <p className="px-2 pt-2 pb-1 text-[11.5px] font-semibold text-faint">{t(sec.title, lang)}</p>
          {sec.rows.map((row) => {
            const on = row.toggle ? layers[row.toggle] : (row.chips ?? []).some((c) => isOn(c.key));
            return (
              <div key={row.label} className="flex min-h-9 flex-wrap items-center gap-x-2 gap-y-1 rounded-xl px-2 py-1 hover:bg-hover" title={row.hint ? t(row.hint, lang) : undefined}>
                {(() => {
                  const sample = (
                    <svg viewBox="0 0 26 16" className={clsx("h-[18px] w-[30px] shrink-0 overflow-hidden rounded-[5px] ring-1 ring-line transition-opacity", on ? "opacity-100" : "opacity-45")} style={{ background: m.land }} aria-hidden>
                      {row.sample(m)}
                    </svg>
                  );
                  if (row.chips) return rowName(row.label, row.chips, on, t(row.label, lang), sample);
                  return (
                    <>
                      {sample}
                      <span className={clsx("mr-auto text-[13px]", on ? "text-ink" : "text-muted")}>{t(row.label, lang)}</span>
                    </>
                  );
                })()}
                {row.chips && chips(row.chips, t(row.label, lang))}
                {row.toggle && (
                  <button onClick={() => toggleLayer(row.toggle!)} aria-pressed={layers[row.toggle]} aria-label={t(row.label, lang)} className="flex rounded-full outline-none focus-visible:ring-2 focus-visible:ring-accent">
                    <Switch on={layers[row.toggle]} />
                  </button>
                )}
              </div>
            );
          })}
        </section>
      ))}
      <section aria-label={t("onScreen", lang)}>
        <p className="px-2 pt-2 pb-1 text-[11.5px] font-semibold text-faint">{t("onScreen", lang)}</p>
        <div className="flex min-h-9 flex-wrap items-center gap-x-2 gap-y-1 px-2 py-1">
          {rowName("display", DISPLAY_CHIPS, DISPLAY_CHIPS.some((c) => isOn(c.key)), t("menuShow", lang))}
          {chips(DISPLAY_CHIPS, t("onScreen", lang))}
        </div>
      </section>

      <div className="mt-1.5 flex flex-wrap items-center gap-1.5 border-t border-line px-1.5 pt-2.5 pb-1">
        {tools.map((tool) => (
          <button
            key={tool.key}
            onClick={tool.onClick}
            aria-pressed={tool.on}
            aria-label={t(tool.key, lang)}
            title={t(tool.key, lang)}
            className={clsx("grid size-8 place-items-center rounded-[10px] outline-none transition-colors focus-visible:ring-2 focus-visible:ring-accent", tool.on ? "bg-accent-soft text-accent" : "bg-hover text-muted hover:text-ink")}
          >
            {tool.icon}
          </button>
        ))}
        <span className="flex-1" />
        <Segmented label={t("appearance", lang)}>
          {APPEARANCES.map((a) => (
            <ChipButton key={a.id} role="radio" on={appearance === a.id} onClick={() => setAppearance(a.id)} label={t(a.label, lang)}>
              <a.icon className="size-3" strokeWidth={2.2} />
            </ChipButton>
          ))}
        </Segmented>
        <Segmented label={t("language", lang)}>
          {LANGS.map((l) => (
            <ChipButton key={l.id} role="radio" on={lang === l.id} onClick={() => setLang(l.id)}>
              {l.label}
            </ChipButton>
          ))}
        </Segmented>
      </div>
      <div className="flex items-center justify-between px-2 pt-1.5 text-[10.5px] text-faint">
        <span>{t("license", lang)}</span>
        <a href={REPO_URL} target="_blank" rel="noreferrer" className="grid size-6 place-items-center rounded-md hover:bg-hover hover:text-ink" aria-label="GitHub">
          <svg viewBox="0 0 16 16" className="size-3.5" fill="currentColor" aria-hidden>
            <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
          </svg>
        </a>
      </div>
    </div>
  );
}
