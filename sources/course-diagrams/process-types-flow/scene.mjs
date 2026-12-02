/**
 * Visualize v3.1.0 scene source (SVG step-through, Engine C style).
 * Authoring rebuild: clone Visualize at visualize-pin.json commit, copy this folder
 * into examples/process-types-flow, then run from that tree:
 *   node scripts/build.mjs examples/process-types-flow
 *   node scripts/export-svg.mjs dist/process-types-flow.html --step k --frame --out step-k.svg
 * Offline embed: python3 builder/course_diagram_visualize.py process-types-flow
 * (or hand-update embed.json from the exported frames; commit scene plus embed only).
 */
import { dotX, trace } from "./model.mjs";

export const meta = {
  id: "process-types-flow",
  title: "One unit moving through a line",
  question: "Where is the unit?",
  look: "drawing",
  engine: "svg",
  voice: false,
};

export function stepsForEmbed() {
  const rail = [
    { x: 68, label: "Input" },
    { x: 200, label: "Process" },
    { x: 332, label: "Output" },
  ];
  return trace().map((row, i) => {
    const cx = 68 + dotX(row.stage) * 264;
    const lit = row.stage;
    const boxes = rail
      .map(
        (b) =>
          `<rect x="${b.x - 44}" y="28" width="88" height="52" rx="8" class="vb${
            (lit === "queue" && b.label === "Input") ||
            (lit === "process" && b.label === "Process") ||
            (lit === "done" && b.label === "Output") ||
            (lit === "idle" && b.label === "Output")
              ? " on"
              : ""
          }"/>`,
      )
      .join("");
    const labels = rail
      .map((b) => `<text x="${b.x}" y="58" class="vt" text-anchor="middle">${b.label}</text>`)
      .join("");
    const svg =
      `<line x1="68" y1="54" x2="332" y2="54" class="xa"/>` +
      boxes +
      labels +
      `<circle cx="${cx.toFixed(1)}" cy="54" r="9" class="vp"/>`;
    return { index: i, caption: row.caption, viewBox: "0 0 400 100", svg };
  });
}