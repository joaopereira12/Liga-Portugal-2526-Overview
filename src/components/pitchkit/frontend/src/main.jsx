/**
 * Streamlit component that draws PitchKit charts.
 *
 * Implements the Streamlit component message protocol directly
 * (componentReady -> render -> setFrameHeight), without streamlit-component-lib,
 * which would bundle a second copy of React.
 *
 * args.kind picks the chart:
 *   "pizza"   -> <PizzaChart>  (args: metrics, series, groups)
 *   "radar"   -> <RadarChart>  (args: metrics, series)
 *   "heatmap" -> <Pitch> + <Heatmap> + <Scatter>  (args: points, bins, colorMin, colorMax)
 */
import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Heatmap, Pitch, PizzaChart, RadarChart, Scatter } from "@pitchkit/react";

const PITCH_ASPECT = 120 / 80; // StatsBomb

// --- Streamlit protocol ---------------------------------------------------

function sendToStreamlit(type, data = {}) {
  window.parent.postMessage({ isStreamlitMessage: true, type, ...data }, "*");
}

function useStreamlitRender() {
  const [render, setRender] = useState(null);
  useEffect(() => {
    const onMessage = (event) => {
      if (event.data?.type === "streamlit:render") {
        setRender({ args: event.data.args ?? {}, theme: event.data.theme ?? null });
      }
    };
    window.addEventListener("message", onMessage);
    sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });
    return () => window.removeEventListener("message", onMessage);
  }, []);
  return render;
}

/** Keeps the iframe height equal to the content height (only after the first render). */
function useFrameHeight(ref, ready) {
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || !ready) return;
    let last = -1;
    const update = () => {
      const h = Math.ceil(el.getBoundingClientRect().height);
      if (h !== last) {
        last = h;
        sendToStreamlit("streamlit:setFrameHeight", { height: h });
      }
    };
    const observer = new ResizeObserver(update);
    observer.observe(el);
    update();
    return () => observer.disconnect();
  }, [ref, ready]);
}

/** Container width (density layers need fixed pixels). */
function useWidth(ref) {
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => {
      const w = Math.floor(entries[0]?.contentRect.width ?? 0);
      setWidth((prev) => (prev === w ? prev : w));
    });
    observer.observe(el);
    setWidth(Math.floor(el.getBoundingClientRect().width));
    return () => observer.disconnect();
  }, [ref]);
  return width;
}

// --- Theme: PitchKit CSS variables from the Streamlit theme ---------------

function themeVars(theme) {
  if (!theme) return {};
  const dark = theme.base === "dark";
  return {
    "--pitch-chart-text": theme.textColor,
    "--pitch-chart-surface": theme.backgroundColor,
    // neutral greys (PitchKit's defaults are green-tinted, which looked beige
    // behind the team colours)
    "--pitch-chart-muted": dark ? "rgba(250,250,250,0.55)" : "#8a8f98",
    "--pitch-axis": dark ? "rgba(250,250,250,0.16)" : "#d7dade",
    "--pitch-grid": dark ? "rgba(250,250,250,0.05)" : "#f1f2f4",
    "--pitch-tooltip-bg": "rgba(17,17,17,0.92)",
    fontFamily: theme.font,
    color: theme.textColor,
  };
}

// --- Charts ---------------------------------------------------------------

function PizzaView({ args }) {
  return (
    <div style={{ maxWidth: args.maxWidth ?? 560, margin: "0 auto" }}>
      <PizzaChart
        metrics={args.metrics ?? []}
        series={args.series ?? []}
        groups={args.groups ?? undefined}
      />
    </div>
  );
}

function RadarView({ args }) {
  const series = args.series ?? [];
  // series colours also go into the CSS variables, as a fallback for `color`
  const vars = Object.fromEntries(
    series.filter((s) => s.color).map((s, i) => [`--pitch-series-${i + 1}`, s.color]),
  );
  return (
    <div style={{ maxWidth: args.maxWidth ?? 560, margin: "0 auto", ...vars }}>
      <RadarChart metrics={args.metrics ?? []} series={series} />
    </div>
  );
}

function HeatmapView({ args }) {
  const ref = useRef(null);
  const width = useWidth(ref);
  const points = args.points ?? [];
  const [binsX, binsY] = args.bins ?? [12, 8];

  return (
    <div ref={ref}>
      {width > 0 && (
        <Pitch
          type="statsbomb"
          width={width}
          height={Math.round(width / PITCH_ASPECT)}
          appearance={{ linesOnTop: true, stripes: true }}
        >
          <Heatmap
            data={points}
            x={(d) => d[0]}
            y={(d) => d[1]}
            binsX={binsX}
            binsY={binsY}
            colorMin={args.colorMin ?? "#0f3d24"}
            colorMax={args.colorMax ?? "#fb923c"}
            style={{ opacity: 0.9 }}
          />
          {points.length <= (args.maxPoints ?? 500) && (
          <Scatter
            data={points}
            x={(d) => d[0]}
            y={(d) => d[1]}
            r={1.5}
            fill="white"
            fillOpacity={0.35}
          />
          )}
        </Pitch>
      )}
    </div>
  );
}

const VIEWS = { pizza: PizzaView, radar: RadarView, heatmap: HeatmapView };

function App() {
  const render = useStreamlitRender();
  const ref = useRef(null);
  useFrameHeight(ref, render !== null);

  const View = render ? VIEWS[render.args.kind] : null;
  return (
    <div ref={ref} style={themeVars(render?.theme)}>
      {render && !View && <p>Unknown chart: {String(render.args.kind)}</p>}
      {View && <View args={render.args} />}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
