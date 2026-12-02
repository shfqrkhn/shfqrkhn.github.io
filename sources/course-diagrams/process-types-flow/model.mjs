/** Unit flow along an input, process and output line. Pure model for captions and tests. */

/** @typedef {{ stage: 'queue'|'process'|'done'|'idle'; index: number }} FlowState */

/** @typedef {{ stage: 'queue'|'process'|'done'; caption: string }} FlowStep */

export const STAGES = ["queue", "process", "done", "idle"];

/**
 * One unit moves queue to process to done, then the line idles.
 * @returns {FlowStep[]}
 */
export function trace() {
  return [
    { stage: "queue", caption: "A new unit waits in the input queue on the left." },
    { stage: "process", caption: "The unit enters the process stage in the middle." },
    { stage: "done", caption: "Finished work leaves to the output queue on the right." },
    { stage: "idle", caption: "The line is ready for the next unit." },
  ];
}

/** Dot position along the rail from 0 (input) to 1 (output). */
export function dotX(stage) {
  if (stage === "queue") return 0.08;
  if (stage === "process") return 0.5;
  if (stage === "done") return 0.92;
  return 0.92;
}