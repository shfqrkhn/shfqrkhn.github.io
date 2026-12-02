import assert from "node:assert/strict";
import test from "node:test";
import { dotX, trace } from "./model.mjs";

test("trace covers queue, process, done and idle", () => {
  const steps = trace();
  assert.equal(steps.length, 4);
  assert.deepEqual(
    steps.map((s) => s.stage),
    ["queue", "process", "done", "idle"],
  );
});

test("dot moves left to right across stages", () => {
  const xs = trace().map((s) => dotX(s.stage));
  assert.ok(xs[0] < xs[1] && xs[1] < xs[2]);
  assert.equal(xs[2], xs[3]);
});