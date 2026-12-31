const PAGE_SIZE = 15;
const ROW_HEIGHT = 36; // Matches the row height of .tall tables in style.css.
const NUMERIC = new Set(["Total count", "Count", "Percentage"]);
const capitalize = (text) => text[0].toUpperCase() + text.slice(1);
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

// Draws only the rows in view, because 52,500 table rows at once would freeze the page.
function scrollingTable(container, headers, format, onSort) {
  const buttons = headers.map((name, i) => {
    const button = element("button", name);
    button.type = "button";
    button.onclick = () => onSort(i);
    return button;
  });
  const headings = buttons.map((button, i) => {
    const th = element("th", "", NUMERIC.has(headers[i]) ? "number" : "");
    th.append(button);
    return th;
  });
  const headRow = element("tr");
  headRow.append(...headings);
  const thead = element("thead");
  thead.append(headRow);
  const tbody = element("tbody");
  const node = element("table");
  node.append(thead, tbody);
  const scroll = element("div", "", "scroll tall");
  scroll.tabIndex = 0;
  scroll.append(node);
  container.append(scroll);

  let rows = [];
  const spacer = (count) => {
    const tr = element("tr", "", "spacer");
    tr.style.height = `${count * ROW_HEIGHT}px`;
    return tr;
  };
  const draw = () => {
    const visible = Math.ceil(scroll.clientHeight / ROW_HEIGHT);
    const start = Math.max(0, Math.floor(scroll.scrollTop / ROW_HEIGHT) - 10);
    const end = Math.min(rows.length, start + visible + 20);
    tbody.replaceChildren(
      spacer(start),
      ...rows.slice(start, end).map((cells) => {
        const tr = element("tr");
        tr.append(
          ...format(cells).map((cell, i) => element("td", cell, NUMERIC.has(headers[i]) ? "number" : "")),
        );
        return tr;
      }),
      spacer(rows.length - end),
    );
  };
  scroll.onscroll = draw;
  new ResizeObserver(draw).observe(scroll);

  return (newRows, sort) => {
    rows = newRows;
    headings.forEach((th, i) => {
      th.ariaSort = i !== sort.column ? "none" : sort.descending ? "descending" : "ascending";
    });
    scroll.scrollTop = 0;
    draw();
  };
}

function showFrequencies(data) {
  const headers = ["Sample", "Total count", "Population", "Count", "Percentage"];
  const csvHeaders = ["sample", "total_count", "population", "count", "percentage"];
  const names = data.populations.map(([name]) => name);
  const labels = Object.fromEntries(data.populations);
  const all = data.frequencies.flatMap(([sample, total, ...values]) =>
    names.map((name, i) => [sample, total, name, values[i], values[i + names.length]]),
  );
  const format = ([sample, total, name, count, percentage]) =>
    [sample, total, labels[name], count, percentage.toFixed(2)];
  $("population").append(new Option("All", ""), ...names.map((name) => new Option(labels[name], name)));

  const bound = (id, fallback) => ($(id).value === "" ? fallback : Number($(id).value));
  const between = (id) => {
    const low = bound(`${id}-min`, -Infinity);
    const high = bound(`${id}-max`, Infinity);
    return (value) => value >= low && value <= high;
  };

  let shown;
  let sort = { column: 0, descending: false };
  const update = () => {
    const [inSamples, inCounts, inPercentages] = ["sample", "count", "percentage"].map(between);
    const population = $("population").value;
    shown = all.filter(
      (r) =>
        inSamples(Number(r[0].replace("sample", ""))) &&
        (!population || r[2] === population) &&
        inCounts(r[3]) &&
        inPercentages(r[4]),
    );
    const { column, descending } = sort;
    const direction = descending ? -1 : 1;
    shown.sort((a, b) => direction * (a[column] > b[column] ? 1 : a[column] < b[column] ? -1 : 0));
    $("frequency-size").textContent = `${shown.length.toLocaleString("en-US")} rows shown`;
    $("download").disabled = !shown.length;
    show(shown, sort);
  };
  const show = scrollingTable($("frequency-table"), headers, format, (column) => {
    sort = { column, descending: column === sort.column && !sort.descending };
    update();
  });

  const form = $("frequency-filters");
  form.oninput = update;
  form.onsubmit = (event) => event.preventDefault();
  // The reset event fires before the inputs are cleared.
  form.onreset = () => setTimeout(update);
  $("download").onclick = () => {
    const csv = [csvHeaders, ...shown.map((row) => [...row.slice(0, 4), row[4].toFixed(2)])].map((r) => r.join(",")).join("\n") + "\n";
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
  const { patients, statistics } = data.responders;
  const days = [...new Set(statistics.map((s) => s.day))];
  const sign = (x) => (x >= 0 ? `+${x.toFixed(2)}` : x.toFixed(2));
  const dayTitle = (day) => (day === 0 ? "Day 0 (baseline)" : `Day ${day}`);
  const blocks = days.map((day) => {
    const rows = statistics
      .filter((s) => s.day === day)
      .map((s) => [
        labels[s.population],
        `${s.responder_mean.toFixed(2)}%`,
        `${s.non_responder_mean.toFixed(2)}%`,
        `${sign(s.difference)} pp (${sign(s.ci_low)}, ${sign(s.ci_high)})`,
        s.p_value.toFixed(4),
        s.q_value.toFixed(4),
        s.significant ? "Yes" : "No",
      ]);
    const block = element("div");
    block.append(
      element("h3", dayTitle(day)),
      table(
        ["Population", "Responders", "Non-responders", "Difference (95% CI)", "p-value", "Adjusted p-value", "Significant"],
        rows,
      ),
    );
    return block;
  });
  $("statistics-table").replaceChildren(...blocks);
  $("statistics-note").textContent =
    `${patients.yes} responders and ${patients.no} non-responders per day. ` +
    "Values are group means; difference is responders minus non-responders in percentage points (pp). " +
    "Significant when the within-day Benjamini-Hochberg adjusted p-value is below 0.05.";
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
          const block = element("div");
          block.append(element("h3", capitalize(name.replaceAll("_", " "))), table([capitalize(group), capitalize(counted)], rows));
          return block;
        }),
    );
    pagedTable($("subset-table"), ["Sample", "Subject", "Project", "Response", "Sex", "Age"], subset.samples);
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
