"use client";

import "@arcgis/core/assets/esri/themes/dark/main.css";
import { useEffect, useRef, useState } from "react";
import type MapView from "@arcgis/core/views/MapView";
import type Layer from "@arcgis/core/layers/Layer";

type LayerKey = "supply" | "return" | "valve" | "ets" | "plant" | "qa";

const LAYERS: { key: LayerKey; label: string; swatch: string; shape: "line" | "dot" | "square" | "fill" | "triangle" }[] = [
  { key: "supply", label: "Supply main", swatch: "var(--color-supply)", shape: "line" },
  { key: "return", label: "Return main", swatch: "var(--color-return)", shape: "line" },
  { key: "valve", label: "Valve", swatch: "#ffffff", shape: "dot" },
  { key: "ets", label: "Energy transfer station", swatch: "var(--color-supply)", shape: "square" },
  { key: "plant", label: "Cooling plant", swatch: "#b0b0b0", shape: "fill" },
  { key: "qa", label: "QA issue", swatch: "var(--color-qa-error)", shape: "triangle" },
];

export type QaIssue = {
  id: string;
  rule: string;
  severity: "error" | "warning";
  message: string;
  coordinates: [number, number];
};

type Status = { state: "loading" } | { state: "ready" } | { state: "error"; reason: string };

export function TwinMap({ focus }: { focus: QaIssue | null }) {
  const container = useRef<HTMLDivElement>(null);
  const viewRef = useRef<MapView | null>(null);
  const layersRef = useRef<Partial<Record<LayerKey, Layer>>>({});
  const [status, setStatus] = useState<Status>({ state: "loading" });
  const [visible, setVisible] = useState<Record<LayerKey, boolean>>({
    supply: true,
    return: true,
    valve: true,
    ets: true,
    plant: true,
    qa: true,
  });

  useEffect(() => {
    let cancelled = false;
    let view: MapView | undefined;

    (async () => {
      const [
        { default: esriConfig },
        { default: ArcGISMap },
        { default: MapViewCtor },
        { default: GeoJSONLayer },
        { default: TileLayer },
        { default: Basemap },
        { default: SizeVariable },
      ] = await Promise.all([
        import("@arcgis/core/config"),
        import("@arcgis/core/Map"),
        import("@arcgis/core/views/MapView"),
        import("@arcgis/core/layers/GeoJSONLayer"),
        import("@arcgis/core/layers/TileLayer"),
        import("@arcgis/core/Basemap"),
        import("@arcgis/core/renderers/visualVariables/SizeVariable"),
      ]);

      // Optional and public by design: restrict it by HTTP referrer in the ArcGIS location platform.
      const apiKey = process.env.NEXT_PUBLIC_ARCGIS_API_KEY;
      if (apiKey) esriConfig.apiKey = apiKey;

      const basemap = apiKey
        ? "arcgis/dark-gray"
        : new Basemap({
            baseLayers: [
              new TileLayer({
                url: "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer",
              }),
            ],
          });

      const mainPopup = {
        title: "{flow} main, DN{diameter_mm}",
        content: "Source: {source_ref}",
      };
      const mains = (flow: "SUPPLY" | "RETURN", color: string) =>
        new GeoJSONLayer({
          url: "/data/ChilledWaterMain.geojson",
          title: `${flow.toLowerCase()} main`,
          definitionExpression: `flow = '${flow}'`,
          popupTemplate: mainPopup,
          renderer: {
            type: "simple",
            symbol: { type: "simple-line", color, width: 2 },
            visualVariables: [
              new SizeVariable({
                field: "diameter_mm",
                stops: [
                  { value: 150, size: 1.5 },
                  { value: 400, size: 3 },
                  { value: 800, size: 5 },
                ],
              }),
            ],
          },
        });

      const layers: Record<LayerKey, Layer> = {
        plant: new GeoJSONLayer({
          url: "/data/CoolingPlant.geojson",
          title: "cooling plant",
          popupTemplate: { title: "{name}" },
          renderer: {
            type: "simple",
            symbol: { type: "simple-fill", color: [176, 176, 176, 0.18], outline: { color: "#b0b0b0", width: 1 } },
          },
        }),
        return: mains("RETURN", "#e58a3a"),
        supply: mains("SUPPLY", "#4cc3e6"),
        ets: new GeoJSONLayer({
          url: "/data/EnergyTransferStation.geojson",
          title: "energy transfer stations",
          popupTemplate: {
            title: "{asset_id}, {building}",
            content: "Capacity {capacity_rt} RT<br>Source: {source_ref}",
          },
          renderer: {
            type: "simple",
            symbol: { type: "simple-marker", style: "square", size: 9, color: "#0d0d0d", outline: { color: "#4cc3e6", width: 1.5 } },
          },
        }),
        valve: new GeoJSONLayer({
          url: "/data/Valve.geojson",
          title: "valves",
          popupTemplate: { title: "{asset_id}", content: "{valve_type}, {status}<br>Source: {source_ref}" },
          renderer: {
            type: "simple",
            symbol: { type: "simple-marker", style: "circle", size: 6, color: "#ffffff", outline: { color: "#0d0d0d", width: 1 } },
          },
        }),
        qa: new GeoJSONLayer({
          url: "/data/qa_issues.geojson",
          title: "QA issues",
          popupTemplate: { title: "{rule} ({severity})", content: "{message}<br>Source: {source_ref}" },
          renderer: {
            type: "unique-value",
            field: "severity",
            uniqueValueInfos: [
              {
                value: "error",
                label: "error",
                symbol: { type: "simple-marker", style: "circle", size: 14, color: [240, 82, 91, 0.25], outline: { color: "#f0525b", width: 2 } },
              },
              {
                value: "warning",
                label: "warning",
                symbol: { type: "simple-marker", style: "triangle", size: 14, color: [232, 197, 71, 0.25], outline: { color: "#e8c547", width: 2 } },
              },
            ],
          },
        }),
      };
      layersRef.current = layers;

      const map = new ArcGISMap({
        basemap,
        layers: [layers.plant, layers.return, layers.supply, layers.ets, layers.valve, layers.qa],
      });

      if (cancelled || !container.current) return;
      view = new MapViewCtor({
        container: container.current,
        map,
        center: [55.177, 24.908],
        zoom: 15,
        constraints: { minZoom: 12, maxZoom: 20, snapToZoom: false },
        navigation: { actionMap: { mouseWheel: "none" } },
        popup: { dockEnabled: false },
      });
      view.ui.move("zoom", "top-right");
      viewRef.current = view;

      await view.when();
      const extent = await (layers.supply as InstanceType<typeof GeoJSONLayer>).queryExtent();
      if (!cancelled && extent.extent) await view.goTo(extent.extent.expand(1.3), { animate: false });
      if (!cancelled) setStatus({ state: "ready" });
    })().catch((err: unknown) => {
      if (!cancelled) setStatus({ state: "error", reason: err instanceof Error ? err.message : "unknown error" });
    });

    return () => {
      cancelled = true;
      view?.destroy();
      viewRef.current = null;
    };
  }, []);

  useEffect(() => {
    for (const [key, layer] of Object.entries(layersRef.current)) {
      if (layer) layer.visible = visible[key as LayerKey];
    }
  }, [visible, status]);

  useEffect(() => {
    const view = viewRef.current;
    if (!focus || !view || status.state !== "ready") return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    view
      .goTo({ center: focus.coordinates, zoom: 19 }, { animate: !reduce, duration: 600 })
      .catch(() => undefined);
  }, [focus, status]);

  return (
    <div className="grid gap-px bg-line lg:grid-cols-[1fr_16rem]">
      <div className="relative min-h-[28rem] bg-surface lg:min-h-[36rem]">
        <div
          ref={container}
          className="twin-map absolute inset-0"
          role="region"
          aria-label="Map of the District 7 chilled water network and QA issues"
        />
        {status.state !== "ready" && (
          <div className="absolute inset-0 grid place-items-center bg-surface p-6 text-center" aria-live="polite">
            {status.state === "loading" ? (
              <p className="font-mono text-sm text-fg-2">Loading ArcGIS map and pipeline output…</p>
            ) : (
              <p className="max-w-sm text-sm text-fg-2">
                The map could not load ({status.reason}). The QA table below still lists every issue the
                pipeline found.
              </p>
            )}
          </div>
        )}
      </div>

      <fieldset className="bg-surface p-5">
        <legend className="sr-only">Map layers</legend>
        <p className="mb-4 font-mono text-xs uppercase tracking-[0.1em] text-fg-3">Layers</p>
        <ul className="space-y-1">
          {LAYERS.map((l) => (
            <li key={l.key}>
              <label htmlFor={`layer-${l.key}`} className="flex min-h-11 items-center gap-3 text-sm text-fg-2 hover:text-fg">
                <input
                  id={`layer-${l.key}`}
                  type="checkbox"
                  className="size-4 accent-[var(--color-supply)]"
                  checked={visible[l.key]}
                  onChange={(e) => setVisible((v) => ({ ...v, [l.key]: e.target.checked }))}
                />
                <Swatch color={l.swatch} shape={l.shape} />
                {l.label}
              </label>
            </li>
          ))}
        </ul>
        <p className="mt-6 text-xs leading-relaxed text-fg-3">
          Line width follows pipe diameter. Scroll zoom is off so the page scrolls; use the + and − buttons.
        </p>
      </fieldset>
    </div>
  );
}

function Swatch({ color, shape }: { color: string; shape: (typeof LAYERS)[number]["shape"] }) {
  if (shape === "line") return <span aria-hidden className="h-0.5 w-5" style={{ background: color }} />;
  if (shape === "dot") return <span aria-hidden className="size-2.5 rounded-full" style={{ background: color }} />;
  if (shape === "square") return <span aria-hidden className="size-2.5 border-2" style={{ borderColor: color }} />;
  if (shape === "triangle")
    return (
      <svg aria-hidden viewBox="0 0 10 10" className="size-3">
        <path d="M5 1 9.5 9h-9z" fill="none" stroke="var(--color-qa-warning)" strokeWidth="1.5" />
      </svg>
    );
  return <span aria-hidden className="size-3 border" style={{ borderColor: color, background: "rgb(176 176 176 / 0.18)" }} />;
}
