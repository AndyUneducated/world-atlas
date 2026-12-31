/**
 * Development only (not in the build, which bundles index.html alone): flags side by side at the sizes the site
 * draws them, for reviewing them as a set. /flags.html shows every country and territory; ?c=<entity id> that
 * entity's flag and those under it, ?c=parties and ?c=orgs the parties' and organisations', ?c=blocs the blocs' and party internationals', ?c=plates every state's licence plates, ?c=charges every charge,
 * ?c=layouts the city flag layouts, and ?c=records&f=<name> the flag records of /flag-preview/<name>.json.
 */
import { createRoot } from "react-dom/client";
import { Flag } from "./components/Emblem";
import { LicencePlate } from "./components/LicencePlate";
import { CHARGES } from "./lib/charges";
import { cityFlag } from "./lib/cityFlags";
import { FLAG_LAYOUT_VALUES } from "./lib/types";
import { BASE_URL, EMPTY_FC } from "./lib/data";
import { displayName, hasFlag, isWithin, nameIn, stateOf, withFlag, type FlagSpec } from "./lib/read";
import { LAYER_FILES, type AtlasData, type Entity } from "./lib/types";
import { useAtlas } from "./store";
import "./index.css";

const q = new URLSearchParams(location.search);
const pick = q.get("c") ?? "";

function members(data: AtlasData): [string, Entity[]][] {
  const all = Object.values(data.entities).filter(hasFlag);
  const under = (id: string) =>
    all.filter(
      (e) =>
        isWithin(e, id) || isWithin(stateOf(data, e) ?? e, id),
    );
  if (pick === "parties")
    return [["parties", all.filter((e) => e.kind === "party")]];
  if (pick === "orgs")
    return [["organisations", all.filter((e) => e.kind === "organization")]];
  if (pick === "blocs")
    return [["blocs and party internationals", all.filter((e) => e.kind === "bloc")]];
  if (pick) return [[pick in data.entities ? displayName(data.entities[pick], "zh") : pick, under(pick)]];
  return [
    [
      "countries and territories",
      all.filter(
        (e) =>
          e.kind === "division" &&
          (e.subtype === "country" || e.subtype === "dependency"),
      ),
    ],
  ];
}

/** ?c=plates: every state's sample plate, its first divisions' and its special series (M274). */
function Plates({ data }: { data: AtlasData }) {
  const all = Object.values(data.entities);
  return (
    <div style={{ padding: 16, display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(430px, 1fr))", gap: 10 }}>
      {all
        .flatMap((e) => ((e.kind === "division" || e.kind === "bloc") && e.plates?.sample ? [{ e, plates: e.plates, sample: e.plates.sample }] : []))
        .map(({ e, plates, sample }) => (
          <figure key={e.id} style={{ margin: 0, background: "#fff", padding: 10, borderRadius: 8 }}>
            <figcaption style={{ font: "12px system-ui", marginBottom: 6 }}>{displayName(e, "zh")}</figcaption>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
              <LicencePlate data={data} entity={e} text={sample} size={24} />
              {(e.kind === "division" ? e.children : []).slice(0, 5).map((id) => {
                const c = data.entities[id];
                return c.kind === "division" && c.plate_sample && <LicencePlate key={id} data={data} entity={c} text={c.plate_sample} size={19} />;
              })}
              {plates.series?.map((s) => (
                <LicencePlate key={nameIn(s, "en")} data={data} entity={data.entities[s.in ?? ""] ?? e} text={s.sample} style={s.style} size={19} />
              ))}
            </div>
          </figure>
        ))}
    </div>
  );
}

/** ?c=charges: every charge, white on a dark tile at three sizes, then dark on a light one. */
function Charges() {
  const names = Object.keys(CHARGES).sort();
  return (
    <div
      style={{
        padding: 16,
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(118px, 1fr))",
        gap: 8,
      }}
    >
      {names.map((n) => (
        <figure
          key={n}
          style={{
            margin: 0,
            background: "#1d3a5f",
            padding: 6,
            borderRadius: 6,
            color: "#fff",
          }}
        >
          <svg viewBox="0 0 48 48" width={96} height={96}>
            {CHARGES[n]("#1d3a5f")}
          </svg>
          <div style={{ display: "flex", gap: 4, alignItems: "end" }}>
            <svg viewBox="0 0 48 48" width={28} height={28}>
              {CHARGES[n]("#1d3a5f")}
            </svg>
            <svg viewBox="0 0 48 48" width={14} height={14}>
              {CHARGES[n]("#1d3a5f")}
            </svg>
          </div>
          <figcaption style={{ font: "11px system-ui" }}>{n}</figcaption>
        </figure>
      ))}
    </div>
  );
}

/** ?c=layouts: every layout in one set of sample colours with a lion. */
function Layouts() {
  const colors = ["#C8102E", "#FFFFFF", "#0B3A75", "#E9B949", "#1E6B3A"];
  return (
    <div
      style={{
        padding: 16,
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))",
        gap: 8,
      }}
    >
      {FLAG_LAYOUT_VALUES.map((l) => (
        <figure key={l} style={{ margin: 0 }}>
          <svg viewBox="0 0 60 40" width={132} height={88}>
            {cityFlag(
              {
                layout: l,
                colors,
                charge: "lion",
                charge_color: "#E9B949",
                text: "ABC",
              },
              `s-${l}`,
              { zh: "样", en: "Sample" },
            )}
          </svg>
          <figcaption style={{ font: "11px system-ui" }}>{l}</figcaption>
        </figure>
      ))}
    </div>
  );
}

/** ?c=records&f=<group>: the flags of a design-record file as pipeline/flagpreview.py wrote them, drawn on the built
 * entities (names, parents) but with the new specs. */
function Records({
  data,
  list,
}: {
  data: AtlasData;
  list: { id: string; flag: FlagSpec | undefined; era?: string }[];
}) {
  return (
    <div
      style={{
        padding: 16,
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))",
        gap: 10,
      }}
    >
      {list.map((r) => {
        // a record of a card not built yet is drawn as a city's flag would be
        const e = withFlag(data.entities[r.id] ?? { id: r.id, names: { zh: r.id, en: r.id }, kind: "division", subtype: "locality" }, r.flag);
        return (
          <figure
            key={r.id}
            style={{
              margin: 0,
              background: "#f7f5f0",
              padding: 6,
              borderRadius: 6,
            }}
          >
            <Flag entity={e} size={136} />
            <div
              style={{
                display: "flex",
                gap: 6,
                alignItems: "end",
                marginTop: 4,
              }}
            >
              <Flag entity={e} size={42} />
              <Flag entity={e} size={20} />
            </div>
            <figcaption style={{ font: "11px system-ui", marginTop: 3 }}>
              {displayName(e, "zh")}{" "}
              <span style={{ color: "#888" }}>
                {r.id} · {r.era}
              </span>
            </figcaption>
          </figure>
        );
      })}
    </div>
  );
}

function Sheet({
  data,
  records,
}: {
  data: AtlasData;
  records?: { id: string; flag: FlagSpec | undefined; era?: string }[];
}) {
  if (records) return <Records data={data} list={records} />;
  if (pick === "plates") return <Plates data={data} />;
  if (pick === "charges") return <Charges />;
  if (pick === "layouts") return <Layouts />;
  return (
    <div style={{ padding: 16 }}>
      {members(data).map(([title, list]) => (
        <section key={title}>
          <h2 style={{ font: "600 15px system-ui" }}>
            {title} · {list.length}
          </h2>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))",
              gap: 10,
            }}
          >
            {list.map((e) => (
              <figure
                key={e.id}
                style={{
                  margin: 0,
                  background: "#f7f5f0",
                  padding: 6,
                  borderRadius: 6,
                }}
              >
                <Flag entity={e} size={136} />
                <div
                  style={{
                    display: "flex",
                    gap: 6,
                    alignItems: "end",
                    marginTop: 4,
                  }}
                >
                  <Flag entity={e} size={42} />
                  <Flag entity={e} size={20} />
                </div>
                <figcaption style={{ font: "11px system-ui", marginTop: 3 }}>
                  {displayName(e, "zh")} <span style={{ color: "#888" }}>{e.id}</span>
                </figcaption>
              </figure>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

/** The entities alone: the sheet draws no map, and the map layers (buildings above all) are too large to load here. */
async function loadSheet(): Promise<AtlasData> {
  const get = (f: string) => fetch(`${BASE_URL}data/${f}`).then((r) => r.json());
  const [manifest, entities] = await Promise.all([get("manifest.json"), get("entities.json")]);
  const layers = Object.fromEntries(LAYER_FILES.map((n) => [n, EMPTY_FC])) as AtlasData["layers"];
  return { manifest, entities, layers, graph: { nodes: [], edges: [] } as unknown as AtlasData["graph"] };
}

loadSheet().then(async (data) => {
  useAtlas.setState({ data });
  const records =
    pick === "records"
      ? await fetch(`/flag-preview/${q.get("f")}.json?t=${Date.now()}`).then(
          (r) => r.json(),
        )
      : undefined;
  createRoot(document.getElementById("root")!).render(
    <Sheet data={data} records={records} />,
  );
});
