const state = { education: "All", limit: "All", sex: "All", marriage: "All", cross: null, search: "", sortKey: "client_id", sortDir: 1 };
let rows = [];
let insights = {};

function theme() {
  const saved = localStorage.getItem("credit-theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  const button = document.getElementById("theme");
  if (button) button.textContent = saved === "dark" ? "Light mode" : "Dark mode";
}

function fillSelect(id, values) {
  const el = document.getElementById(id);
  if (!el) return;
  el.innerHTML = ["All", ...values].map((value) => `<option value="${value}">${value}</option>`).join("");
  el.value = state[id] || "All";
}

function filtered() {
  return rows.filter((row) => {
    if (state.education !== "All" && row.education_label !== state.education) return false;
    if (state.limit !== "All" && row.limit_band !== state.limit) return false;
    if (state.sex !== "All" && row.sex_label !== state.sex) return false;
    if (state.marriage !== "All" && row.marriage_label !== state.marriage) return false;
    if (state.cross && String(row[state.cross.field]) !== String(state.cross.value)) return false;
    if (state.search) {
      const hay = `${row.education_label} ${row.marriage_label} ${row.limit_band} ${row.sex_label}`.toLowerCase();
      if (!hay.includes(state.search)) return false;
    }
    return true;
  });
}

function defaultRate(list) {
  if (!list.length) return 0;
  return list.reduce((sum, row) => sum + row.defaulted, 0) / list.length;
}

function share(list, field) {
  if (!list.length) return 0;
  return list.reduce((sum, row) => sum + row[field], 0) / list.length;
}

function pct(value) {
  return `${(value * 100).toFixed(1)}%`;
}

function pts(now, before, label) {
  const change = now - before;
  const sign = change >= 0 ? "+" : "";
  return { text: `${label} ${sign}${(change * 100).toFixed(1)} pts`, down: change > 0 };
}

function renderKpis(list) {
  const host = document.getElementById("kpis");
  if (!host) return;
  const defaults = list.reduce((sum, row) => sum + row.defaulted, 0);
  const sep = share(list, "sep_delayed");
  const aug = share(list, "aug_delayed");
  const items = [
    ["Clients", list.length.toLocaleString(), { text: "April to September 2005 history", down: false }],
    ["Defaults", defaults.toLocaleString(), { text: `Default rate ${pct(defaultRate(list))}`, down: false }],
    ["Default rate", pct(defaultRate(list)), { text: `Delayed in September ${pct(defaultRate(list.filter((row) => row.sep_delayed === 1)))}`, down: false }],
    ["September delay rate", pct(sep), pts(sep, aug, "Sep vs Aug")],
  ];
  host.innerHTML = items.map(([label, value, delta]) => `
    <article class="card kpi">
      <div class="label">${label}</div>
      <div class="value">${value}</div>
      <div class="delta ${delta.down ? "down" : ""}">${delta.text}</div>
    </article>`).join("");
}

function groupRate(list, field) {
  const map = new Map();
  list.forEach((row) => {
    const key = row[field];
    const item = map.get(key) || { clients: 0, defaults: 0 };
    item.clients += 1;
    item.defaults += row.defaulted;
    map.set(key, item);
  });
  return [...map.entries()].map(([key, item]) => ({ key, clients: item.clients, rate: item.defaults / item.clients }));
}

function plot(id, data, layout) {
  const node = document.getElementById(id);
  if (!node || !window.Plotly) return;
  const dark = document.documentElement.getAttribute("data-theme") === "dark";
  Plotly.react(node, data, {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: dark ? "#e8eef1" : "#1b3a4b", family: "Segoe UI" },
    margin: { t: 36, r: 16, b: 72, l: 48 },
    ...layout,
  }, { displayModeBar: false, responsive: true });
  if (!node.dataset.bound) {
    node.dataset.bound = "1";
    node.on("plotly_click", (event) => {
      const point = event.points && event.points[0];
      if (!point) return;
      let value = node.dataset.axis === "x" ? point.x : point.y;
      if (node.dataset.field === "sep_delayed") value = value === "Delayed in September" ? 1 : 0;
      toggleCross(node.dataset.field, value);
    });
  }
}

function toggleCross(field, value) {
  if (state.cross && state.cross.field === field && String(state.cross.value) === String(value)) state.cross = null;
  else state.cross = { field, value };
  render();
}

function bar(id, field, title, color) {
  const node = document.getElementById(id);
  if (!node) return;
  const grouped = groupRate(filtered(), field).sort((a, b) => b.rate - a.rate);
  node.dataset.field = field;
  node.dataset.axis = "x";
  plot(id, [{
    type: "bar",
    x: grouped.map((item) => item.key),
    y: grouped.map((item) => item.rate),
    marker: { color },
    customdata: grouped.map((item) => item.clients),
    hovertemplate: "%{x}<br>Default rate %{y:.1%}<br>Clients %{customdata}<extra></extra>",
  }], { title, yaxis: { tickformat: ".0%" } });
}

function renderCharts(list) {
  bar("limitChart", "limit_band", "Default rate by credit limit", "#1B3A4B");
  bar("eduChart", "education_label", "Default rate by education", "#B45309");
  const delayNode = document.getElementById("delayChart");
  if (delayNode) {
    const delayed = list.filter((row) => row.sep_delayed === 1);
    const current = list.filter((row) => row.sep_delayed === 0);
    delayNode.dataset.field = "sep_delayed";
    delayNode.dataset.axis = "x";
    plot("delayChart", [{
      type: "bar",
      x: ["Current in September", "Delayed in September"],
      y: [defaultRate(current), defaultRate(delayed)],
      marker: { color: ["#0F6E56", "#B45309"] },
      hovertemplate: "%{x}<br>Default rate %{y:.1%}<extra></extra>",
    }], { title: "Default rate by September repayment", yaxis: { tickformat: ".0%" } });
  }
  bar("marriageChart", "marriage_label", "Default rate by marriage", "#1B3A4B");
  bar("sexChart", "sex_label", "Default rate by sex", "#1D4E89");
  const ageNode = document.getElementById("ageChart");
  if (ageNode) {
    const bands = ["21-29", "30-39", "40-49", "50-59", "60+"];
    const bandOf = (age) => (age < 30 ? "21-29" : age < 40 ? "30-39" : age < 50 ? "40-49" : age < 60 ? "50-59" : "60+");
    const grouped = bands.map((band) => {
      const slice = list.filter((row) => bandOf(row.age) === band);
      return { key: band, rate: defaultRate(slice), clients: slice.length };
    });
    plot("ageChart", [{
      type: "bar",
      x: grouped.map((item) => item.key),
      y: grouped.map((item) => item.rate),
      marker: { color: "#7C3AED" },
      customdata: grouped.map((item) => item.clients),
      hovertemplate: "%{x}<br>Default rate %{y:.1%}<br>Clients %{customdata}<extra></extra>",
    }], { title: "Default rate by age band", yaxis: { tickformat: ".0%" } });
  }
  bar("statusChart", "pay_0", "Default rate by September status code", "#B45309");
}

function renderInsights() {
  const host = document.getElementById("insights");
  if (!host) return;
  host.innerHTML = `
    <h2>Key insights</h2>
    <p>${insights.defaults.toLocaleString()} of ${insights.rows.toLocaleString()} clients defaulted the next month. The default rate is ${pct(insights.default_rate)}.</p>
    <p>Clients delayed in September defaulted at ${pct(insights.sep_delayed_default_rate)}. Clients current in September defaulted at ${pct(insights.sep_current_default_rate)}.</p>
    <p>Clients with a limit of 50,000 or less defaulted at ${pct(insights.low_limit_default_rate)}. Clients with a limit above 500,000 defaulted at ${pct(insights.high_limit_default_rate)}.</p>
    <p>Graduate-school clients defaulted at ${pct(insights.graduate_default_rate)}. High-school clients defaulted at ${pct(insights.high_school_default_rate)}. A logistic model reached a holdout ROC-AUC of ${insights.model_auc.toFixed(2)}.</p>`;
}

function renderTable(list) {
  const body = document.getElementById("rows");
  if (!body) return;
  const sorted = [...list].sort((a, b) => {
    const av = a[state.sortKey];
    const bv = b[state.sortKey];
    if (av < bv) return -1 * state.sortDir;
    if (av > bv) return 1 * state.sortDir;
    return 0;
  });
  const page = sorted.slice(0, 250);
  body.innerHTML = page.map((row) => `<tr>
    <td>${row.client_id}</td><td>${row.age}</td><td>${row.sex_label}</td><td>${row.education_label}</td>
    <td>${row.marriage_label}</td><td>${row.limit_bal.toLocaleString()}</td><td>${row.pay_0}</td>
    <td>${row.bill_amt1.toLocaleString()}</td><td>${row.defaulted ? "yes" : "no"}</td>
  </tr>`).join("");
  const count = document.getElementById("count");
  if (count) count.textContent = `${list.length.toLocaleString()} clients. Showing the first ${page.length}.`;
}

function exportCsv() {
  const list = filtered();
  const header = ["client_id", "age", "sex_label", "education_label", "marriage_label", "limit_bal", "pay_0", "bill_amt1", "defaulted"];
  const lines = [header.join(",")].concat(list.map((row) => header.map((key) => row[key]).join(",")));
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "filtered-clients.csv";
  link.click();
}

function render() {
  const list = filtered();
  const chip = document.getElementById("chip");
  if (chip) {
    if (state.cross) {
      chip.hidden = false;
      chip.textContent = `Filtered by ${state.cross.value}. Click it again to clear.`;
      chip.onclick = () => { state.cross = null; render(); };
    } else chip.hidden = true;
  }
  renderKpis(list);
  renderCharts(list);
  renderInsights();
  renderTable(list);
}

function bindFilters() {
  ["education", "limit", "sex", "marriage"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener("change", () => { state[id] = el.value; render(); });
  });
  const search = document.getElementById("search");
  if (search) search.addEventListener("input", () => { state.search = search.value.trim().toLowerCase(); render(); });
  const exportButton = document.getElementById("export");
  if (exportButton) exportButton.addEventListener("click", exportCsv);
  document.querySelectorAll("th[data-key]").forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.dataset.key;
      if (state.sortKey === key) state.sortDir *= -1;
      else { state.sortKey = key; state.sortDir = 1; }
      render();
    });
  });
  const themeButton = document.getElementById("theme");
  if (themeButton) themeButton.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    localStorage.setItem("credit-theme", next);
    theme();
    render();
  });
}

async function boot() {
  theme();
  const response = await fetch("data/clients.json");
  const payload = await response.json();
  rows = payload.rows;
  insights = payload.insights;
  fillSelect("education", [...new Set(rows.map((row) => row.education_label))].sort());
  fillSelect("limit", ["<=50k", "50-100k", "100-200k", "200-500k", "500k+"]);
  fillSelect("sex", [...new Set(rows.map((row) => row.sex_label))].sort());
  fillSelect("marriage", [...new Set(rows.map((row) => row.marriage_label))].sort());
  bindFilters();
  document.getElementById("loading").hidden = true;
  document.getElementById("app").hidden = false;
  render();
}

boot();
