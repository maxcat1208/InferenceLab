/* InferenceLab · Local comparison of completed streaming requests.
 * All input is numeric. Only parsed results are held in memory.
 */
const BenchLab = (() => {
  "use strict";
  const HEADER = "concurrency,start_ms,ttft_ms,latency_ms,input_tokens,output_tokens";
  const MAX_BYTES = 2 * 1024 * 1024;
  const LEVELS = 16, ROWS = 30000;
  const errors = {
    size: ["文件超过 2 MiB。", "File exceeds 2 MiB."],
    header: ["请使用示例中的六列表头，顺序不变。", "Use the six headers in the order shown in the template."],
    empty: ["请提供至少一条成功请求。", "Include at least one successful request."],
    count: ["超过 30,000 行或 16 个并发档。", "Limit the file to 30,000 requests and 16 concurrency levels."],
    number: ["请检查列数和数字格式。", "Check the column count and number format."],
    range: ["并发、时间或词元数超出范围。", "A time, concurrency or token count is out of range."],
    timing: ["总耗时须覆盖首字。多词元输出需要正的解码时间。", "Latency must cover TTFT. Multiple tokens need positive decode time."],
    overlap: ["同时进行的请求超过所标并发，请检查时间原点和并发列。", "Overlapping requests exceed this level. Check time origins and concurrency."],
    read: ["无法读取，请选择 UTF-8 CSV。", "Could not read this file. Choose a UTF-8 CSV."]
  };
  function fail(code, line = 0) {
    throw Object.assign(new Error(errors[code][1]), { code, line });
  }

  // The same fixtures ship beside this module. Each wave starts when the previous one ends.
  function sample(side) {
    const lines = [HEADER];
    [1, 2, 4, 8, 16].forEach((c, i) => {
      let start = 0, finish = 0;
      for (let j = 0; j < 128; j++) {
        const position = (j * 37) % 128;
        const base = [40, 50, 60, 80, 125][i];
        const tail = side === 1 && c >= 4 ? 130 : 35;
        const first = base + (position % 27) + (position >= 116 ? tail : 0);
        const step = (side === 1 ? [10, 11, 11, 13, 17] : [11, 12, 14, 16, 21])[i];
        const latency = first + 64 * step;
        lines.push([c, start, first, latency, 256, 65].join(","));
        finish = Math.max(finish, start + latency);
        if ((j + 1) % c === 0) start = finish;
      }
    });
    return lines.join("\n") + "\n";
  }

  function parse(text) {
    if (typeof text !== "string") fail("read");
    if (text.length > MAX_BYTES || new TextEncoder().encode(text).length > MAX_BYTES) fail("size");
    const lines = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/\n$/, "").split("\n");
    if (lines[0] !== HEADER) fail("header", 1);
    if (lines.length < 2) fail("empty");
    if (lines.length - 1 > ROWS) fail("count");
    const groups = new Map();
    for (let i = 1; i < lines.length; i++) {
      const line = i + 1;
      if (lines[i].length > 100) fail("number", line);
      const fields = lines[i].split(",");
      if (fields.length !== 6 || !fields.every((v, j) =>
        (j >= 1 && j <= 3 ? /^\d{1,10}(?:\.\d{1,3})?$/ : /^\d{1,9}$/).test(v)
      )) fail("number", line);
      const [c, startMs, ttftMs, latencyMs, input, output] = fields.map(Number);
      if (c < 1 || c > 100000 || latencyMs <= 0 || input > 100000000 ||
          output < 1 || output > 100000000) fail("range", line);
      // Compare intervals in integer microseconds to avoid rounding adjacent timestamps.
      const [start, first, latency] = [startMs, ttftMs, latencyMs].map(x => Math.round(x * 1000));
      if (latency < first || (output > 1 && latency === first)) fail("timing", line);
      if (!groups.has(c)) groups.set(c, []);
      if (groups.size > LEVELS) fail("count", line);
      groups.get(c).push({ start, first, latency, input, output, line });
    }
    return new Map([...groups].sort(([a], [b]) => a - b).map(([c, rows]) => [c, summarize(c, rows)]));
  }

  function percentile(sorted, p) {
    return sorted.length ? sorted[Math.ceil(p * sorted.length / 100) - 1] : null;
  }

  function summarize(c, rows) {
    const events = [], first = [], latency = [], step = [], speed = [], sizes = [];
    let tokens = 0;
    for (const r of rows) {
      events.push([r.start, 1, r.line], [r.start + r.latency, -1, r.line]);
      first.push(r.first / 1000);
      latency.push(r.latency / 1000);
      tokens += r.output;
      sizes.push(r.input + "/" + r.output);
      if (r.output > 1) {
        const tpot = (r.latency - r.first) / (1000 * (r.output - 1));
        step.push(tpot);
        speed.push(1000 / tpot);
      }
    }
    events.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let peak = 0, active = 0;
    for (const [, change, line] of events) {
      active += change;
      peak = Math.max(peak, active);
      if (active > c) fail("overlap", line);
    }
    const windowUs = events[events.length - 1][0] - events[0][0];
    for (const a of [first, latency, step, speed]) a.sort((x, y) => x - y);
    return {
      n: rows.length, peak, throughput: tokens * 1000000 / windowUs,
      p50: percentile(first, 50), p95: percentile(first, 95), p99: percentile(first, 99),
      tpot: percentile(step, 50), decode: percentile(speed, 50), decoded: speed.length,
      end95: percentile(latency, 95), first, sizes: sizes.sort().join(",")
    };
  }

  function delta(a, b) {
    return a === null || b === null || a === 0 ? null : (b - a) / a * 100;
  }
  function compare(a, b, mixed = false) {
    if (!a || !b) return { reason: "missing" };
    if (mixed) return { reason: "mixed" };
    if (a.sizes !== b.sizes) return { reason: "lengths" };
    // Guard exact 5% boundaries against rounding in ratios and unit conversions.
    const tolerance = (x, y) => 8 * Number.EPSILON * Math.max(Math.abs(x), Math.abs(y));
    const drop = (x, y) => x !== null && x > 0 && y !== null && y <= x * 0.95 + tolerance(x, y);
    const flags = [];
    if (drop(a.throughput, b.throughput)) flags.push("throughput");
    if (a.p95 > 0 && b.p95 >= a.p95 * 1.05 - tolerance(a.p95, b.p95)) flags.push("p95");
    if (drop(a.decode, b.decode)) flags.push("decode");
    return { flags };
  }

  function histogram(a, b) {
    const arrays = [a || [], b || []];
    const max = arrays.reduce((m, values) => values.reduce((v, x) => Math.max(v, x), m), 0);
    const step = Math.max(1, Math.ceil(max * 1000 / 5)) / 1000;
    const shares = arrays.map(values => {
      const counts = [0, 0, 0, 0, 0];
      for (const n of values) {
        const bin = Math.max(0, Math.ceil(Math.round(n * 1000) / Math.round(step * 1000)) - 1);
        counts[Math.min(4, bin)]++;
      }
      return counts.map(count => values.length ? count / values.length * 100 : null);
    });
    return { step, shares };
  }
  const defaultRun = i => ({ data: parse(sample(i)), synthetic: true });
  let runs, selected, host, english, jobs;
  function reset() {
    runs = [defaultRun(0), defaultRun(1)];
    jobs = [null, null];
    selected = 4;
    if (host && host.isConnected) render();
  }
  const t = (zh, en) => english ? en : zh;
  const series = i => i === 0 ? "A" : "B";
  const decimal = (n, digits = 1) => n === null || n === undefined ? "—" :
    (Math.abs(n) >= 100000 || (n !== 0 && Math.abs(n) < 0.01)) ? n.toExponential(2) :
    Number(n.toFixed(Math.abs(n) < 1 ? Math.max(2, digits) : digits)).toString();
  function levels() {
    return [...new Set(runs.flatMap(r => [...r.data.keys()]))].sort((a, b) => a - b);
  }
  function source(i) {
    const r = runs[i], n = [...r.data.values()].reduce((total, v) => total + v.n, 0);
    const label = r.synthetic ? t("示例", "Sample") : t("已导入", "Imported");
    const who = series(i);
    const action = t("导入 CSV " + who, "Import CSV " + who);
    const button = '<label class="ba-file"><input type="file" accept=".csv,text/csv" data-import="' + i +
      '" aria-label="' + action + '"><span>' + action + '</span></label>';
    let error = "";
    if (r.error) {
      const { line, code } = r.error;
      error = '<p class="ba-alert" role="alert">' +
        (line ? t("第 " + line + " 行。", "Line " + line + ". ") : "") +
        errors[code][english ? 1 : 0] + " " + t("已保留上次数据。", "Prior data retained.") + '</p>';
    }
    return '<div class="ba-source"><div class="ba-flow"><b class="ba-tag ba-' + i + '">' + who +
      '</b><span>' + label + ' · ' + n + t(" 条", " rows") + '</span>' + button +
      (jobs[i] ? t("读取中…", "Reading…") : "") + '</div>' + error + '</div>';
  }

  function lineChart(keys) {
    const width = 400, top = 15, bottom = 150, left = 66, right = 373;
    const max = Math.max(...runs.flatMap(r => [...r.data.values()].map(x => x.throughput)));
    const x = i => keys.length === 1 ? (left + right) / 2 : left + (right - left) * i / (keys.length - 1);
    const y = v => bottom - (bottom - top) * v / max;
    let svg = '<rect x="' + (x(keys.indexOf(selected)) - 5) + '" y="9" width="10" height="142" rx="5" fill="#e3f3e6"/>';
    for (const ratio of [0, 0.5, 1]) {
      const at = y(ratio * max);
      svg += '<path d="M' + left + ' ' + at + 'H' + right + '" stroke="#d9e0da"/>' +
        '<text x="58" y="' + (at + 4) + '" text-anchor="end">' + decimal(ratio * max) + '</text>';
    }
    const skip = Math.ceil((keys.length - 1) / 5) || 1;
    keys.forEach((k, i) => {
      if ((i % skip === 0 && (keys.length - 1 - i >= skip)) || i === keys.length - 1) {
        svg += '<text x="' + x(i) + '" y="171" text-anchor="middle">' + k + '</text>';
      }
    });
    for (const [index, run] of runs.entries()) {
      const color = index ? "#b95325" : "#006b60";
      const points = keys.flatMap((level, i) => {
        const entry = run.data.get(level);
        return entry ? [[x(i), y(entry.throughput)]] : [];
      });
      svg += '<polyline stroke="' + color + '" stroke-width="2.5" ' +
        (index ? 'stroke-dasharray="6 3" ' : "") + 'fill="none" points="' + points.map(p => p.join(",")).join(" ") + '"/>';
      for (const [px, py] of points) {
        svg += index ? '<rect x="' + (px - 3) + '" y="' + (py - 3) + '" width="6" height="6" fill="' + color + '"/>' :
          '<circle cx="' + px + '" cy="' + py + '" r="4" fill="' + color + '"/>';
      }
    }
    const title = t("总输出吞吐", "Output throughput") + " · tok/s";
    return '<div class="ba-panel"><h3>' + title + '</h3><svg class="ba-chart" role="img" aria-label="' +
      title + '" viewBox="0 0 ' + width + ' 181">' + svg + '</svg><p>' +
      t("横轴按并发档等距排列。绿带标记所选档位。", "Levels are evenly spaced. The band marks the selected level.") + '</p></div>';
  }

  function distribution(a, b) {
    const { step, shares } = histogram(a?.first, b?.first);
    let rows = "";
    for (let i = 0; i < 5; i++) {
      const edge = j => Number((j * step).toFixed(3));
      const label = (i ? "(" : "[") + edge(i) + ", " + edge(i + 1) + "]";
      const bars = shares.map((row, k) => {
        const n = row[i];
        return '<div class="ba-bar"><i class="ba-' + k + '" style="width:' + (n || 0) +
          '%"></i></div><span>' + (n === null ? "—" : decimal(n) + "%") + '</span>';
      });
      rows += '<div class="ba-bin"><span>' + label + '</span><div>' + bars.join("") + '</div></div>';
    }
    return '<div class="ba-panel"><h3>' + t("首字耗时分布", "Time to first token") + ' · ms</h3>' +
      rows + '<p>' + t("每档上方为 A，下方为 B。右端点计入本档。", "A above B in each bin. Upper bounds included.") + '</p></div>';
  }
  function resultTable(a, b, result) {
    const names = {
      throughput: t("输出吞吐", "Throughput") + " · tok/s",
      p50: "TTFT P50 · ms", p95: "TTFT P95 · ms", p99: "TTFT P99 · ms",
      decode: t("单请求解码 P50", "Decode P50") + " · tok/s",
      tpot: "TPOT P50 · ms", end95: t("总耗时 P95", "Latency P95") + " · ms"
    };
    const rows = Object.entries(names).map(([key, name]) => {
      const pct = result.reason ? null : delta(a[key], b[key]);
      const alert = result.flags?.includes(key);
      const digits = key === "throughput" || key === "decode" ? 2 : 3;
      const change = pct === null ? "—" : (pct > 0 ? "+" : "") + decimal(pct) + "%";
      return '<tr' + (alert ? ' class="ba-risk"' : '') + '><th scope="row">' + name + '</th><td>' +
        decimal(a?.[key], digits) + '</td><td>' + decimal(b?.[key], digits) + '</td><td>' + change + '</td></tr>';
    });
    const counts = [a, b].map(d => '<td>' + (d ? d.n + ' / ' + d.decoded : "—") + '</td>').join("");
    return '<table><thead><tr><th>' + t("所选并发", "Concurrency") + ' · ' + selected +
      '</th><th>A</th><th>B</th><th>' + t("相对 A", "B vs A") + '</th></tr></thead><tbody><tr><th scope="row">' +
      t("总数 / 可算解码", "All / decode") + '</th>' + counts + '<td>—</td></tr>' +
      rows.join("") + '</tbody></table>';
  }
  function takeaway(a, b, result) {
    const reason = {
      missing: t("此档只有一组数据，请选择共有的并发档。", "Only one series has this level. Select a common level."),
      mixed: t("请导入另一组数据。示例与导入数据分开展示，不计算变化。", "Import both files to compare. Sample and imported data are shown separately."),
      lengths: t("请求数或输入输出长度组合不同，已暂停计算变化。", "Request counts or length pairs differ. Comparison paused.")
    };
    let message = reason[result.reason];
    if (!message) {
      const flags = {
        throughput: t("吞吐下降", "lower throughput"),
        p95: t("首字 P95 增加", "higher TTFT P95"),
        decode: t("单请求解码变慢", "lower decode speed")
      };
      message = result.flags.length ? t("B 需要复核 · ", "Review B · ") +
        result.flags.map(k => flags[k]).join(t("、", ", ")) : t("可比较指标未触发提醒。", "No alerts for comparable metrics.");
    }
    const notes = [message];
    if ([a, b].some(d => d && d.n < 100)) notes.push(t("少于 100 条时，P99 取最大值。", "Below 100 rows P99 equals the maximum."));
    if ([a, b].some(d => d && d.peak < selected)) notes.push(t("有一组未达到目标并发。", "A run did not reach the target concurrency."));
    return '<p role="status" class="ba-message">' + notes.join(" ") + '</p>';
  }
  function guide() {
    return '<details><summary>' + t("CSV 格式与示例下载", "CSV schema & sample files") +
      '</summary><p>' + t("每行是一条成功请求。每档使用同一时间原点。开始时刻、首字耗时和总耗时均用毫秒，最多三位小数。只接受下方格式的 UTF-8 数值 CSV。每份最多 2 MiB、30,000 条、16 档。", "One successful request per row. Use a shared time origin per level. Start time, TTFT and total duration are in milliseconds with up to three decimals. Use numeric UTF-8 CSV in this exact format. Limits per file are 2 MiB, 30,000 rows and 16 levels.") +
      '</p><pre>' + HEADER + '\n1,0,40,744,256,65\n1,744,50,754,256,65</pre><div class="ba-flow">' +
      [0, 1].map(i => '<button type="button" data-sample="' + i + '">' + t("下载示例 ", "Download sample ") +
        series(i) + '</button>').join("") + '</div></details>';
  }
  function render(focus) {
    if (!host || !host.isConnected) return;
    const keys = levels();
    if (!keys.includes(selected)) selected = keys[0];
    const [a, b] = runs.map(run => run.data.get(selected));
    const result = compare(a, b, runs[0].synthetic !== runs[1].synthetic);
    const select = '<label>' + t("并发档 ", "Concurrency ") + '<select>' +
      keys.map(k => '<option' + (k === selected ? " selected" : "") + '>' + k + '</option>').join("") + '</select></label>';
    host.innerHTML = '<div class="ba-flow">' + source(0) + source(1) + select +
      '</div><p class="ba-private">' + t("仅在浏览器内计算。恢复示例即可清除导入结果。", "Files are processed in this tab. Reset to clear imported results.") +
      '</p>' + guide() + '<div class="ba-grid">' + lineChart(keys) + distribution(a, b) +
      '</div>' + takeaway(a, b, result) + resultTable(a, b, result) + '<p class="ba-note">' +
      t("提醒条件为 B 相比 A 的吞吐或解码中位数下降至少 5%，或首字 P95 增加至少 5%。变化基数为零或数据不足时显示 —。请核对硬件、输入内容、缓存、到达节奏和失败数。", "Alerts mark at least 5% less throughput or median decode speed, or at least 5% higher TTFT P95. Missing values and zero baselines show — for change. Check hardware, prompts, cache, arrival pattern and failure counts.") +
      '</p><details><summary>' + t("计算方法", "Metric definitions") + '</summary><p>' +
      t("每档的输出词元总数除以首个请求发起至最后一个请求完成的秒数，包含空闲时间。单请求 TPOT 为总耗时减首字耗时，再除以输出词元数减一。解码速度为 1000 除以 TPOT。仅后两项跳过单词元输出。分位数按升序取第 ⌈样本数 × 分位比例⌉ 个值。", "Output tokens divided by the time from first start to last finish in seconds, including idle gaps. Per request, TPOT = (latency − TTFT) / (output tokens − 1). Decode speed = 1000 / TPOT. Only these last two exclude single-token outputs. Percentiles use sorted rank ⌈count × fraction⌉ starting at one.") +
      '</p></details>';
    if (focus) host.querySelector(focus)?.focus({ preventScroll: true });
  }
  async function read(file, index) {
    const ticket = {};
    jobs[index] = ticket;
    const focus = '[data-import="' + index + '"]';
    render(focus);
    try {
      if (file.size > MAX_BYTES) fail("size");
      const bytes = await file.arrayBuffer();
      if (jobs[index] !== ticket) return;
      const data = parse(new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes));
      runs[index] = { data, synthetic: false };
      const common = [...data.keys()].filter(k => runs[1 - index].data.has(k));
      if (!common.includes(selected)) selected = common[0] ?? data.keys().next().value;
    } catch (e) {
      if (jobs[index] !== ticket) return;
      runs[index].error = Object.hasOwn(errors, e.code) ? e : { code: "read" };
    }
    jobs[index] = null;
    render();
  }
  function mount(el, en) {
    if (!runs) reset();
    english = !!en;
    host = document.createElement("div");
    host.className = "ba";
    host.onchange = e => {
      if (e.target.tagName === "SELECT") {
        selected = Number(e.target.value);
        render("select");
      } else if (e.target.files?.[0]) {
        read(e.target.files[0], Number(e.target.dataset.import));
      }
    };
    host.onclick = e => {
      e.stopPropagation();
      const key = e.target.dataset?.sample;
      if (key === "0" || key === "1") {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([sample(Number(key))], { type: "text/csv" }));
        link.download = key === "0" ? "sample-a.csv" : "sample-b.csv";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      }
    };
    el.replaceChildren(host);
    render();
  }
  return { mount, reset, parse, compare, delta, sample, histogram };
})();
if (typeof module !== "undefined") module.exports = BenchLab;
