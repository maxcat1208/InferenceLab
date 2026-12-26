/* Two synthetic nodes. All costs below are in hundredths of a millisecond. */
const RouteLab = (() => {
  "use strict";
  const presets = [
    [[120, 90, 100], [0, 0, 80]],
    [[20, 90, 100], [0, 0, 80]],
    [[70, 90, 100], [0, 0, 80]],
  ];
  const limits = [300, 100, 300];
  const copy = i => presets[i].map(row => row.slice());
  let state = copy(0);

  function cost(values) {
    if (!Array.isArray(values) || values.length !== 3 ||
        limits.some((limit, i) => !Number.isInteger(values[i]) || values[i] < 0 || values[i] > limit)) {
      throw new RangeError("Expected queue (0–300), prefix share (0–100) and cold prefill (0–300)");
    }
    const [queueMs, hitPct, coldMs] = values;
    const queue = queueMs * 100;
    const prefill = coldMs * (100 - hitPct);
    return {queue, prefill, total: queue + prefill};
  }

  function compare(a, b) {
    const left = cost(a), right = cost(b);
    const delta = left.total - right.total;
    return {
      nodes: [left, right],
      winner: delta > 0 ? "B" : delta < 0 ? "A" : "tie",
      gap: Math.abs(delta),
      tieQueueA: right.total - left.prefill,
    };
  }

  function mount(el, en) {
    const t = (cn, english) => en ? english : cn;
    const ms = ticks => (ticks / 100) + " ms";
    const labels = [
      t("排队等待", "Queue wait"),
      t("前缀命中率", "Prefix reuse"),
      t("冷预填充", "Cold prefill"),
    ];
    const presetsText = [
      t("缓存节点繁忙", "Busy warm node"),
      t("队列缩短", "Shorter queue"),
      t("恰好持平", "Break-even"),
    ];
    const name = i => t("节点 ", "Node ") + "AB"[i];
    const unit = j => j === 1 ? "%" : " ms";
    const controls = state.map((row, i) => `
      <div class="rt-controls">
        <h3>${name(i)}</h3>
        ${row.map((v, j) => `
          <label>
            <span>${labels[j]}</span><b data-rt-label>${v}${unit(j)}</b>
            <input type="range" min="0" max="${limits[j]}" step="1" value="${v}"
              aria-label="${name(i)} · ${labels[j]}" aria-valuetext="${v}${unit(j)}">
          </label>`).join("")}
      </div>`).join("");
    el.innerHTML = `
      <div class="rt-lab">
        <div class="rt-inputs">
          <div class="rt-presets">
            ${presetsText.map(v => `<button type="button" class="btn">${v}</button>`).join("")}
          </div>
          <div class="rt-pair">${controls}</div>
          <p class="rt-caption">${t("冷预填充指完全未命中时，处理同一输入的耗时。", "Cold prefill is the cost of processing the same prompt with no reuse.")}</p>
        </div>
        <div class="rt-results" aria-live="polite" aria-atomic="true"></div>
      </div>`;
    const ui = el.querySelector(".rt-lab");
    const inputs = ui.querySelectorAll("input");
    const values = ui.querySelectorAll("[data-rt-label]");
    const buttons = ui.querySelectorAll("button");
    const results = ui.querySelector(".rt-results");

    function explain(tie) {
      if (tie < 0) return t(
        "即使 A 无需排队，B 仍快 " + ms(-tie) + "。",
        "Even with no queue at A, B wins by " + ms(-tie) + ".");
      if (tie > 30000) return t(
        "A 的排队时间达到 " + ms(tie) + " 才会持平，超出滑块范围。当前范围内均选 A。",
        "A would tie at " + ms(tie) + " of queueing, beyond the slider. A wins throughout this range.");
      if (tie === 0) return t(
        "A 只有在无需排队时才能持平。只要等待，就选 B。",
        "A can only tie with an empty queue. Any wait favors B.");
      return t(
        "只改变 A 的排队时间，低于 " + ms(tie) + " 选 A，高于它选 B，相等时持平。",
        "Vary only A’s wait. Below " + ms(tie) + " choose A, above it choose B. At the boundary they tie.");
    }

    function update() {
      const {nodes, winner, gap, tieQueueA} = compare(...state);
      const scale = Math.max(1, nodes[0].total, nodes[1].total);
      const title = winner === "tie" ? t("两者持平", "Tie") :
        t("选择 " + winner, "Choose " + winner);
      const margin = winner === "tie" ? t("耗时相同", "Equal cost") :
        t("省 " + ms(gap), "Save " + ms(gap));
      results.innerHTML = `
        <div class="rt-heading"><strong>${title}</strong><span>${margin}</span></div>
        ${nodes.map((node, i) => `
          <div class="rt-node">
            <div><b>${name(i)}</b><b>${ms(node.total)}</b></div>
            <div class="rt-bar" aria-hidden="true">
              <span style="width:${100 * node.queue / scale}%"></span>
              <span style="width:${100 * node.prefill / scale}%"></span>
            </div>
            <div class="rt-key">
              <span>${t("排队", "Queue")} ${ms(node.queue)}</span>
              <span>${t("预填充", "Prefill")} ${ms(node.prefill)}</span>
            </div>
          </div>`).join("")}
        <p>${explain(tieQueueA)}</p>`;
      inputs.forEach((input, i) => {
        const j = i % 3, value = state[Math.floor(i / 3)][j];
        if (input.valueAsNumber !== value) input.value = String(value);
        input.setAttribute("aria-valuetext", value + unit(j));
        values[i].textContent = value + unit(j);
      });
      buttons.forEach((button, i) => {
        const active = presets[i].every((row, n) => row.every((v, j) => v === state[n][j]));
        button.setAttribute("aria-pressed", String(active));
      });
    }
    inputs.forEach((input, i) => {
      input.addEventListener("input", () => {
        state[Math.floor(i / 3)][i % 3] = input.valueAsNumber;
        update();
      });
    });
    buttons.forEach((button, i) => {
      button.addEventListener("click", () => {
        state = copy(i);
        update();
      });
    });
    update();
  }

  return {mount, reset() { state = copy(0); }, compare};
})();
if (typeof module !== "undefined") module.exports = RouteLab;
