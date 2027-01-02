// Keep credentials and observations in this page's module only.
const byId = id => document.getElementById(id);
const editor = byId("editor");
const sourcePath = "/sovereign/inventory";
const labels = {
  name: "Name", manufacturer: "Manufacturer", material: "Material",
  td: "TD", mass_g: "Mass (g)", color: "Color",
};
let session;

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

function button(text, action, className = "quiet") {
  const node = element("button", text, className);
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}

function status(message, severity = "") {
  byId("status").textContent = message;
  byId("status").className = severity;
}

function signOut(message = "Signed out.") {
  if (session) {
    session.token = "";
    session.controller.abort();
    clearTimeout(session.timer);
    session = null;
  }
  editor.close();
  for (const id of ["editor", "inventory", "settings", "realms", "details", "run-status"]) {
    byId(id).replaceChildren();
  }
  byId("create").hidden = true;
  byId("console").hidden = true;
  byId("login-form").hidden = false;
  byId("login-form").querySelector("button").disabled = false;
  byId("search").value = byId("token").value = "";
  byId("token").focus();
  status(message);
}

async function api(s, path, method = "GET", data, revision) {
  const headers = {Authorization: "Bearer " + s.token};
  if (revision) headers["If-Inventory-Revision"] = revision;
  if (data !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch("/api/v1" + path, {
    method, headers, body: JSON.stringify(data), signal: s.controller.signal,
    cache: "no-store", credentials: "omit", redirect: "error",
  });
  if (response.status === 401 && session === s) signOut("Authorization failed. Sign in again.");
  const body = await response.json();
  if (session !== s) throw new Error();
  if (!response.ok) {
    const reason = body.code?.replaceAll("_", " ") || "HTTP " + response.status;
    if (revision && response.status >= 500 && !body.outcome) {
      throw new Error("Indeterminate response · " + reason, {cause: response.status});
    }
    const outcome = body.outcome || "Failed";
    const detail = outcome === reason ? outcome : outcome + " · " + reason;
    throw new Error(detail, {cause: response.status});
  }
  return {body, revision: response.headers.get("Inventory-Revision")};
}

const failure = error => error.cause ? error.message : "Unable to read the service response.";

// Serialize user actions while allowing sign-out and independent read-only status polling.
async function perform(s, action) {
  if (s.busy || session !== s) return;
  s.busy = true;
  byId("console").setAttribute("aria-busy", "true");
  for (const id of ["create", "refresh", "run"]) byId(id).disabled = true;
  status("Working…");
  try {
    await action();
  } catch (error) {
    if (session === s) {
      if (byId("console").hidden) signOut(failure(error));
      else status(failure(error), "error");
    }
  } finally {
    if (session === s) {
      s.busy = false;
      byId("console").removeAttribute("aria-busy");
      for (const id of ["create", "refresh", "run"]) byId(id).disabled = false;
    }
  }
}

function workReport(work) {
  const block = element("section");
  block.append(element("h4", work.realm_id + " · " + work.verification));
  if (work.reasons.length) block.append(element("p", work.reasons.join(", "), "error"));
  for (const [title, counts] of [["Planned", work.planned], ["Outcomes", work.outcomes]]) {
    const summary = Object.entries(counts).map(([name, count]) => name + " " + count);
    block.append(element("p", title + " · " + (summary.join(", ") || "none")));
  }
  for (const item of work.actions) {
    if (item.action === "hold") {
      block.append(element("p", "Hold · " + (item.key ?? "unknown") + " · " + item.reason, "notice"));
    }
  }
  for (const item of work.omissions) {
    block.append(element("p", ["Omission", item.key ?? "unknown", item.property_name, item.reason]
      .filter(Boolean).join(" · "), "notice"));
  }
  return block;
}

async function poll(s) {
  clearTimeout(s.timer);
  const cycle = ++s.cycle;
  let active = true;
  const panel = byId("run-status");
  try {
    const {body} = await api(s, "/reconciliations/current");
    if (session !== s || cycle !== s.cycle) return;
    active = Boolean(body.current || body.pending);
    panel.replaceChildren(element("p", body.pending ? "Run pending" : active ? "Active" : "Idle", "badge"));
    for (const [title, run] of [["Current", body.current], ["Latest", body.latest]]) {
      if (!run) continue;
      panel.append(element("h3", title + " · " + run.state),
        element("p", run.run_id + " · " + (run.finished_at || run.started_at), "muted"),
        element("p", run.source_validated ? "Source validated" : "Source validation unconfirmed"));
      if (run.reasons.length) panel.append(element("p", run.reasons.join(", "), "error"));
      panel.append(...run.work.map(workReport));
    }
  } catch (error) {
    if (session === s && cycle === s.cycle) {
      panel.replaceChildren(element("p", "Run status unknown · " + failure(error), "error"));
    }
  } finally {
    if (session === s && cycle === s.cycle) {
      s.timer = setTimeout(() => poll(s), active ? 2000 : 30000);
    }
  }
}

function can(s, operation) {
  const caps = s.inventory?.capabilities;
  return s.realm.role === "sovereign" && s.revision && caps?.access === "ready" &&
    caps.write_mode !== "disabled" && caps.completeness !== "unknown" &&
    caps.operations.includes("read") && caps.operations.includes(operation);
}

async function copyID(s, node) {
  try {
    await navigator.clipboard.writeText(node.textContent);
    if (session === s) status("Native ID copied.");
  } catch {
    if (!node.isConnected) return;
    const range = document.createRange();
    range.selectNodeContents(node);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    status("Native ID selected. Use your device’s copy command.");
  }
}

function recordButton(record, label, action, style) {
  const control = button(label, action, style);
  const name = record.fields.name?.value || record.product.key || "filament";
  control.setAttribute("aria-label", label + " · " + name + " · Native ID " + record.native_id);
  return control;
}

function renderRows(s) {
  if (!s.inventory) return;
  const query = byId("search").value.trim().toLowerCase();
  const table = element("table");
  // Preserve table semantics when mobile styles stack the cells.
  table.setAttribute("role", "table");
  const header = table.createTHead().insertRow();
  table.tHead.setAttribute("role", "rowgroup");
  header.setAttribute("role", "row");
  for (const title of ["Product", "Native ID", "Availability", "Fields"]) {
    header.append(element("th", title));
  }
  const writable = can(s, "update") || can(s, "delete");
  if (writable) header.append(element("th", "Actions"));
  for (const th of header.cells) {
    th.scope = "col";
    th.setAttribute("role", "columnheader");
  }
  const rows = table.createTBody();
  rows.setAttribute("role", "rowgroup");
  for (const record of s.inventory.records) {
    const product = record.product.key || "Unknown · " + record.product.candidates.join(", ");
    const fields = Object.entries(record.fields).map(([name, field]) =>
      labels[name] + " · " + (field.value ?? field.kind) + " (" + field.origin + ")");
    const terms = [record.native_id, product, record.unit_key, record.availability, ...fields];
    if (query && !terms.join(" ").toLowerCase().includes(query)) continue;
    const row = rows.insertRow();
    row.setAttribute("role", "row");
    function nextCell() {
      const cell = row.insertCell();
      cell.setAttribute("role", "cell");
      const label = element("span", header.cells[cell.cellIndex].textContent, "column-label");
      label.setAttribute("aria-hidden", "true");
      cell.append(label);
      return cell;
    }
    const identity = nextCell();
    identity.append(element("strong", record.fields.name?.value || product));
    if (record.fields.name?.value) identity.append(element("p", product, "muted"));
    if (record.unit_key) identity.append(element("p", record.unit_key));
    const id = element("code", record.native_id);
    nextCell().append(id, recordButton(record, "Copy ID", () => copyID(s, id)));
    const availability = nextCell();
    availability.append(element("span", record.availability, "badge " + record.availability),
      element("p", record.managed ? "Managed" : "Unmanaged"));
    const values = nextCell();
    for (const field of fields) values.append(element("div", field));
    if (writable) {
      if (!record.managed) {
        row.insertCell().setAttribute("role", "cell");
        continue;
      }
      const actions = nextCell();
      if (can(s, "update")) actions.append(recordButton(record, "Edit", () => edit(s, "update", record)));
      if (can(s, "delete")) actions.append(recordButton(record, "Delete", () => edit(s, "delete", record), "danger"));
    }
  }
  table.createCaption().textContent = rows.rows.length + " of " + s.inventory.records.length + " records";
  byId("inventory").replaceChildren(table);
}

const realmPath = realm => "/realms/" + encodeURIComponent(realm.id);

function describe(s) {
  const realm = s.realm;
  const caps = s.inventory?.capabilities || realm.capabilities;
  const panel = byId("details");
  panel.replaceChildren(element("h3", [realm.id, realm.strategy, caps.access].join(" · ")),
    element("p", "Scope · " + realm.scope, "muted"));
  if (caps.access !== "unsupported") {
    panel.append(button("Connect", () => perform(s, async () => {
      await api(s, realmPath(realm) + "/connect", "POST");
      await refresh(s, realm.id);
    })));
  }
  if (realm.role === "vassal") panel.append(element("p", "Read only"));
  else {
    const unavailable = ["create", "update", "delete"].filter(op => !can(s, op));
    if (unavailable.length) panel.append(element("p", "Unsupported or unavailable · " + unavailable.join(", ")));
  }
  if (!s.inventory) return;
  panel.append(element("p", "Observed · " + s.inventory.observed_at, "muted"));
  const comparison = s.inventory.comparison;
  if (comparison) {
    panel.append(element("p", "Comparison · " + comparison.status + " · " +
      (comparison.observed_at ?? "No prior observation"), "notice"));
    if (comparison.report) panel.append(workReport(comparison.report));
  }
}

async function refresh(s, selected, outcome = "", severity = "") {
  s.inventory = s.revision = null;
  byId("create").hidden = true;
  byId("inventory").replaceChildren();
  byId("details").replaceChildren();
  try {
    const {body: settings} = await api(s, "/settings");
    if (session !== s) return;
    const id = selected ?? settings.sovereign_id;
    if (s.realm?.id !== id) byId("search").value = "";
    s.realm = settings.realms.find(r => r.id === id);
    byId("settings").replaceChildren(element("pre", JSON.stringify(settings, null, 2)));
    byId("realms").replaceChildren(...settings.realms.map(realm => {
      const tab = button(realm.id + " · " + realm.role, () =>
        perform(s, () => refresh(s, realm.id)));
      if (realm.id === id) tab.setAttribute("aria-current", "page");
      return tab;
    }));
    describe(s);
    if (byId("console").hidden) {
      byId("login-form").hidden = true;
      byId("console").hidden = false;
    }
    if (document.activeElement === document.body || byId("login-form").contains(document.activeElement)) {
      byId("realms").querySelector("[aria-current]").focus();
    }
    poll(s);
    const path = s.realm.role === "sovereign" ? sourcePath : realmPath(s.realm) + "/inventory";
    const result = await api(s, path);
    if (session !== s) return;
    s.inventory = result.body;
    s.revision = result.revision;
    byId("create").hidden = !can(s, "create");
    describe(s);
    renderRows(s);
    status(outcome || "Inventory refreshed.", severity);
  } catch (error) {
    if (session !== s) return;
    if (byId("console").hidden) throw error;
    if (!byId("details").hasChildNodes()) {
      byId("details").append(element("p", "Realm status unknown. Refresh to check access.", "notice"));
    }
    status([outcome, "Inventory unavailable", failure(error)].filter(Boolean).join(" · "), "error");
  }
}

function field(form, label, name, options = {}) {
  const input = Object.assign(element("input"), {name, ...options});
  const wrapper = element("label", label);
  wrapper.append(input);
  form.append(wrapper);
  return input;
}

function changesForm(form, caps, record) {
  const keyOptions = {pattern: "[A-Za-z0-9_.\\-]+:\\S+", placeholder: "namespace:value"};
  if (!record) {
    field(form, "Product key", "key", {...keyOptions, required: true});
    if (caps.granularity === "unit") field(form, "Unit key", "unit_key", keyOptions);
  }
  const availability = element("select");
  availability.name = "available";
  availability.add(new Option(record ? "Keep " + record.availability : "Unspecified", ""));
  availability.add(new Option("Available", "true"));
  availability.add(new Option("Unavailable", "false"));
  const label = element("label", "Availability");
  label.append(availability);
  form.append(label, element("p", "Blank fields are omitted. Use Clear to remove a value.", "muted"));
  const controls = [];
  for (const name of caps.supported) {
    const required = caps.required.includes(name);
    const numeric = name === "mass_g" || name === "td";
    const original = record?.fields[name]?.value;
    const input = field(form, labels[name], name, {
      required: !record && required, value: original ?? "",
      ...(numeric ? {type: "number", min: "0", step: "any"} : {}),
      ...(name === "color" ? {pattern: "#[0-9A-Fa-f]{6}", placeholder: "#RRGGBB"} : {}),
    });
    let clear;
    if (record && !required && caps.clearable.includes(name)) {
      clear = field(form, "Clear " + labels[name], "clear_" + name, {type: "checkbox"});
      clear.addEventListener("change", () => { input.disabled = clear.checked; });
    }
    controls.push({name, original, input, clear, numeric});
  }
  return () => {
    const payload = {};
    if (!record) {
      payload.key = form.elements.key.value;
      if (form.elements.unit_key?.value) payload.unit_key = form.elements.unit_key.value;
    }
    if (availability.value) payload.available = availability.value === "true";
    const fields = {};
    for (const {name, input, original, clear, numeric} of controls) {
      if (clear?.checked) fields[name] = {kind: "cleared"};
      else if (input.value.trim()) {
        const value = numeric ? input.valueAsNumber : input.value;
        if (name === "td" && value <= 0) throw new Error("TD must be positive.");
        if (value !== original) fields[name] = {kind: "known", value};
      }
    }
    if (Object.keys(fields).length) payload.fields = fields;
    if (!Object.keys(payload).length) throw new Error("Change a field before saving.");
    return payload;
  };
}

function edit(s, operation, record) {
  if (s.busy || !can(s, operation)) return;
  const deleting = operation === "delete";
  const title = {create: "Add filament", update: "Edit filament", delete: "Delete filament"}[operation];
  const form = element("form");
  form.autocomplete = "off";
  form.append(element("h2", title));
  editor.removeAttribute("aria-describedby");
  if (record) {
    const description = element("p", [record.fields.name?.value, record.product.key,
      "Native ID " + record.native_id].filter(Boolean).join(" · "));
    description.id = "editing-record";
    editor.setAttribute("aria-describedby", description.id);
    form.append(description);
  }
  if (deleting) form.append(element("p", "Remove this record from the sovereign inventory?", "notice"));
  const readChanges = deleting ? () => undefined : changesForm(form, s.inventory.capabilities, record);
  const warning = element("p", "", "error");
  warning.setAttribute("role", "alert");
  const actions = element("div", "", "actions");
  const cancel = button("Cancel", () => editor.close());
  cancel.autofocus = deleting;
  const submit = element("button", deleting ? "Confirm delete" : "Save", deleting ? "danger" : "primary");
  submit.type = "submit";
  actions.append(cancel, submit);
  form.append(warning, actions);
  const revision = s.revision;
  form.addEventListener("submit", event => {
    event.preventDefault();
    if (!editor.open || s.busy || !revision || s.revision !== revision) return;
    let data;
    try {
      data = readChanges();
    } catch (error) {
      warning.textContent = error.message;
      return;
    }
    editor.close();
    // A successful write replaces the row controls. Keep focus at the results
    // instead of losing it when a row disappears or the add button is disabled.
    byId("inventory").focus();
    perform(s, async () => {
      const method = {create: "POST", update: "PATCH", delete: "DELETE"}[operation];
      const path = record ? sourcePath + "/" + encodeURIComponent(record.locator) : sourcePath;
      s.revision = null;
      let outcome, severity;
      try {
        const {body} = await api(s, path, method, data, revision);
        outcome = [body.operation, body.outcome, body.native_id].join(" · ");
      } catch (error) {
        if (session !== s) return;
        severity = "error";
        outcome = (error.cause ? failure(error) : "Indeterminate response") +
          ". No automatic retry. Review inventory before making another change.";
      }
      if (session === s) await refresh(s, s.realm.id, outcome, severity);
    });
  });
  editor.setAttribute("aria-label", title);
  editor.replaceChildren(form);
  editor.showModal();
}

editor.addEventListener("close", () => {
  if (!editor.open) editor.replaceChildren();
});
byId("login-form").addEventListener("submit", event => {
  event.preventDefault();
  if (session) return;
  const token = byId("token").value;
  byId("token").value = "";
  byId("login-form").querySelector("button").disabled = true;
  const s = {token, controller: new AbortController(), cycle: 0};
  session = s;
  perform(s, () => refresh(s));
});
byId("logout").addEventListener("click", () => signOut());
window.addEventListener("pagehide", () => signOut(""));
byId("search").addEventListener("input", () => { if (session) renderRows(session); });
byId("create").addEventListener("click", () => edit(session, "create"));
byId("refresh").addEventListener("click", () =>
  perform(session, () => refresh(session, session.realm.id)));
byId("run").addEventListener("click", () => {
  const s = session;
  perform(s, async () => {
    const {body} = await api(s, "/reconciliations", "POST");
    if (session !== s) return;
    status("Reconciliation " + body.disposition + " · " + body.active_run_id);
    poll(s);
  });
});
