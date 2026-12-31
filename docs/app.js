const PAGE_SIZE = 15;
const FILTERS = ["Condition", "Treatment", "Sample type", "Days from treatment start"];
const REQUESTED = ["melanoma", "miraclib", "PBMC", 0];

const $ = (id) => document.getElementById(id);

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function table(headers, rows) {
  const isNumber = headers.map((_, i) => rows.length > 0 && !isNaN(parseFloat(rows[0][i])));
  const row = (tag, cells) => {
    const tr = element("tr");
    tr.append(...cells.map((cell, i) => element(tag, cell, isNumber[i] ? "number" : "")));
    return tr;
  };
  const thead = element("thead");
  thead.append(row("th", headers));
  const tbody = element("tbody");
  tbody.append(...rows.map((cells) => row("td", cells)));
  const node = element("table");
  node.append(thead, tbody);
  const scroll = element("div", "", "scroll");
  scroll.append(node);
  return scroll;
}

function pagedTable(container, headers, rows, start = 0) {
  const end = Math.min(start + PAGE_SIZE, rows.length);
  const button = (text, target, enabled) => {
    const node = element("button", text);
    node.type = "button";
    node.disabled = !enabled;
    node.onclick = () => pagedTable(container, headers, rows, target);
    return node;
  };
  const range = rows.length
    ? `${start + 1}-${end} of ${rows.length.toLocaleString("en-US")} rows`
    : "No matching rows";
  const pager = element("div", "", "pager");
  pager.append(
    button("Previous", start - PAGE_SIZE, start > 0),
    button("Next", start + PAGE_SIZE, end < rows.length),
    element("span", range),
  );
  container.replaceChildren(table(headers, rows.slice(start, end)), pager);
}

function select(options, chosen) {
  const node = element("select");
  node.append(...options.map(([value, label]) => new Option(label, value, false, value === chosen)));
  return node;
}

function showFrequencies(data) {
  const headers = ["sample", "total_count", "population", "count", "percentage"];
  const names = data.populations.map(([name]) => name);
  const all = data.frequencies.flatMap(([sample, total, ...values]) =>
    names.map((name, i) => [sample, total, name, values[i], values[i + names.length].toFixed(2)]),
  );
  $("population").append(new Option("All", ""), ...names.map((name) => new Option(name)));

  let shown;
  const update = () => {
    const search = $("sample-search").value.trim().toLowerCase();
    const population = $("population").value;
    shown = all.filter((r) => r[0].includes(search) && (!population || r[2] === population));
    pagedTable($("frequency-table"), headers, shown);
  };
  $("sample-search").oninput = update;
  $("population").onchange = update;
  $("download").onclick = () => {
    const csv = [headers, ...shown].map((r) => r.join(",")).join("\n") + "\n";
    const link = element("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    link.download = "frequency_table.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  };
  update();
}

function showResponders(data) {
  const labels = Object.fromEntries(data.populations);

  const update = (view) => {
    const { values, statistics } = data.responders[view];
    const traces = Object.entries(values).map(([group, byPopulation]) => ({
      type: "box",
      name: group,
      marker: { color: data.colors[group], size: 4 },
      x: Object.entries(byPopulation).flatMap(([p, v]) => v.map(() => labels[p])),
      y: Object.values(byPopulation).flat(),
    }));
    const layout = {
      title: { text: data.title, font: { size: 16 } },
      boxmode: "group",
      font: { family: "IBM Plex Sans, system-ui, sans-serif", color: "#16262e" },
      paper_bgcolor: "transparent",
      plot_bgcolor: "transparent",
      margin: { l: 56, r: 8, t: 48, b: 40 },
      xaxis: { fixedrange: true },
      yaxis: { title: { text: "Relative frequency (%)" }, rangemode: "tozero", showgrid: false, zeroline: false, showline: true, ticks: "outside" },
      legend: { title: { text: "Patient group" }, orientation: "h", x: 0.5, xanchor: "center", y: -0.12 },
    };
    Plotly.react("boxplot", traces, layout, { responsive: true, displayModeBar: false });

    $("statistics-table").replaceChildren(
      table(
        ["Population", "Median, responders (%)", "Median, non-responders (%)", "Mann-Whitney U", "p", "q", "Significant"],
        statistics.map((s) => [
          labels[s.population],
          s.median_responders.toFixed(2),
          s.median_non_responders.toFixed(2),
          s.mann_whitney_u,
          s.p_value.toFixed(3),
          s.q_value.toFixed(3),
          s.significant ? "Yes" : "No",
        ]),
      ),
    );
    const [responders, nonResponders] = Object.values(values).map((v) => v.b_cell.length);
    $("statistics-note").textContent =
      `${responders} responders and ${nonResponders} non-responders. ` +
      "Two-sided Mann-Whitney U tests. The q-values are Benjamini-Hochberg adjusted over the " +
      "five populations, and a population is significant when q < 0.05.";
  };

  Object.keys(data.responders).forEach((view, i) => {
    const input = element("input");
    input.type = "radio";
    input.name = "view";
    input.checked = i === 0;
    input.onchange = () => update(view);
    const label = element("label");
    label.append(input, view);
    $("views").append(label);
  });
  update(Object.keys(data.responders)[0]);
}

function showSubsets(data) {
  const selects = FILTERS.map((name, i) => {
    const values = [...new Set(data.subsets.map((s) => s.filters[i]))].sort((a, b) => (a > b ? 1 : -1));
    const node = select(values.map((v) => [String(v), v]), String(REQUESTED[i]));
    const label = element("label", name);
    label.append(node);
    $("filters").append(label);
    return node;
  });

  const update = () => {
    const chosen = selects.map((s) => s.value).join();
    const subset = data.subsets.find((s) => s.filters.join() === chosen) ?? { counts: {}, samples: [] };
    $("subset-size").textContent = subset.samples.length.toLocaleString("en-US");
    $("subset-counts").replaceChildren(
      ...Object.entries(subset.counts)
        .filter(([, rows]) => rows.length)
        .map(([name, rows]) => {
          const [counted, , group] = name.split("_");
          const title = name.replaceAll("_", " ");
          const block = element("div");
          block.append(element("h3", title[0].toUpperCase() + title.slice(1)), table([group, counted], rows));
          return block;
        }),
    );
    pagedTable($("subset-table"), ["sample", "subject", "project", "response", "sex", "age"], subset.samples);
  };
  selects.forEach((s) => (s.onchange = update));
  update();
  $("mean-b-cells").textContent = data.mean_b_cells;
}

fetch("data.json")
  .then((response) => response.json())
  .then((data) => {
    showFrequencies(data);
    showResponders(data);
    showSubsets(data);
  });
