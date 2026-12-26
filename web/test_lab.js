"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const path = require("node:path");
const {Script} = require("node:vm");
const {trace} = require("./queues.js");
const {sweep} = require("../experiments/speculative-decoding/speculative.js");
const {compare} = require("../experiments/cache-routing/routing.js");
const page = readFileSync(path.join(__dirname, "..", "lab.html"), "utf8");

test("shipping lab has a single parseable inline script and no remote dependencies", () => {
  const scripts = [...page.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.equal(scripts.length, 1);
  new Script(scripts[0][1]);
  assert.match(page, /connect-src 'none'/);
  assert.doesNotMatch(page, /<(?:script|iframe|img)\b[^>]*\bsrc\s*=|\b(?:fetch|sendBeacon|WebSocket|XMLHttpRequest)\s*\(/i);
});
test("all scheduling windows give each drafter exactly half the turns", () => {
  for(let n=2; n<=8; ++n) {
    const shared=trace(n,false), independent=trace(n,true);
    assert.equal(shared.length,2*n);
    assert.equal(independent.length,2*n);
    assert.deepEqual(shared,Array.from({length:2*n},(_,i)=>i%2 ? 3 : 0));
    assert.deepEqual(independent,Array.from({length:2*n},(_,i)=>i%4));
    assert.equal(new Set(independent.slice(0,4)).size,4);
  }
  assert.throws(()=>trace(1,false),RangeError);
});
test("the queue boundary moves with cached work, with no clamping", () => {
  for(let q=0;q<=300;++q) {
    const d=compare([q,90,100],[0,0,80]);
    assert.equal(d.tieQueueA,7000);
    assert.equal(d.winner,q===70?"tie":q<70?"A":"B");
    assert.equal(d.gap,Math.abs(q-70)*100);
  }
  assert.equal(compare([0,0,180],[0,0,80]).tieQueueA,-10000);
  assert.equal(compare([0,0,0],[300,0,300]).tieQueueA,60000);
});
test("speculative speedup compares each batch with its own baseline", () => {
  for (const [batch, selected, best] of [[1, "1.861", 5], [32, "0.773", 0]]) {
    const s=sweep({length:4,accept:90,draft:10,verify:20,batch});
    assert.equal(s.rows[0].speedup,1);
    assert.equal(s.selected.speedup.toFixed(3),selected);
    assert.equal(s.best.length,best);
  }
});
test("zero acceptance and free drafts keep the shortest optimum", () => {
  const s=sweep({length:8,accept:0,draft:0,verify:0,batch:32});
  assert.equal(s.best.length,0);
  assert.ok(s.rows.every(r=>r.committed===1 && r.speedup===1));
  const perfect=sweep({length:8,accept:100,draft:0,verify:0,batch:1});
  assert.equal(perfect.selected.committed,9);
});
