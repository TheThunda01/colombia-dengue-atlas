// One local comparison table serves both language editions.
(() => {
  "use strict";
  const el = (id) => document.getElementById("wp-" + id);
  const es = document.getElementById("week-study").lang === "es";
  const t = (en, sp) => (es ? sp : en);
  const fmt = new Intl.NumberFormat(t("en-US", "es-CO"));
  const number = (n) => n === null ? "—" : fmt.format(n).replace("-", "−");
  const signed = (n) => n > 0 ? "+" + number(n) : number(n);
  const event = el("event"), area = el("area"), years = el("years");
  const examples = Array.from(document.querySelectorAll(".wp-examples a"));
  const pairs = ["2019-2020", "2019-2021", "2019-2022", "2020-2021", "2020-2022", "2021-2022"];
  const labels = new Map();
  const data = new Map();
  const langPage = el("language").getAttribute("href");
  const defaultKey = "86/210/2020-2021";

  function parse(text) {
    const [head, ...lines] = text.trimEnd().split(/\r?\n/);
    const fields = head.split("\t");
    const integer = (s) => {
      if (s === "") return null;
      if (!/^-?\d+$/.test(s) || !Number.isSafeInteger(+s)) throw Error("count");
      return +s;
    };
    for (const line of lines) {
      const values = line.split("\t");
      if (values.length !== fields.length) throw Error("fields");
      const d = Object.fromEntries(fields.map((k, i) => [k, values[i]]));
      const pair = d.year_a + "-" + d.year_b;
      const key = [d.department_code, d.event_code, pair].join("/");
      if (data.has(key) || !pairs.includes(pair) || !["210", "220"].includes(d.event_code) ||
          !/^[0-9]{2}$/.test(d.department_code) || !d.department_name ||
          (labels.has(d.department_code) && labels.get(d.department_code) !== d.department_name)) {
        throw Error("selection");
      }
      for (const side of ["a", "b"]) {
        const weeks = d["weeks_" + side];
        if (!/^w[01]+$/.test(weeks) || weeks.length !== (d["year_" + side] === "2020" ? 54 : 53) ||
            weeks.split("1").length - 1 !== integer(d["n_" + side])) throw Error("weeks");
      }
      d.sharedWeeks = [];
      for (let w = 1; w <= 53; w++) {
        if (d.weeks_a[w] === "1" && d.weeks_b[w] === "1") d.sharedWeeks.push(w);
      }
      if (integer(d.n_shared) !== d.sharedWeeks.length) throw Error("overlap");
      for (const rule of ["all", "first52", "shared"]) {
        const a = integer(d[rule + "_a"]), b = integer(d[rule + "_b"]);
        const change = integer(d["delta_" + rule]);
        const any = (mask) => rule === "shared" ? d.sharedWeeks.length > 0 :
          (rule === "first52" ? mask.slice(1, 53) : mask).includes("1");
        if (a < 0 || b < 0 || any(d.weeks_a) !== (a !== null) || any(d.weeks_b) !== (b !== null) ||
            change !== (a === null || b === null ? null : b - a)) throw Error("totals");
        d[rule] = [a, b, change];
      }
      data.set(key, d);
      labels.set(d.department_code, d.department_name);
    }
    if (data.size !== 396 || labels.size !== 33 || !data.has(defaultKey)) throw Error("grid");
  }

  function ranges(weeks) {
    const items = [];
    for (let i = 0; i < weeks.length; i++) {
      const first = weeks[i];
      while (weeks[i + 1] === weeks[i] + 1) i++;
      items.push(first === weeks[i] ? String(first) : first + "–" + weeks[i]);
    }
    return items.join(", ") || t("None", "Ninguna");
  }

  function calendar(d) {
    const strip = el("strip"), list = el("list");
    const axis = document.createElement("div");
    axis.className = "wp-axis";
    const last = Math.max(d.weeks_a.length, d.weeks_b.length) - 1;
    for (const w of [1, 13, 26, 39, last]) {
      const tick = document.createElement("span");
      tick.style.gridColumn = w + 1;
      tick.textContent = w;
      axis.append(tick);
    }
    strip.replaceChildren(axis);
    list.replaceChildren();
    function add(label, weeks) {
      const term = document.createElement("dt"), detail = document.createElement("dd");
      term.textContent = label;
      detail.textContent = ranges(weeks);
      list.append(term, detail);
    }
    add(t("Both years", "Ambos años"), d.sharedWeeks);
    for (const side of ["a", "b"]) {
      const year = d["year_" + side], mask = d["weeks_" + side];
      const only = [], absent = [];
      const track = document.createElement("div");
      track.className = "wp-track";
      const label = document.createElement("b");
      label.textContent = year;
      track.append(label);
      for (let w = 1; w < mask.length; w++) {
        const mark = document.createElement("i");
        if (mask[w] === "0") {
          mark.className = "wp-empty";
          absent.push(w);
        } else if (d.sharedWeeks.includes(w)) {
          mark.className = "wp-both";
        } else {
          mark.className = "wp-only";
          only.push(w);
        }
        track.append(mark);
      }
      strip.append(track);
      add(t(year + " only", "Solo " + year), only);
      add(t("No record in ", "Sin registro en ") + year, absent);
    }
    const count = (year, n, mask) => year + " · " + n + t(" of ", " de ") + (mask.length - 1);
    el("coverage").textContent = t("Weeks with records", "Semanas con registros") + "   /   " +
      count(d.year_a, d.n_a, d.weeks_a) + "   /   " + count(d.year_b, d.n_b, d.weeks_b) +
      t("   /   Shared · ", "   /   En común · ") + d.n_shared;
  }

  function describe(d) {
    const all = d.all[2], subset = d.shared[2], n = d.sharedWeeks.length;
    if (all === null) {
      const both = d.all[0] === null && d.all[1] === null;
      const missing = d.all[0] === null ? d.year_a : d.year_b;
      return both ?
        t("Neither year has a record for this event. The change is unknown.",
          "Ninguno de los dos años tiene registros de este evento. Se desconoce el cambio.") :
        t("There are no records for this event in ", "No hay registros de este evento en ") +
          missing + t(". The change is unknown.", ". Se desconoce el cambio.");
    }
    if (!n) return t("Both years have records, but no week numbers overlap. Only the separate totals can be compared.",
      "Ambos años tienen registros, pero ninguna semana coincide. Solo se pueden comparar los totales por separado.");
    const change = (value) => {
      if (value === 0) return t("the count was unchanged", "la cifra fue la misma");
      const amount = fmt.format(Math.abs(value));
      const one = Math.abs(value) === 1;
      if (es) return "hubo " + amount + (one ? " caso " : " casos ") + (value > 0 ? "más" : "menos");
      return "there " + (one ? "was " : "were ") + amount + (value > 0 ? " more" : " fewer") + (one ? " case" : " cases");
    };
    const text = t("Across all recorded weeks, ", "Al incluir todas las semanas con registros, ") +
      change(all) + t(" in ", " en ") + d.year_b + ". ";
    if (n === +d.n_a && n === +d.n_b) return text +
      t("Both years have records for exactly the same weeks.", "Los dos años tienen registros en las mismas semanas.");
    const period = n === 1 ? t("In the only shared week, ", "En la única semana en común, ") :
      t("Across the " + n + " shared weeks, ", "En las " + n + " semanas en común, ");
    return text + period + change(subset) + ".";
  }

  function read(url) {
    const p = url.searchParams;
    const keys = ["department", "event", "years"];
    const key = keys.map((k) => p.get(k)).join("/");
    const invalid = keys.some((k) => p.has(k)) &&
      (!data.has(key) || keys.some((k) => p.getAll(k).length !== 1));
    el("note").hidden = !invalid;
    el("note").textContent = invalid ?
      t("The link does not specify a valid comparison. Showing Putumayo, 2020–2021.",
        "El enlace no corresponde a una comparación válida. Se muestra Putumayo, 2020–2021.") : "";
    const d = data.get(invalid ? "" : key) || data.get(defaultKey);
    area.value = d.department_code;
    event.value = d.event_code;
    years.value = d.year_a + "-" + d.year_b;
    const params = query().toString();
    el("language").href = langPage + "?" + params;
    for (const a of examples) {
      if (new URL(a.href).searchParams.toString() === params) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    }
    const period = document.createElement("span");
    period.textContent = years.value.replace("-", "–");
    el("title").replaceChildren(d.department_name + " · " + event.selectedOptions[0].text, period);
    el("result").textContent = describe(d);
    el("y1").textContent = d.year_a;
    el("y2").textContent = d.year_b;
    for (const row of document.querySelectorAll(".wp-table [data-rule]")) {
      const [a, b, delta] = d[row.dataset.rule];
      [number(a), number(b), signed(delta)].forEach((s, i) => { row.cells[i + 1].textContent = s; });
    }
    calendar(d);
    el("address").hidden = true;
    el("message").textContent = "";
    el("interactive").hidden = false;
  }

  const query = () => new URLSearchParams({department: area.value, event: event.value, years: years.value});
  function visit(url) {
    if (url.href !== location.href) history.pushState(null, "", url);
    read(url);
  }
  async function start() {
    const response = await fetch("data/week-pairs.tsv");
    if (!response.ok) throw Error("download");
    parse(await response.text());
    const ordered = Array.from(labels).sort((a, b) => a[1].localeCompare(b[1], "es"));
    for (const [code, name] of ordered) area.add(new Option(name, code));
    for (const pair of pairs) years.add(new Option(pair.replace("-", " → "), pair));
    read(new URL(location.href));
    for (const field of [area, event, years]) {
      field.addEventListener("change", () => visit(new URL("?" + query(), location.href)));
    }
    for (const a of examples) a.addEventListener("click", (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      visit(new URL(a.href));
    });
    window.addEventListener("popstate", () => read(new URL(location.href)));
    el("copy").addEventListener("click", async () => {
      const url = new URL("?" + query(), location.href);
      try {
        await navigator.clipboard.writeText(url.href);
        el("message").textContent = t("Link copied.", "Enlace copiado.");
      } catch {
        el("message").textContent = t("Copy the selected address.", "Copie la dirección seleccionada.");
        el("address").hidden = false;
        el("address").value = url.href;
        el("address").select();
      }
    });
  }
  start().catch(() => {
    el("interactive").hidden = true;
    el("note").hidden = false;
    el("note").textContent = t(
      "The comparison table could not load. Read the examples below or download the weekly CSV.",
      "No se pudo cargar la tabla. Consulte los ejemplos o descargue el archivo CSV semanal."
    );
  });
})();
