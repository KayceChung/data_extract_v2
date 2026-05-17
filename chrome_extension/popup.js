const DEFAULT_SHEETS_WEB_APP_URL = "https://script.google.com/macros/s/AKfycbyL6ciqQOtp1cbcbLVnYd_WMvZg4pwUXQzUQg-1mtO9ny91iIMA4mJA9nGO02XCI5BSzA/exec";
const DEFAULT_OUTPUT_TEXT = "Chua co du lieu.";
const ROUTE_ALL_VALUE = "__all__";

const tokenMeta = document.getElementById("tokenMeta");
const routeSelect = document.getElementById("routeSelect");
const rangeFromDateInput = document.getElementById("rangeFromDate");
const rangeToDateInput = document.getElementById("rangeToDate");
const output = document.getElementById("output");
const loadRoutesButton = document.getElementById("loadRoutes");
const runTripRangeSummaryButton = document.getElementById("runTripRangeSummary");
const refreshTokenButton = document.getElementById("refreshToken");
const copyJsonButton = document.getElementById("copyJson");
const pushToSheetButton = document.getElementById("pushToSheet");
const sheetsWebAppUrlInput = document.getElementById("sheetsWebAppUrl");
const toggleNetworkCaptureButton = document.getElementById("toggleNetworkCapture");
const showNetworkLogsButton = document.getElementById("showNetworkLogs");
const copyNetworkLogsButton = document.getElementById("copyNetworkLogs");
const clearNetworkLogsButton = document.getElementById("clearNetworkLogs");
const clearTripCaptureButton = document.getElementById("clearTripCapture");

let lastJsonText = "";
let routeCatalog = [];

function getTodayValue() {
  return new Date().toISOString().slice(0, 10);
}

function toDateInputValue(value) {
  const text = String(value || "").trim();
  if (!text) {
    return "";
  }

  if (/^\d{4}-\d{2}-\d{2}$/.test(text)) {
    return text;
  }

  const match = text.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (match) {
    const [, dd, mm, yyyy] = match;
    return `${yyyy}-${mm}-${dd}`;
  }

  return "";
}

function toDisplayDateValue(value) {
  const text = String(value || "").trim();
  if (!text) {
    return "";
  }

  if (/^\d{2}\/\d{2}\/\d{4}$/.test(text)) {
    return text;
  }

  const match = text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (match) {
    const [, yyyy, mm, dd] = match;
    return `${dd}/${mm}/${yyyy}`;
  }

  return text;
}

function toComparableDateKey(value) {
  const iso = toDateInputValue(value);
  return iso || "";
}

function normalizeText(value) {
  const text = String(value == null ? "" : value).trim().toLowerCase();
  if (!text) {
    return "";
  }
  return text.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
}

function renderOutput(value) {
  lastJsonText = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  output.textContent = lastJsonText;
}

function parseAreaName(areaInfo) {
  if (areaInfo == null) {
    return "";
  }

  const text = String(areaInfo).trim();
  if (!text) {
    return "";
  }

  const parts = text.split("|");
  if (parts.length >= 4) {
    return String(parts[3] || "").trim();
  }

  return text;
}

function parseAreaId(areaInfo) {
  if (areaInfo == null) {
    return null;
  }

  if (typeof areaInfo === "object") {
    const candidate = areaInfo.id ?? areaInfo.area_id ?? areaInfo.areaId;
    if (candidate == null) {
      return null;
    }
    const num = Number(candidate);
    return Number.isFinite(num) ? num : null;
  }

  const text = String(areaInfo).trim();
  if (!text) {
    return null;
  }
  const parts = text.split("|");
  const first = Number(parts[0]);
  return Number.isFinite(first) ? first : null;
}

function parseDriverNames(teamInfo) {
  if (!teamInfo) {
    return { driver1: "", driver2: "" };
  }

  const names = [];
  for (const chunk of String(teamInfo).split("~")) {
    const parts = chunk.split("|");
    if (parts.length >= 3) {
      const name = String(parts[2] || "").trim();
      if (name && !names.includes(name)) {
        names.push(name);
      }
    }
    if (names.length >= 2) {
      break;
    }
  }

  return {
    driver1: names[0] || "",
    driver2: names[1] || "",
  };
}

function extractLicensePlate(vehicleInfo) {
  if (!vehicleInfo) {
    return "";
  }

  if (typeof vehicleInfo === "object") {
    const plate = vehicleInfo.license_plate || vehicleInfo.licensePlate;
    return plate ? String(plate).trim() : "";
  }

  const text = String(vehicleInfo).trim();
  if (!text) {
    return "";
  }

  const parts = text.split("|").map((part) => part.trim()).filter(Boolean);
  for (const part of parts) {
    if (part.includes("-") && /\d/.test(part)) {
      return part;
    }
  }

  if (parts.length >= 2) {
    return parts[1];
  }
  return parts[0] || "";
}

function normalizeTripRow(row) {
  if (Array.isArray(row)) {
    return {
      trip_id: row[0] != null ? String(row[0]).trim() : "",
      route_name: row[1] != null ? String(row[1]).trim() : "",
      departure_time: row[8] != null ? String(row[8]).trim() : "",
      team_info: row[10],
      vehicle_info: row[11],
      from_area: row[12],
      to_area: row[13],
      note: row[14] != null ? String(row[14]).trim() : "",
      route_id: null,
    };
  }

  if (row && typeof row === "object") {
    return {
      trip_id: row.Id != null ? String(row.Id).trim() : row.id != null ? String(row.id).trim() : row.trip_id != null ? String(row.trip_id).trim() : "",
      route_name: row.Name != null ? String(row.Name).trim() : row.name != null ? String(row.name).trim() : row.RouteName != null ? String(row.RouteName).trim() : "",
      departure_time: row.Time != null ? String(row.Time).trim() : row.departure_time != null ? String(row.departure_time).trim() : "",
      team_info: row.TeamInfo ?? row.team_info,
      vehicle_info: row.VehicleInfo ?? row.vehicle_info,
      from_area: row.FromArea ?? row.from_area,
      to_area: row.ToArea ?? row.to_area,
      note: row.Note != null ? String(row.Note).trim() : row.note != null ? String(row.note).trim() : row.ExtraNote != null ? String(row.ExtraNote).trim() : "",
      route_id: row.route_id ?? row.routeId ?? row.RouteId ?? null,
    };
  }

  return null;
}

function buildRouteCatalogFromRows(rows) {
  const seen = new Set();
  const routes = [];

  for (const row of rows || []) {
    const normalized = normalizeTripRow(row);
    if (!normalized || !normalized.trip_id) {
      continue;
    }

    const fromText = parseAreaName(normalized.from_area);
    const toText = parseAreaName(normalized.to_area);
    const routeName = normalized.route_name || [fromText, toText].filter(Boolean).join(" - ");
    if (!routeName) {
      continue;
    }

    const route = {
      routeName,
      fromText,
      toText,
      fromId: parseAreaId(normalized.from_area),
      toId: parseAreaId(normalized.to_area),
      routeId: Number.isFinite(Number(normalized.route_id)) ? Number(normalized.route_id) : null,
    };

    const value = JSON.stringify(route);
    if (seen.has(value)) {
      continue;
    }
    seen.add(value);

    routes.push({
      ...route,
      value,
      label: route.routeName,
    });
  }

  routes.sort((a, b) => a.label.localeCompare(b.label, "vi"));
  return routes;
}

function buildRouteCatalogFromItems(items) {
  const seen = new Set();
  const routes = [];

  for (const item of items || []) {
    if (!item || typeof item !== "object") {
      continue;
    }

    const fromText = String(item.tu || "").trim();
    const toText = String(item.den || "").trim();
    const routeName = String(item.tuyen || "").trim() || [fromText, toText].filter(Boolean).join(" - ");
    if (!routeName) {
      continue;
    }

    const route = {
      routeName,
      fromText,
      toText,
      fromId: null,
      toId: null,
      routeId: null,
    };

    const value = JSON.stringify(route);
    if (seen.has(value)) {
      continue;
    }
    seen.add(value);

    routes.push({ ...route, value, label: route.routeName });
  }

  routes.sort((a, b) => a.label.localeCompare(b.label, "vi"));
  return routes;
}

function populateRouteSelect(selectedValue) {
  routeSelect.textContent = "";

  const allOption = document.createElement("option");
  allOption.value = ROUTE_ALL_VALUE;
  allOption.textContent = "Tat ca tuyen";
  routeSelect.appendChild(allOption);

  for (const route of routeCatalog) {
    const option = document.createElement("option");
    option.value = route.value;
    option.textContent = route.label;
    routeSelect.appendChild(option);
  }

  const available = new Set([ROUTE_ALL_VALUE, ...routeCatalog.map((route) => route.value)]);
  routeSelect.value = available.has(selectedValue) ? selectedValue : ROUTE_ALL_VALUE;
}

function routeMatchesFilter(item, routeFilter) {
  if (!routeFilter) {
    return true;
  }

  const itemRouteName = normalizeText(item.tuyen);
  const itemFrom = normalizeText(item.tu);
  const itemTo = normalizeText(item.den);

  const filterRouteName = normalizeText(routeFilter.routeName);
  const filterFrom = normalizeText(routeFilter.fromText);
  const filterTo = normalizeText(routeFilter.toText);

  if (filterRouteName && itemRouteName === filterRouteName) {
    return true;
  }

  const fromMatch = !filterFrom || itemFrom.includes(filterFrom);
  const toMatch = !filterTo || itemTo.includes(filterTo);
  return fromMatch && toMatch;
}

function parseRouteSelection() {
  const value = routeSelect.value;
  if (!value || value === ROUTE_ALL_VALUE) {
    return null;
  }

  try {
    const parsed = JSON.parse(value);
    return {
      routeName: String(parsed.routeName || ""),
      fromText: String(parsed.fromText || ""),
      toText: String(parsed.toText || ""),
    };
  } catch (_error) {
    return null;
  }
}

function extractDateFromCapture(capture) {
  if (capture && capture.captureDate) {
    return toDisplayDateValue(capture.captureDate);
  }

  return toDisplayDateValue(getTodayValue());
}

function buildItemsFromCaptureRows(rows, captureDate, routeFilter) {
  const items = [];
  const seenKeys = new Set();
  const ngay = toDisplayDateValue(captureDate || getTodayValue());

  for (const row of rows || []) {
    const normalized = normalizeTripRow(row);
    if (!normalized || !normalized.trip_id) {
      continue;
    }

    const tu = parseAreaName(normalized.from_area);
    const den = parseAreaName(normalized.to_area);
    const routeName = normalized.route_name || [tu, den].filter(Boolean).join(" - ");
    const drivers = parseDriverNames(normalized.team_info);
    const item = {
      ngay,
      trip_id: normalized.trip_id,
      tuyen: routeName,
      tu,
      den,
      gio_xuat_ben: normalized.departure_time || "",
      tai_xe_1: drivers.driver1 || "",
      tai_xe_2: drivers.driver2 || "",
      bks: extractLicensePlate(normalized.vehicle_info),
      note: normalized.note || "",
    };

    if (!routeMatchesFilter(item, routeFilter)) {
      continue;
    }

    const uniqueKey = `${item.ngay}|${item.trip_id}`;
    if (seenKeys.has(uniqueKey)) {
      continue;
    }
    seenKeys.add(uniqueKey);

    items.push(item);
  }

  return items;
}

function getNetworkState() {
  return new Promise((resolve) => {
    chrome.storage.local.get(["networkCaptureEnabled", "networkLogs"], (items) => {
      resolve({
        enabled: Boolean(items.networkCaptureEnabled),
        logs: Array.isArray(items.networkLogs) ? items.networkLogs : [],
      });
    });
  });
}

function setNetworkCaptureEnabled(enabled) {
  chrome.runtime.sendMessage({ type: "NETWORK_CAPTURE_SET", enabled: Boolean(enabled) });
}

function clearNetworkLogs() {
  chrome.runtime.sendMessage({ type: "NETWORK_CAPTURE_CLEAR" });
}

function clearTripCapture() {
  chrome.runtime.sendMessage({ type: "TRIP_CAPTURE_CLEAR" });
}

function queryNhaxeTabs() {
  return new Promise((resolve) => {
    try {
      chrome.tabs.query(
        {
          url: ["https://*.vexere.com/*", "https://vexere.com/*"],
        },
        (tabs) => {
          if (chrome.runtime.lastError) {
            resolve([]);
            return;
          }
          resolve(Array.isArray(tabs) ? tabs : []);
        }
      );
    } catch (_error) {
      resolve([]);
    }
  });
}

function createNhaxeTab() {
  return new Promise((resolve) => {
    try {
      chrome.tabs.create(
        {
          url: "https://nhaxe.vexere.com/bus-management-ver2",
          active: true,
        },
        () => {
          resolve();
        }
      );
    } catch (_error) {
      resolve();
    }
  });
}

async function ensureAutomatedStep1And2() {
  const state = await getNetworkState();
  if (!state.enabled) {
    setNetworkCaptureEnabled(true);
  }

  const tabs = await queryNhaxeTabs();
  const hasNhaxeTab = tabs.some((tab) => {
    const url = String(tab?.url || "");
    return /https:\/\/(?:[^/]+\.)?vexere\.com\//i.test(url);
  });

  if (!hasNhaxeTab) {
    await createNhaxeTab();
  }
}

async function refreshNetworkButtons() {
  const state = await getNetworkState();
  toggleNetworkCaptureButton.textContent = state.enabled ? "Tat doc network" : "Bat doc network";
}

function getStorageSnapshot() {
  return new Promise((resolve) => {
    chrome.storage.local.get([
      "tripApiContext",
      "latestTripCapture",
      "tripCaptureHistory",
      "routeSelectionValue",
      "rangeFromDate",
      "rangeToDate",
      "sheetsWebAppUrl",
    ], (items) => {
      resolve(items);
    });
  });
}

function saveState() {
  chrome.storage.local.set({
    routeSelectionValue: routeSelect.value || ROUTE_ALL_VALUE,
    rangeFromDate: toDisplayDateValue(rangeFromDateInput.value.trim()),
    rangeToDate: toDisplayDateValue(rangeToDateInput.value.trim()),
    sheetsWebAppUrl: sheetsWebAppUrlInput.value.trim(),
  });
}

function summarizeCapture(items) {
  if (!items.latestTripCapture) {
    tokenMeta.textContent = "Chua co snapshot get_trips. Mo tab nhaxe.vexere.com va doi request get_trips chay.";
    return;
  }

  const capture = items.latestTripCapture;
  const captureDate = capture.captureDate || "khong ro ngay";
  const updatedAt = capture.updatedAt || "khong ro thoi gian";
  const rowCount = Number.isFinite(Number(capture.rowCount)) ? Number(capture.rowCount) : 0;
  tokenMeta.textContent = `Snapshot moi nhat: ${captureDate}; ${rowCount} rows; cap nhat: ${updatedAt}`;
}

function collectRowsInRange(history, fromDate, toDate) {
  const fromKey = toComparableDateKey(fromDate || "") || "0000-00-00";
  const toKey = toComparableDateKey(toDate || "") || "9999-12-31";

  const selected = (Array.isArray(history) ? history : []).filter((entry) => {
    const dateKey = toComparableDateKey(entry.captureDate || "");
    if (!dateKey) {
      return false;
    }
    return dateKey >= fromKey && dateKey <= toKey;
  });

  selected.sort((a, b) => {
    const ak = toComparableDateKey(a.captureDate || "");
    const bk = toComparableDateKey(b.captureDate || "");
    return ak.localeCompare(bk);
  });

  return selected;
}

function getAvailableCaptureDates(history) {
  const dates = new Set();
  for (const entry of Array.isArray(history) ? history : []) {
    const date = String(entry?.captureDate || "").trim();
    if (!date) {
      continue;
    }
    dates.add(toDisplayDateValue(date));
  }

  return Array.from(dates).sort((a, b) => toComparableDateKey(a).localeCompare(toComparableDateKey(b)));
}

async function refreshFromStorage() {
  const items = await getStorageSnapshot();
  summarizeCapture(items);

  sheetsWebAppUrlInput.value = items.sheetsWebAppUrl || DEFAULT_SHEETS_WEB_APP_URL;
  rangeFromDateInput.value = toDateInputValue(items.rangeFromDate) || toDateInputValue(items.latestTripCapture?.captureDate) || getTodayValue();
  rangeToDateInput.value = toDateInputValue(items.rangeToDate) || toDateInputValue(items.latestTripCapture?.captureDate) || getTodayValue();

  const latestItems = Array.isArray(items.latestTripCapture?.items) ? items.latestTripCapture.items : [];
  if (latestItems.length > 0) {
    routeCatalog = buildRouteCatalogFromItems(latestItems);
  } else {
    const latestRows = Array.isArray(items.latestTripCapture?.rows) ? items.latestTripCapture.rows : [];
    routeCatalog = buildRouteCatalogFromRows(latestRows);
  }
  populateRouteSelect(items.routeSelectionValue || ROUTE_ALL_VALUE);
  saveState();
}

async function loadRoutesFromCapture() {
  const items = await getStorageSnapshot();
  const latestItems = Array.isArray(items.latestTripCapture?.items) ? items.latestTripCapture.items : [];
  const latestRows = Array.isArray(items.latestTripCapture?.rows) ? items.latestTripCapture.rows : [];

  routeCatalog = latestItems.length > 0 ? buildRouteCatalogFromItems(latestItems) : buildRouteCatalogFromRows(latestRows);
  populateRouteSelect(items.routeSelectionValue || ROUTE_ALL_VALUE);
  saveState();

  renderOutput({
    message: "Da nap danh sach tuyen tu snapshot get_trips.",
    route_count: routeCatalog.length,
    capture_date: items.latestTripCapture?.captureDate || null,
    row_count: latestItems.length > 0 ? latestItems.length : latestRows.length,
  });
}

async function runDirectTripExtraction() {
  const items = await getStorageSnapshot();
  const history = Array.isArray(items.tripCaptureHistory) ? items.tripCaptureHistory : [];
  if (history.length === 0) {
    renderOutput({
      error: "Chua co snapshot get_trips.",
      hint: "Bat network capture, mo tab nhaxe.vexere.com va doi bang chuyen xe tai xong.",
    });
    return;
  }

  const fromDate = rangeFromDateInput.value.trim();
  const toDate = rangeToDateInput.value.trim();
  let selectedCaptures = collectRowsInRange(history, fromDate, toDate);
  const availableDates = getAvailableCaptureDates(history);

  if (selectedCaptures.length === 0) {
    const latestCapture = history[history.length - 1] || null;
    if (!latestCapture) {
      renderOutput({
        error: "Khong co snapshot trong khoang ngay da chon.",
        from_date: toDisplayDateValue(fromDate),
        to_date: toDisplayDateValue(toDate),
        available_capture_dates: availableDates,
      });
      return;
    }

    selectedCaptures = [latestCapture];
    rangeFromDateInput.value = toDateInputValue(latestCapture.captureDate) || rangeFromDateInput.value;
    rangeToDateInput.value = toDateInputValue(latestCapture.captureDate) || rangeToDateInput.value;
    saveState();
  }

  const routeFilter = parseRouteSelection();
  const mergedItems = [];
  const seen = new Set();

  for (const capture of selectedCaptures) {
    let captureItems = Array.isArray(capture.items) ? capture.items : [];
    if (captureItems.length === 0) {
      const rows = Array.isArray(capture.rows) ? capture.rows : [];
      captureItems = buildItemsFromCaptureRows(rows, capture.captureDate || extractDateFromCapture(capture), routeFilter);
    }

    for (const item of captureItems) {
      if (routeFilter && !routeMatchesFilter(item, routeFilter)) {
        continue;
      }
      const key = `${item.ngay}|${item.trip_id}`;
      if (seen.has(key)) {
        continue;
      }
      seen.add(key);
      mergedItems.push(item);
    }
  }

  const payload = {
    count: mergedItems.length,
    from_date: toDisplayDateValue(fromDate),
    to_date: toDisplayDateValue(toDate),
    route_label: routeFilter ? routeFilter.routeName || [routeFilter.fromText, routeFilter.toText].filter(Boolean).join(" - ") : "Tat ca tuyen",
    captures_used: selectedCaptures.map((capture) => ({
      capture_date: capture.captureDate,
      row_count: capture.rowCount,
      updated_at: capture.updatedAt,
    })),
    available_capture_dates: availableDates,
    items: mergedItems,
  };

  if (collectRowsInRange(history, fromDate, toDate).length === 0) {
    payload.warning = "Khong co snapshot trong khoang ngay da chon. Da tu dong dung snapshot gan nhat.";
  }

  renderOutput(payload);
  chrome.storage.local.set({ lastTripRangeSummary: payload });
}

async function pushCapturedTripsToSheet() {
  const sheetsUrl = sheetsWebAppUrlInput.value.trim();
  if (!sheetsUrl) {
    renderOutput({ error: "Chua co Google Sheets Web App URL." });
    return;
  }

  // Get captured trips from storage
  const snapshot = await new Promise((resolve) => {
    chrome.storage.local.get(["latestTripCapture"], (items) => {
      resolve(items.latestTripCapture || null);
    });
  });

  if (!snapshot || !snapshot.items || snapshot.items.length === 0) {
    renderOutput({
      error: "Khong co du lieu trip capture.",
      hint: "Bat network capture, mo tab nhaxe.vexere.com, doi request get_trips chay, sau do thu lai.",
    });
    return;
  }

  pushToSheetButton.disabled = true;
  pushToSheetButton.textContent = "Dang xu ly du lieu...";

  try {
    // Prepare payload for server
    const payload = {
      items: snapshot.items,
      capture_date: snapshot.captureDate || null,
      source: snapshot.source || "extension",
    };

    // Optional: send to backend for processing (if backend URL available)
    let itemsForSheet = payload.items;
    let processedViaServer = false;

    try {
      const backendUrl = await new Promise((resolve) => {
        chrome.storage.local.get(["backendUrl"], (items) => {
          resolve(items.backendUrl || "");
        });
      });

      if (backendUrl && backendUrl.includes("localhost") || backendUrl.includes("127.0.0.1") || backendUrl.includes("railway") || backendUrl.includes("render")) {
        // Try to send to backend /captured-trips endpoint
        try {
          const serverResponse = await fetch(`${backendUrl}/captured-trips`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });

          if (serverResponse.ok) {
            const serverData = await serverResponse.json();
            if (serverData.status === "ok" && Array.isArray(serverData.items)) {
              itemsForSheet = serverData.items;
              processedViaServer = true;
            }
          }
        } catch (_serverError) {
          // Fail silent - will use items as-is
        }
      }
    } catch (_error) {
      // Ignore - will use items as-is
    }

    // Format items for Google Sheets
    const formattedItems = itemsForSheet.map((item) => {
      if (Array.isArray(item)) {
        // Already in array format from server
        return item;
      }

      // Convert from object to array format for Sheets
      // Order: ID, Ngay, Trip ID, Tuyen, Tu, Den, Gio xuat ben, Tai xe, BKS, Cap nhat luc, Ghi chu, Loai luot
      return [
        item.id || item.trip_id || "",
        item.ngay || "",
        item.trip_id || "",
        item.tuyen || "",
        item.tu || "",
        item.den || "",
        item.gio_xuat_ben || "",
        item.tai_xe || item.tai_xe_1 || "",
        item.bks || "",
        new Date().toISOString(),
        item.ghi_chu || item.note || "",
        "", // loai_luot - let sheets determine
      ];
    });

    // Push to Google Sheets
    const response = await fetch(sheetsUrl, {
      method: "POST",
      headers: { "Content-Type": "text/plain" },
      body: JSON.stringify({
        from_date: toDisplayDateValue(snapshot.captureDate || getTodayValue()),
        to_date: toDisplayDateValue(snapshot.captureDate || getTodayValue()),
        items: formattedItems,
      }),
    });

    const text = await response.text();
    let result;
    try {
      result = JSON.parse(text);
    } catch (_error) {
      result = { message: text };
    }

    if (!response.ok || result.status === "error") {
      throw new Error(result.message || `HTTP ${response.status}`);
    }

    renderOutput({
      status: "ok",
      message: result.message || "Da day du lieu captured len Google Sheet thanh cong.",
      rows_written: result.rows_written,
      rows_updated: result.rows_updated,
      rows_skipped: result.rows_skipped,
      capture_date: snapshot.captureDate,
      total_items: snapshot.items.length,
      processed_via_server: processedViaServer,
    });
  } catch (error) {
    renderOutput({
      error: `Khong the day du lieu captured len Sheet: ${error.message || String(error)}`,
      hint: "Kiem tra lai URL Google Sheets Web App va thong tin dang nhap.",
    });
  } finally {
    pushToSheetButton.disabled = false;
    pushToSheetButton.textContent = "Day len Google Sheet";
  }
}

async function pushToSheet() {
  const sheetsUrl = sheetsWebAppUrlInput.value.trim();
  if (!sheetsUrl) {
    renderOutput({ error: "Chua co Google Sheets Web App URL." });
    return;
  }

  let data;
  try {
    data = JSON.parse(lastJsonText);
  } catch (_e) {
    renderOutput({ error: "Chua co JSON hop le de day len Sheet." });
    return;
  }

  if (!data || !Array.isArray(data.items) || data.items.length === 0) {
    renderOutput({ error: "Du lieu khong co items de day len Sheet." });
    return;
  }

  pushToSheetButton.disabled = true;
  pushToSheetButton.textContent = "Dang day len Sheet...";

  try {
    const response = await fetch(sheetsUrl, {
      method: "POST",
      headers: { "Content-Type": "text/plain" },
      body: JSON.stringify({
        from_date: data.from_date || toDisplayDateValue(rangeFromDateInput.value),
        to_date: data.to_date || toDisplayDateValue(rangeToDateInput.value),
        items: data.items,
      }),
    });

    const text = await response.text();
    let result;
    try {
      result = JSON.parse(text);
    } catch (_error) {
      result = { message: text };
    }

    if (!response.ok || result.status === "error") {
      throw new Error(result.message || `HTTP ${response.status}`);
    }

    renderOutput({
      status: "ok",
      message: result.message || "Da day du lieu len Google Sheet thanh cong.",
      rows_written: result.rows_written,
      rows_updated: result.rows_updated,
      rows_skipped: result.rows_skipped,
    });
  } catch (error) {
    renderOutput({ error: `Khong the day len Sheet: ${error.message || String(error)}` });
  } finally {
    pushToSheetButton.disabled = false;
    pushToSheetButton.textContent = "Day len Google Sheet";
  }
}

function onFieldChange() {
  saveState();
}

document.addEventListener("DOMContentLoaded", async () => {
  renderOutput(DEFAULT_OUTPUT_TEXT);
  await ensureAutomatedStep1And2();
  await refreshFromStorage();
  await refreshNetworkButtons();
});

refreshTokenButton.addEventListener("click", refreshFromStorage);
loadRoutesButton.addEventListener("click", loadRoutesFromCapture);
runTripRangeSummaryButton.addEventListener("click", runDirectTripExtraction);

// Smart push to sheet - try captured data first, then fallback to JSON
pushToSheetButton.addEventListener("click", async () => {
  // Check if there's captured data
  const snapshot = await new Promise((resolve) => {
    chrome.storage.local.get(["latestTripCapture"], (items) => {
      resolve(items.latestTripCapture || null);
    });
  });

  // If there's captured data with items, use the new function
  if (snapshot && snapshot.items && snapshot.items.length > 0) {
    await pushCapturedTripsToSheet();
  } else if (lastJsonText && lastJsonText !== DEFAULT_OUTPUT_TEXT) {
    // Otherwise use existing JSON data
    await pushToSheet();
  } else {
    renderOutput({
      error: "Khong co du lieu de day len Sheet.",
      hint: "Hay thuc hien 'Trich xuat JSON tu du lieu da bat' hoac dam bao co captured trips.",
    });
  }
});

routeSelect.addEventListener("change", onFieldChange);
rangeFromDateInput.addEventListener("change", onFieldChange);
rangeToDateInput.addEventListener("change", onFieldChange);
sheetsWebAppUrlInput.addEventListener("change", onFieldChange);

copyJsonButton.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(lastJsonText || output.textContent || "");
    copyJsonButton.textContent = "Da copy";
    setTimeout(() => {
      copyJsonButton.textContent = "Copy JSON";
    }, 1200);
  } catch (error) {
    renderOutput({ error: error.message || String(error) });
  }
});

toggleNetworkCaptureButton.addEventListener("click", async () => {
  const state = await getNetworkState();
  const next = !state.enabled;
  setNetworkCaptureEnabled(next);
  await new Promise((resolve) => setTimeout(resolve, 120));
  await refreshNetworkButtons();
  renderOutput({
    status: "ok",
    message: next ? "Da bat doc toan bo network tren vexere." : "Da tat doc network.",
    network_capture_enabled: next,
    logs_count: state.logs.length,
  });
});

showNetworkLogsButton.addEventListener("click", async () => {
  const state = await getNetworkState();
  renderOutput({
    network_capture_enabled: state.enabled,
    count: state.logs.length,
    logs: state.logs,
  });
});

copyNetworkLogsButton.addEventListener("click", async () => {
  const state = await getNetworkState();
  const text = JSON.stringify({
    network_capture_enabled: state.enabled,
    count: state.logs.length,
    logs: state.logs,
  }, null, 2);
  try {
    await navigator.clipboard.writeText(text);
    copyNetworkLogsButton.textContent = "Da copy";
    setTimeout(() => {
      copyNetworkLogsButton.textContent = "Copy network";
    }, 1200);
  } catch (error) {
    renderOutput({ error: error.message || String(error) });
  }
});

clearNetworkLogsButton.addEventListener("click", async () => {
  clearNetworkLogs();
  await new Promise((resolve) => setTimeout(resolve, 120));
  const state = await getNetworkState();
  renderOutput({ status: "ok", message: "Da xoa log network.", count: state.logs.length });
});

clearTripCaptureButton.addEventListener("click", async () => {
  clearTripCapture();
  await new Promise((resolve) => setTimeout(resolve, 120));
  await refreshFromStorage();
  renderOutput({ status: "ok", message: "Da xoa snapshot get_trips." });
});
