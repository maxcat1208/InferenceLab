"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { parse, sample, histogram, delta, compare } = require("./analyzer.js");
const header = "concurrency,start_ms,ttft_ms,latency_ms,input_tokens,output_tokens\n";
const valid = "1,0,4,10,20,3";
const one = row => parse(header + row).get(1);
const invalid = (data, code, line = 0) => assert.throws(() => parse(data), { code, line });

test("bundled examples exactly match synthetic downloads", () => {
  for (let i = 0; i < 2; i++) {
    const name = i ? "sample-b.csv" : "sample-a.csv";
    const text = fs.readFileSync(path.join(__dirname, name), "utf8").replace(/\r\n/g, "\n");
    assert.equal(text, sample(i));
    const data = parse(text);
    assert.deepEqual([...data.keys()], [1, 2, 4, 8, 16]);
    for (const [level, d] of data) {
      assert.equal(d.n, 128);
      assert.equal(d.peak, level);
    }
  }
  const [a, b] = [0, 1].map(i => parse(sample(i)).get(4));
  assert.deepEqual([a.p95, b.p95], [108, 203]);
  assert.deepEqual([a.throughput.toFixed(2), b.throughput.toFixed(2)], ["263.39", "312.97"]);
  assert.deepEqual(compare(a, b).flags, ["p95"]);
});
test("wall time includes idle gaps and counts concurrent requests once", () => {
  const group = parse(header + "2,20,2,10,2,5\n2,0,1,10,2,4\n2,0,1,5,2,3").get(2);
  assert.equal(group.throughput, 400);
  assert.equal(group.peak, 2);
  assert.equal(group.p50, 1);
  assert.equal(group.end95, 10);
});
test("microsecond precision, matching boundaries and UTF-8 BOM", () => {
  const group = parse("\uFEFF" + header.replace("\n", "\r\n") +
    "1,0.1,0.1,0.2,9,2\r\n1,0.3,0.002,0.2,9,2\r\n").get(1);
  assert.equal(group.throughput, 10000);
  assert.equal(group.p50, 0.002);
  assert.equal(group.p95, 0.1);
});
test("single-token rows contribute to throughput and latency, never decode", () => {
  const group = one("1,0,5,5,3,1");
  assert.equal(group.throughput, 200);
  assert.equal(group.p99, 5);
  assert.equal(group.tpot, null);
  assert.equal(group.decode, null);
  assert.equal(group.decoded, 0);
  assert.equal(one(valid).tpot, 3);
  assert.equal(one(valid).decode, 1000 / 3);
});
test("nearest-rank percentiles and per-request decode distributions", () => {
  const d = one(Array.from({ length: 100 }, (_, i) =>
    [1, i * 200, i + 1, (i + 1) * 2, 4, 2].join(",")).join("\n"));
  assert.deepEqual([d.p50, d.p95, d.p99], [50, 95, 99]);
  assert.equal(d.decode, 1000 / 51);
  assert.equal(d.tpot, 50);
});
test("first histogram bin includes zero, other bins exclude their left edge", () => {
  const bins = histogram([0, 1, 1.001, 5], [2, 3]);
  assert.equal(bins.step, 1);
  assert.deepEqual(bins.shares, [[50, 25, 0, 0, 25], [0, 50, 50, 0, 0]]);
  assert.deepEqual(histogram([0], undefined).shares[1], Array(5).fill(null));
});
test("mismatched workloads, missing levels and mixed samples suppress deltas", () => {
  const a = one(valid);
  assert.equal(compare(a, null).reason, "missing");
  assert.equal(compare(a, a, true).reason, "mixed");
  assert.equal(compare(a, one("1,0,4,10,22,3")).reason, "lengths");
  assert.equal(compare(a, one(valid + "\n1,11,4,10,20,3")).reason, "lengths");
  assert.equal(delta(0, 42), null);
  assert.equal(delta(null, 42), null);
  assert.equal(delta(20, 15), -25);
});
test("alerts include exactly five percent and skip a zero baseline", () => {
  const a = { throughput: 100, p95: 100, decode: 100 };
  const b = { throughput: 95, p95: 105, decode: 95 };
  assert.deepEqual(compare(a, b).flags, ["throughput", "p95", "decode"]);
  assert.deepEqual(compare({ ...a, p95: 0 }, a).flags, []);
});
test("strict numeric CSV rejects extra columns, malformed headers and text", () => {
  invalid(header, "empty");
  invalid("bogus\n" + valid, "header", 1);
  for (const bad of ["=1+2", "-1", "1e3", "1.1234", "<b>", "NaN", "Infinity", " 1", "", "1,2"]) {
    invalid(header + valid + "\n1," + bad + ",4,10,20,3", "number", 3);
  }
});
test("timing, output lengths and concurrency bounds", () => {
  for (const row of ["1,0,9,8,1,1", "1,0,9,9,1,2"]) invalid(header + row, "timing", 2);
  for (const row of ["0,0,1,2,1,2", "1,0,1,2,1,0", "1,0,0,0,4,1"]) invalid(header + row, "range", 2);
  invalid(header + valid + "\n1,9.999,1,3,4,1", "overlap", 3);
});
test("size, row and distinct-level limits fail closed", () => {
  invalid("x".repeat(2097153), "size");
  invalid(header + (valid + "\n").repeat(30001), "count");
  invalid(header + Array.from({length:17}, (_, i) => [i+1,0,1,2,1,2].join(",")).join("\n"), "count", 18);
});

test("fractional millisecond inputs at the 5% boundary still trigger alerts", () => {
  const run = (first, end, count = 1) => one([1, 0, first, end, 1, count].join(","));
  assert.deepEqual(compare(run(.100, 1), run(.105, 1)).flags, ["p95"]);
  assert.deepEqual(compare(run(0, .057), run(0, .060)).flags, ["throughput"]);
  assert.deepEqual(compare(run(0, .057, 2), run(0, .060, 2)).flags, ["throughput", "decode"]);
  assert.deepEqual(compare(run(.100, 1), run(.104, 1)).flags, []);
  assert.deepEqual(compare(run(0, .057, 2), run(0, .059, 2)).flags, []);
});
