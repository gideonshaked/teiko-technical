const ROW_HEIGHT = 36; // Matches the row height of .tall tables in style.css.
const NUMERIC = new Set(["Total count", "Count", "Percentage", "Age"]);
const capitalize = (text) => text[0].toUpperCase() + text.slice(1);
const FILTERS = ["Condition", "Treatment", "Sample type", "Days from treatment start"];
const REQUESTED = ["melanoma", "miraclib", "PBMC", "0"];
const SAMPLE_TYPE_LABELS = { PBMC: "PBMC", WB: "Whole blood" };
const RESPONSE_LABELS = { yes: "Responder", no: "Non-responder", "": "N/A" };
const SEX_LABELS = { M: "Male", F: "Female" };
const projectLabel = (id) => id.replace(/^prj/, "Project ");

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
  const { statistics } = data.responders;
  const days = [...new Set(statistics.map((s) => s.day))];
  const sign = (x) => (x >= 0 ? `+${x.toFixed(2)}` : x.toFixed(2));
  const tabs = [
    ...days.map((day) => [day, day === 0 ? "Day 0 (baseline)" : `Day ${day}`]),
    ["all", "All days"],
  ];

  let active = days[0];
  const buttons = tabs.map(([key, label]) => {
    const btn = element("button", label, "tab");
    btn.type = "button";
    btn.role = "tab";
    btn.onclick = () => {
      active = key;
      render();
    };
    return [key, btn];
  });
  $("statistics-tabs").replaceChildren(...buttons.map(([, btn]) => btn));

  const render = () => {
    for (const [key, btn] of buttons) {
      btn.setAttribute("aria-selected", String(key === active));
    }
    const filtered = active === "all" ? statistics : statistics.filter((s) => s.day === active);
    const headers =
      active === "all"
        ? ["Day", "Population", "Responders", "Non-responders", "Difference (95% CI)", "p-value", "Adjusted p-value", "Significant"]
        : ["Population", "Responders", "Non-responders", "Difference (95% CI)", "p-value", "Adjusted p-value", "Significant"];
    const rows = filtered.map((s) => {
      const cells = [
        labels[s.population],
        `${s.responder_mean.toFixed(2)}%`,
        `${s.non_responder_mean.toFixed(2)}%`,
        `${sign(s.difference)}% (${sign(s.ci_low)}%, ${sign(s.ci_high)}%)`,
        s.p_value.toFixed(4),
        s.adjusted_p_value.toFixed(4),
        s.significant ? "Yes" : "No",
      ];
      return active === "all" ? [`Day ${s.day}`, ...cells] : cells;
    });
    $("statistics-table").replaceChildren(table(headers, rows));
  };
  render();
}

function showSubsets(data) {
  const headers = ["Sample", "Subject", "Project", "Response", "Sex", "Age"];
  const csvHeaders = ["sample", "subject", "project", "response", "sex", "age"];
  const formatFilter = (i, v) => {
    if (i === 2) return SAMPLE_TYPE_LABELS[v] ?? v;
    if (i === 3) return `Day ${v}`;
    return capitalize(String(v));
  };

  const selects = FILTERS.map((name, i) => {
    const values = [...new Set(data.subsets.map((s) => s.filters[i]))].sort((a, b) => (a > b ? 1 : -1));
    const options = [["", "All"], ...values.map((v) => [String(v), formatFilter(i, v)])];
    const node = select(options, REQUESTED[i]);
    const label = element("label", name);
    label.append(node);
    $("filters").append(label);
    return node;
  });
  const reset = element("button", "Reset to baseline");
  reset.type = "button";
  $("filters").append(reset);

  const countDistinct = (rows, groupIdx, idIdx) => {
    const map = new Map();
    for (const r of rows) {
      const key = r[groupIdx];
      if (!map.has(key)) map.set(key, new Set());
      map.get(key).add(r[idIdx]);
    }
    return [...map.entries()]
      .sort(([a], [b]) => (a > b ? 1 : -1))
      .map(([k, set]) => [k, set.size]);
  };

  const card = (title, items) => {
    const box = element("div", "", "card");
    box.append(element("h3", title));
    if (!items.length) {
      box.append(element("p", "None", "muted"));
      return box;
    }
    const list = element("dl");
    for (const [label, value] of items) {
      list.append(element("dt", label), element("dd", value.toLocaleString("en-US")));
    }
    box.append(list);
    return box;
  };

  let shown = [];
  let sort = { column: 0, descending: false };
  const format = ([sample, subject, project, response, sex, age]) => [
    sample,
    subject,
    projectLabel(project),
    response ? capitalize(response) : "—",
    SEX_LABELS[sex] ?? sex,
    age,
  ];
  const show = scrollingTable($("subset-table"), headers, format, (column) => {
    sort = { column, descending: column === sort.column && !sort.descending };
    update();
  });

  const toggle = $("subset-toggle");
  const tableWrap = $("subset-table");
  const updateToggle = () => {
    const open = !tableWrap.hidden;
    const count = shown.length.toLocaleString("en-US");
    toggle.setAttribute("aria-expanded", String(open));
    toggle.textContent = `${open ? "▾ Hide" : "▸ View"} matching samples (${count})`;
  };
  toggle.onclick = () => {
    tableWrap.hidden = !tableWrap.hidden;
    updateToggle();
    if (!tableWrap.hidden) show(shown, sort);
  };

  const update = () => {
    const chosen = selects.map((s) => s.value);
    shown = data.subsets
      .filter((s) => s.filters.every((v, i) => !chosen[i] || String(v) === chosen[i]))
      .flatMap((s) => s.samples);
    const { column, descending } = sort;
    const direction = descending ? -1 : 1;
    shown.sort((a, b) => direction * (a[column] > b[column] ? 1 : a[column] < b[column] ? -1 : 0));

    const uniqueSubjects = new Set(shown.map((r) => r[1])).size;
    const byProject = countDistinct(shown, 2, 0).map(([k, n]) => [projectLabel(k), n]);
    const byResponse = countDistinct(shown, 3, 1).map(([k, n]) => [RESPONSE_LABELS[k] ?? k, n]);
    const bySex = countDistinct(shown, 4, 1).map(([k, n]) => [SEX_LABELS[k] ?? k, n]);

    const totalCard = element("div", "", "card");
    totalCard.append(
      element("h3", "Matching subset"),
      element("div", shown.length.toLocaleString("en-US"), "figure"),
      element("div", `samples / ${uniqueSubjects.toLocaleString("en-US")} subjects`, "muted"),
    );

    $("subset-counts").replaceChildren(
      totalCard,
      card("Samples by project", byProject),
      card("Subjects by response", byResponse),
      card("Subjects by sex", bySex),
    );
    updateToggle();
    $("subset-download").disabled = !shown.length;
    show(shown, sort);
  };

  selects.forEach((s) => (s.onchange = update));
  reset.onclick = () => {
    selects.forEach((s, i) => (s.value = REQUESTED[i]));
    update();
  };
  $("subset-download").onclick = () => {
    const csv = [csvHeaders, ...shown].map((r) => r.join(",")).join("\n") + "\n";
    const link = element("a");
    link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    link.download = "subset_samples.csv";
    link.click();
    URL.revokeObjectURL(link.href);
  };
  update();
}

fetch("data.json")
  .then((response) => response.json())
  .then((data) => {
    showFrequencies(data);
    showResponders(data);
    showSubsets(data);
  });
