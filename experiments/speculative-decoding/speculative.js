// Synthetic speculative decoding. Costs use ordinary same-batch steps as units.
const SpecLab = (() => {
  const fields = [
    ["length", 0, 8, "草稿长度 K", "Draft length K"],
    ["accept", 0, 100, "条件接受概率", "Conditional acceptance"],
    ["batch", 1, 32, "批量 B", "Batch size B"],
    ["draft", 0, 100, "每个草稿词元的成本", "Cost per draft token"],
    ["verify", 0, 100, "单路每个位置的验证增量", "Extra cost per position at B = 1"]
  ];
  const presets = [
    {length: 4, accept: 80, draft: 10, verify: 10, batch: 1},
    {length: 4, accept: 90, draft: 10, verify: 20, batch: 1},
    {length: 4, accept: 90, draft: 10, verify: 20, batch: 32}
  ];
  let state = {...presets[0]};
  const reset = () => { state = {...presets[0]}; };

  function sweep({length, accept, draft, verify, batch}) {
    const args = {length, accept, draft, verify, batch};
    for (const [key, lo, hi] of fields) {
      if (!Number.isInteger(args[key]) || args[key] < lo || args[key] > hi) {
        throw new RangeError(key);
      }
    }
    const rows = [];
    let committed = 1, survival = 1, best = 0;
    for (let k = 0; k <= 8; k++) {
      if (k > 0) {
        survival *= accept / 100;
        committed += survival;
      }
      const draftCost = k * draft / 100;
      const verifyCost = 1 + k * verify * (batch + 7) / 800;
      const cost = draftCost + verifyCost;
      const speedup = committed / cost;
      rows.push({length: k, committed, draftCost, verifyCost, cost, speedup});
      if (speedup > rows[best].speedup + 1e-12) best = k;
    }
    return {rows, selected: rows[length], best: rows[best]};
  }

  function mount(el, en) {
    const t = (zh, eng) => en ? eng : zh;
    const names = [t("默认", "Default"), "90% · B = 1", "90% · B = 32"];
    el.innerHTML = '<div class="sp-lab"><div class="sp-side"><div class="sp-presets">' +
      names.map((name, i) => '<button type="button" data-sp-preset="' + i + '">' +
        name + '</button>').join("") + '</div>' +
      fields.map(([key, lo, hi, zh, eng]) =>
        '<label class="sp-field"><span>' + t(zh, eng) + '</span><b></b>' +
        '<input type="range" min="' + lo + '" max="' + hi + '" step="1" data-sp-field="' +
        key + '"></label>').join("") +
      '<div class="sp-rule">' + t(
        '验证增量乘以 (B + 7) / 8，模拟批量增大时额外位置变贵的情形。',
        'Extra verification cost scales by (B + 7) / 8, a synthetic batch penalty.'
      ) + '</div></div><div class="sp-out"><div class="sp-summary" aria-live="polite"></div>' +
      '<div class="sp-cap"><strong>' + t("各草稿长度的模拟倍率", "Speedup by draft length") +
      '</strong><span>' + t("虚线为 1× 基线", "Dashed line at 1×") + '</span></div>' +
      '<div class="sp-plot">' + Array.from({length: 9}, (_, k) =>
        '<button type="button" class="sp-col"><span class="sp-track"><span></span></span>' +
        '<b>' + k + '</b></button>').join("") + '</div><div class="sp-readout"></div></div></div>';
    const inputs = el.querySelectorAll("[data-sp-field]");
    const buttons = el.querySelectorAll("[data-sp-preset]");
    const columns = el.querySelectorAll(".sp-col");
    function update() {
      const {rows, selected: r, best} = sweep(state);
      inputs.forEach((input, i) => {
        const [key, , hi] = fields[i];
        const text = state[key] + (hi === 100 ? "%" : "");
        if (input.valueAsNumber !== state[key]) input.value = state[key];
        input.parentNode.querySelector("b").textContent = text;
        input.setAttribute("aria-valuetext", text);
      });
      buttons.forEach((button, i) => {
        button.setAttribute("aria-pressed", fields.every(([key]) => presets[i][key] === state[key]));
      });
      const speed = r.speedup.toFixed(3) + "×";
      const cost = r.cost.toFixed(3);
      const metric = (label, value) => '<div><span>' + label + '</span><b>' + value + '</b></div>';
      el.querySelector(".sp-summary").innerHTML =
        metric(t("模拟倍率", "Speedup"), speed) +
        metric(t("每路每轮提交", "Tokens per sequence"), r.committed.toFixed(4)) +
        metric(t("每轮成本（步）", "Cost in steps"), cost) +
        metric(t("最优长度", "Best length"), "K = " + best.length);
      const scale = best.speedup * 1.13;
      el.querySelector(".sp-plot").style.setProperty("--sp-base", 100 / scale + "%");
      columns.forEach((col, i) => {
        const row = rows[i];
        const label = "K = " + i + " · " + row.speedup.toFixed(3) + "×";
        col.setAttribute("aria-label", label);
        col.title = label;
        col.setAttribute("aria-pressed", state.length === i);
        col.querySelector(".sp-track span").style.height = 100 * row.speedup / scale + "%";
      });
      const status = Math.abs(r.speedup - 1) <= 1e-12 ? t("持平", "Break-even") :
        (r.speedup < 1 ? t("慢于基线", "Below baseline") : t("快于基线", "Above baseline"));
      el.querySelector(".sp-readout").textContent =
        status + " · " + t("草稿 ", "Draft ") + r.draftCost.toFixed(2) + t(" + 验证 ", " + verification ") +
        r.verifyCost.toFixed(3) + " = " + cost + t(" 步。点击柱形选择 K。", " steps. Select a bar to change K.");
    }
    inputs.forEach(input => {
      input.addEventListener("input", () => {
        state[input.dataset.spField] = input.valueAsNumber;
        update();
      });
    });
    buttons.forEach((button, i) => {
      button.addEventListener("click", () => { state = {...presets[i]}; update(); });
    });
    columns.forEach((col, i) => {
      col.addEventListener("click", () => { state.length = i; update(); });
    });
    update();
  }
  return {mount, reset, sweep};
})();
if (typeof module !== "undefined") module.exports = SpecLab;
