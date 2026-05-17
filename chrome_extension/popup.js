const DEFAULT_BACKEND_URL = "https://employeesactivities-production.up.railway.app";
const DEFAULT_SHEETS_WEB_APP_URL = "https://script.google.com/macros/s/AKfycbyL6ciqQOtp1cbcbLVnYd_WMvZg4pwUXQzUQg-1mtO9ny91iIMA4mJA9nGO02XCI5BSzA/exec";
const DEFAULT_OUTPUT_TEXT = "Chua co du lieu.";
const ROUTE_ALL_VALUE = "__all__";
const TRIP_RANGE_PAGE_SIZE = 500;
const SHEETS_PUSH_CHUNK_SIZE = 120;
const SHEETS_PUSH_TIMEOUT_MS = 180000;


const backendUrlInput = document.getElementById("backendUrl");
const apiKeyInput = document.getElementById("apiKey");
const authTokenInput = document.getElementById("authToken");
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
const batchProgress = document.getElementById("batchProgress");
const progressTitle = document.getElementById("progressTitle");
const progressStats = document.getElementById("progressStats");
const tripApiContextsSelect = document.getElementById("tripApiContextsSelect");

let lastJsonText = "";
let routeCatalog = [];

function setBatchProgressVisible(visible) {
  if (!batchProgress) {
    return;
  }

  if (visible) {
    batchProgress.classList.remove("hidden");
  } else {
    batchProgress.classList.add("hidden");
  }
}

function updateBatchProgress(title, stats) {
  if (progressTitle) {
    progressTitle.textContent = title;
  }
  if (progressStats) {
    progressStats.textContent = stats;
  }
}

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

function renderOutput(value) {
  lastJsonText = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  output.textContent = lastJsonText;
}

function saveState() {
  chrome.storage.local.set({
    backendUrl: backendUrlInput.value.trim() || DEFAULT_BACKEND_URL,
    apiKey: apiKeyInput.value.trim(),
    authTokenManual: authTokenInput.value.trim(),
    routeSelectionValue: routeSelect.value || ROUTE_ALL_VALUE,
    rangeFromDate: toDisplayDateValue(rangeFromDateInput.value.trim()),
    rangeToDate: toDisplayDateValue(rangeToDateInput.value.trim()),
    sheetsWebAppUrl: sheetsWebAppUrlInput.value.trim(),
  });
}

function getCapturedTripContexts() {
  return new Promise((resolve) => {
    chrome.storage.local.get(["tripApiContexts", "tripApiContext"], (items) => {
      const list = Array.isArray(items.tripApiContexts) ? items.tripApiContexts : [];
      const legacy = items.tripApiContext ? [items.tripApiContext] : [];
      resolve([...list, ...legacy]);
    });
  });
}

function normalizeTripContext(raw) {
  if (!raw) {
    return null;
  }

  if (typeof raw === "string") {
    const url = raw.trim();
    return url ? { url, headers: {} } : null;
  }

  if (typeof raw !== "object") {
    return null;
  }

  const candidateUrl = raw.url || raw.context_url || raw.contextUrl || "";
  const url = String(candidateUrl || "").trim();
  if (!url) {
    return null;
  }

  const headers = raw.headers && typeof raw.headers === "object" ? raw.headers : {};
  return {
    ...raw,
    url,
    headers,
  };
}

function getSelectedContextIndexes(totalCount) {
  const selected = Array.from(tripApiContextsSelect?.selectedOptions || [])
    .map((opt) => Number(opt.value))
    .filter((idx) => Number.isInteger(idx) && idx >= 0 && idx < totalCount);

  // Neu chua chon context nao, mac dinh lay tat ca de gom du 2 chieu.
  if (selected.length === 0) {
    return Array.from({ length: totalCount }, (_, idx) => idx);
  }

  return selected;
}

function parseAreaName(areaInfo) {
  if (areaInfo === null || areaInfo === undefined) {
    return null;
  }

  const text = String(areaInfo).trim();
  if (!text) {
    return null;
  }

  const parts = text.split("|");
  if (parts.length >= 4) {
    return parts[3].trim() || null;
  }

  return text;
}

function firstStringByKeys(obj, keys) {
  if (!obj || typeof obj !== "object") {
    return null;
  }

  for (const key of keys) {
    if (obj[key] !== undefined && obj[key] !== null) {
      const text = String(obj[key]).trim();
      if (text) {
        return text;
      }
    }
  }

  return null;
}

function extractRoutePair(routeItem) {
  const fromIdRaw = routeItem.from_id ?? routeItem.fromId ?? routeItem.origin_id ?? routeItem.originId;
  const toIdRaw = routeItem.to_id ?? routeItem.toId ?? routeItem.destination_id ?? routeItem.destinationId;
  const routeIdRaw = routeItem.route_id ?? routeItem.routeId ?? routeItem.id;
  const fromId = Number.isFinite(Number(fromIdRaw)) ? Number(fromIdRaw) : null;
  const toId = Number.isFinite(Number(toIdRaw)) ? Number(toIdRaw) : null;
  const routeId = Number.isFinite(Number(routeIdRaw)) ? Number(routeIdRaw) : null;

  const fromText = firstStringByKeys(routeItem, [
    "from_name",
    "from",
    "origin_name",
    "departure_name",
    "start_point",
    "from_area_name",
    "fromAreaName",
  ]);
  const toText = firstStringByKeys(routeItem, [
    "to_name",
    "to",
    "destination_name",
    "arrival_name",
    "end_point",
    "to_area_name",
    "toAreaName",
  ]);
  let routeName = firstStringByKeys(routeItem, ["name", "route_name", "route", "line_name"]);

  if (!routeName && fromText && toText) {
    routeName = `${fromText} - ${toText}`;
  }

  let inferredFrom = fromText;
  let inferredTo = toText;
  if ((!inferredFrom || !inferredTo) && routeName) {
    const parts = routeName.split(/\s*-\s*|\s*->\s*|\s*=>\s*/);
    if (parts.length >= 2) {
      if (!inferredFrom) {
        inferredFrom = parts[0].trim() || null;
      }
      if (!inferredTo) {
        inferredTo = parts[1].trim() || null;
      }
    }
  }

  return {
    fromText: inferredFrom,
    toText: inferredTo,
    routeName,
    fromId,
    toId,
    routeId,
  };
}

function deepFindArray(payload) {
  if (Array.isArray(payload)) {
    return payload;
  }

  if (!payload || typeof payload !== "object") {
    return [];
  }

  const commonCandidates = [payload.items, payload.routes, payload.data, payload.result];
  for (const candidate of commonCandidates) {
    if (Array.isArray(candidate)) {
      return candidate;
    }
  }

  for (const value of Object.values(payload)) {
    const found = deepFindArray(value);
    if (Array.isArray(found) && found.length > 0) {
      return found;
    }
  }

  return [];
}

function normalizeTripRows(responseData) {
  const candidates = [responseData?.data?.data?.data, responseData?.data?.data, responseData?.data];

  for (const candidate of candidates) {
    if (!Array.isArray(candidate)) {
      continue;
    }

    if (candidate.length === 0) {
      return [];
    }

    if (Array.isArray(candidate[0])) {
      return candidate;
    }
  }

  return [];
}

function buildRouteOptionValue(route) {
  return JSON.stringify({
    fromText: route.fromText || "",
    toText: route.toText || "",
    routeName: route.routeName || "",
    fromId: Number.isFinite(Number(route.fromId)) ? Number(route.fromId) : null,
    toId: Number.isFinite(Number(route.toId)) ? Number(route.toId) : null,
    routeId: Number.isFinite(Number(route.routeId)) ? Number(route.routeId) : null,
  });
}

function parseRouteOptionValue(value) {
  if (!value || value === ROUTE_ALL_VALUE) {
    return null;
  }

  try {
    const parsed = JSON.parse(value);
    return {
      fromText: typeof parsed.fromText === "string" ? parsed.fromText : "",
      toText: typeof parsed.toText === "string" ? parsed.toText : "",
      routeName: typeof parsed.routeName === "string" ? parsed.routeName : "",
      fromId: Number.isFinite(Number(parsed.fromId)) ? Number(parsed.fromId) : null,
      toId: Number.isFinite(Number(parsed.toId)) ? Number(parsed.toId) : null,
      routeId: Number.isFinite(Number(parsed.routeId)) ? Number(parsed.routeId) : null,
    };
  } catch (_error) {
    return null;
  }
}

function buildRouteCatalog(routeItems) {
  const seen = new Set();
  const routes = [];

  for (const routeItem of routeItems) {
    if (!routeItem || typeof routeItem !== "object") {
      continue;
    }

    const pair = extractRoutePair(routeItem);
    const label = pair.routeName || [pair.fromText, pair.toText].filter(Boolean).join(" - ");
    if (!label) {
      continue;
    }

    const value = buildRouteOptionValue(pair);
    if (seen.has(value)) {
      continue;
    }
    seen.add(value);

    routes.push({
      ...pair,
      label,
      value,
    });
  }

  routes.sort((left, right) => left.label.localeCompare(right.label, "vi"));
  return routes;
}

function populateRouteSelect(selectedValue) {
  const currentValue = selectedValue || routeSelect.value || ROUTE_ALL_VALUE;
  routeSelect.textContent = "";

  const allOption = document.createElement("option");
  allOption.value = ROUTE_ALL_VALUE;
  allOption.textContent = "Tat ca tuyen";
  routeSelect.appendChild(allOption);

  if (routeCatalog.length === 0) {
    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Chua tai danh sach tuyen";
    placeholder.disabled = true;
    placeholder.selected = true;
    routeSelect.appendChild(placeholder);
    routeSelect.disabled = true;
    return;
  }

  routeSelect.disabled = false;
  for (const route of routeCatalog) {
    const option = document.createElement("option");
    option.value = route.value;
    option.textContent = route.label;
    routeSelect.appendChild(option);
  }

  const availableValues = new Set([ROUTE_ALL_VALUE, ...routeCatalog.map((route) => route.value)]);
  routeSelect.value = availableValues.has(currentValue) ? currentValue : ROUTE_ALL_VALUE;
}

function getSelectedRoutePayload() {
  const selectedValue = routeSelect.value;
  if (!selectedValue || selectedValue === ROUTE_ALL_VALUE) {
    return {
      route_from: "all",
      route_to: "all",
      route_from_id: null,
      route_to_id: null,
      route_id: null,
      route_label: "Tat ca tuyen",
    };
  }

  const route = parseRouteOptionValue(selectedValue);
  if (!route) {
    return null;
  }

  return {
    route_from: route.fromText || "all",
    route_to: route.toText || "all",
    route_from_id: route.fromId,
    route_to_id: route.toId,
    route_id: route.routeId,
    route_label: route.routeName || [route.fromText, route.toText].filter(Boolean).join(" - ") || "Tuyen da chon",
  };
}

function refreshTokenFromStorage() {
  chrome.storage.local.get(
    [
      "authToken",
      "authTokenUpdatedAt",
      "authTokenSourceUrl",
      "authTokenManual",
      "backendUrl",
      "apiKey",
      "routeSelectionValue",
      "rangeFromDate",
      "rangeToDate",
      "tripApiContexts",
      "lastRoutesRaw",
      "sheetsWebAppUrl",
    ],
    (items) => {
      backendUrlInput.value = items.backendUrl || DEFAULT_BACKEND_URL;
      apiKeyInput.value = items.apiKey || "";
      const resolvedToken = items.authTokenManual || items.authToken || "";
      authTokenInput.value = resolvedToken;
      rangeFromDateInput.value = toDateInputValue(items.rangeFromDate) || getTodayValue();
      rangeToDateInput.value = toDateInputValue(items.rangeToDate) || getTodayValue();
      sheetsWebAppUrlInput.value = items.sheetsWebAppUrl || DEFAULT_SHEETS_WEB_APP_URL;
      const tokenPart = resolvedToken
        ? `Token da bat luc ${items.authTokenUpdatedAt || "khong ro"}`
        : "Chua co Authorization";
      // Hiển thị thông tin các context đã bắt được
      let tripApiContexts = Array.isArray(items.tripApiContexts) ? items.tripApiContexts : [];
      let contextInfo = tripApiContexts.map((ctx, idx) => `${idx + 1}: ${ctx.url.split("?")[0]} ... ${ctx.updatedAt}`).join(" | ");
      tokenMeta.textContent = `${tokenPart}; get_trips: ${contextInfo || "chua bat request get_trips"}`;
      // Render dropdown
      if (tripApiContextsSelect) {
        tripApiContextsSelect.innerHTML = "";
        tripApiContexts.forEach((ctx, idx) => {
          const opt = document.createElement("option");
          opt.value = idx;
          opt.textContent = `${idx + 1}: ${ctx.url.split("?")[0]} ... ${ctx.updatedAt}`;
          opt.selected = true;
          tripApiContextsSelect.appendChild(opt);
        });
      }
    }
  );
}

async function loadRoutesFromBackend() {
  const backendUrl = backendUrlInput.value.trim() || DEFAULT_BACKEND_URL;
  const tripApiContexts = (await getCapturedTripContexts()).map(normalizeTripContext).filter(Boolean);
  // Lấy context được chọn (hoặc context đầu tiên)
  const selectedIdxs = getSelectedContextIndexes(tripApiContexts.length);
  const context = tripApiContexts[selectedIdxs[0]] || null;
  const contextToken = context?.headers?.Authorization || context?.headers?.authorization || "";
  const authToken = authTokenInput.value.trim() || contextToken;

  if (!authToken) {
    renderOutput({
      error: "Chua co Authorization.",
      hint: "Mo trang nha xe va bam Refresh de lay token truoc khi tai danh sach tuyen.",
    });
    return;
  }

  loadRoutesButton.disabled = true;
  loadRoutesButton.textContent = "Dang tai danh sach tuyen...";

  try {
    const response = await fetch(`${backendUrl.replace(/\/$/,"")}/routes-raw`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(apiKeyInput.value.trim() ? { "X-API-Key": apiKeyInput.value.trim() } : {}),
      },
      body: JSON.stringify({
        auth_token: authToken,
        context_url: context?.url || null,
        headers: {
          ...(context?.headers || {}),
          Authorization: authToken,
        },
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      const detail = data?.detail;
      if (typeof detail === "string") {
        throw new Error(detail);
      }

      if (detail && typeof detail === "object") {
        throw new Error(detail.message || `HTTP ${response.status}`);
      }

      throw new Error(`HTTP ${response.status}`);
    }

    const routeItems = deepFindArray(data?.data);
    routeCatalog = buildRouteCatalog(routeItems);

    if (routeCatalog.length === 0) {
      throw new Error("Khong tim thay du lieu tuyen. Vui long tai lai trang nha xe de cap nhat context.");
    }

    const savedSelection = await new Promise((resolve) => {
      chrome.storage.local.get(["routeSelectionValue"], (items) => {
        resolve(items.routeSelectionValue || ROUTE_ALL_VALUE);
      });
    });
    populateRouteSelect(savedSelection);

    saveState();
    renderOutput({
      message: "Da tai danh sach tuyen thanh cong.",
      route_count: routeCatalog.length,
      data,
    });
    chrome.storage.local.set({ lastRoutesRaw: data });
  } catch (error) {
    renderOutput({ error: error.message || String(error) });
  } finally {
    loadRoutesButton.disabled = false;
    loadRoutesButton.textContent = "Tai danh sach tuyen";
  }
}

async function runTripRangeSummary() {
  const backendUrl = backendUrlInput.value.trim() || DEFAULT_BACKEND_URL;
  const sheetsUrl = sheetsWebAppUrlInput.value.trim();
  const tripApiContexts = (await getCapturedTripContexts()).map(normalizeTripContext).filter(Boolean);
  const selectedIdxs = getSelectedContextIndexes(tripApiContexts.length);
  const selectedContexts = selectedIdxs.map(idx => tripApiContexts[idx]).filter(Boolean);
  const primaryContext = selectedContexts[0] || null;
  const contextToken = primaryContext?.headers?.Authorization || primaryContext?.headers?.authorization || "";
  const authToken = authTokenInput.value.trim() || contextToken;
  const fromDate = rangeFromDateInput.value.trim();
  const toDate = rangeToDateInput.value.trim();
  const selectedRoute = getSelectedRoutePayload();

  if (!fromDate || !toDate) {
    renderOutput({ error: "Vui long chon tu ngay va den ngay." });
    return;
  }

  if (!selectedRoute) {
    renderOutput({ error: "Vui long chon tuyen xe sau khi tai danh sach tuyen." });
    return;
  }

  if (!sheetsUrl) {
    renderOutput({ error: "Chua co Google Sheets Web App URL. Vui long nhap URL Apps Script." });
    return;
  }

  if (selectedContexts.length === 0) {
    renderOutput({
      error: "Chua bat duoc request get_trips tu trang nha xe.",
      hint: "Mo nhaxe.vexere.com, tai lai trang danh sach chuyen va bam Refresh truoc khi Lay JSON.",
    });
    return;
  }

  runTripRangeSummaryButton.disabled = true;
  pushToSheetButton.disabled = true;
  runTripRangeSummaryButton.textContent = "Dang xu ly dot 1...";
  setBatchProgressVisible(true);
  updateBatchProgress("Dang khoi dong...", "Dot 0 | Lay 0 | Ghi 0 | Cap nhat 0 | Bo qua 0");

  try {
    let offset = 0;
    let batchIndex = 0;
    let totalItems = 0;
    let totalRowsWritten = 0;
    let totalRowsUpdated = 0;
    let totalRowsSkipped = 0;

    // Gửi lên backend mảng context_url
    while (true) {
      batchIndex += 1;
      runTripRangeSummaryButton.textContent = `Dang xu ly dot ${batchIndex}...`;
      updateBatchProgress(
        `Dang lay dot ${batchIndex}`,
        `Dot ${batchIndex} | Lay ${totalItems} | Ghi ${totalRowsWritten} | Cap nhat ${totalRowsUpdated} | Bo qua ${totalRowsSkipped}`
      );

      const response = await fetch(`${backendUrl.replace(/\/$/,"")}/trip-summary-range`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(apiKeyInput.value.trim() ? { "X-API-Key": apiKeyInput.value.trim() } : {}),
        },
        body: JSON.stringify({
          from_date: fromDate,
          to_date: toDate,
          route_from: selectedRoute.route_from,
          route_to: selectedRoute.route_to,
          route_from_id: selectedRoute.route_from_id,
          route_to_id: selectedRoute.route_to_id,
          route_id: selectedRoute.route_id,
          offset,
          limit: TRIP_RANGE_PAGE_SIZE,
          auth_token: authToken || null,
          // Backward compatibility: backend cu chi doc context_url + headers (singular)
          context_url: primaryContext?.url || null,
          headers: {
            ...(primaryContext?.headers || {}),
            ...(authToken ? { Authorization: authToken } : {}),
          },
          // Backend moi se doc danh sach context cho nhieu chieu
          context_urls: selectedContexts.map(ctx => ctx.url),
          headers_list: selectedContexts.map(ctx => ctx.headers),
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `HTTP ${response.status}`);
      }

      const items = Array.isArray(data.items) ? data.items : [];
      if (items.length === 0) {
        if (totalItems === 0) {
          updateBatchProgress("Da hoan tat", "Khong co du lieu phu hop voi bo loc hien tai.");
          renderOutput({
            status: "ok",
            message: "Khong co du lieu phu hop de day len Sheet.",
            route_label: selectedRoute.route_label,
            from_date: fromDate,
            to_date: toDate,
            debug: data.debug || null,
            context_url_sent: primaryContext?.url || null,
          });
          chrome.storage.local.set({ lastTripRangeSummary: data });
        }
        break;
      }

      const controller = new AbortController();
      const timeoutId = setTimeout(() => {
        controller.abort();
      }, SHEETS_PUSH_TIMEOUT_MS);

      let sheetResponse;
      try {
        updateBatchProgress(
          `Dang day dot ${batchIndex}`,
          `Dot ${batchIndex} | Lay ${totalItems + items.length} | Ghi ${totalRowsWritten} | Cap nhat ${totalRowsUpdated} | Bo qua ${totalRowsSkipped}`
        );
        sheetResponse = await fetch(sheetsUrl, {
          method: "POST",
          headers: { "Content-Type": "text/plain" },
          body: JSON.stringify({
            from_date: data.from_date,
            to_date: data.to_date,
            items,
            chunk_index: batchIndex,
            chunk_size: items.length,
          }),
          signal: controller.signal,
        });
      } finally {
        clearTimeout(timeoutId);
      }

      const sheetText = await sheetResponse.text();
      let sheetResult;
      try {
        sheetResult = JSON.parse(sheetText);
      } catch (_e) {
        sheetResult = { message: sheetText };
      }

      if (!sheetResponse.ok || sheetResult.status === "error") {
        throw new Error(`Dot ${batchIndex}: ${sheetResult.message || `HTTP ${sheetResponse.status}`}`);
      }

      totalItems += items.length;
      totalRowsWritten += Number(sheetResult.rows_written || 0);
      totalRowsUpdated += Number(sheetResult.rows_updated || 0);
      totalRowsSkipped += Number(sheetResult.rows_skipped || 0);

      updateBatchProgress(
        data.has_more ? `Da xong dot ${batchIndex}, tiep tuc...` : "Da hoan tat",
        `Dot ${batchIndex} | Lay ${totalItems} | Ghi ${totalRowsWritten} | Cap nhat ${totalRowsUpdated} | Bo qua ${totalRowsSkipped}`
      );

      renderOutput({
        status: "processing",
        message: `Da xu ly dot ${batchIndex}`,
        batch_items: items.length,
        extracted_total: totalItems,
        rows_written_total: totalRowsWritten,
        rows_updated_total: totalRowsUpdated,
        rows_skipped_total: totalRowsSkipped,
        has_more: Boolean(data.has_more),
      });

      chrome.storage.local.set({
        lastTripRangeSummary: {
          ...data,
          processed_batch: batchIndex,
          extracted_total: totalItems,
          rows_written_total: totalRowsWritten,
          rows_updated_total: totalRowsUpdated,
          rows_skipped_total: totalRowsSkipped,
        },
      });

      offset = Number.isFinite(Number(data.next_offset))
        ? Number(data.next_offset)
        : offset + items.length;

      if (!data.has_more) {
        renderOutput({
          success: true,
          message: `Da lay JSON theo dot ${TRIP_RANGE_PAGE_SIZE} va day len Sheet xong.`,
          route_label: selectedRoute.route_label,
          from_date: data.from_date || fromDate,
          to_date: data.to_date || toDate,
          batches: batchIndex,
          extracted_total: totalItems,
          rows_written: totalRowsWritten,
          rows_updated: totalRowsUpdated,
          rows_skipped: totalRowsSkipped,
        });
        break;
      }
    }
  } catch (error) {
    updateBatchProgress("Co loi", `Xu ly bi dung: ${error.message || String(error)}`);
    renderOutput({ error: error.message || String(error) });
  } finally {
    runTripRangeSummaryButton.disabled = false;
    pushToSheetButton.disabled = false;
    runTripRangeSummaryButton.textContent = "Lay toan bo chuyen xe theo JSON";
  }
}

async function pushToSheet() {
  const sheetsUrl = sheetsWebAppUrlInput.value.trim();
  if (!sheetsUrl) {
    renderOutput({ error: "Chua co Google Sheets Web App URL. Vui long nhap URL Apps Script." });
    return;
  }

  let data;
  try {
    data = JSON.parse(lastJsonText);
  } catch (_e) {
    renderOutput({ error: "Chua co du lieu JSON hop le de day len Sheet. Hay lay du lieu truoc." });
    return;
  }

  if (!data || !Array.isArray(data.items) || data.items.length === 0) {
    renderOutput({ error: "Du lieu trong hoac khong co items. Hay lay du lieu truoc." });
    return;
  }

  const items = data.items;
  const chunks = [];
  for (let index = 0; index < items.length; index += SHEETS_PUSH_CHUNK_SIZE) {
    chunks.push(items.slice(index, index + SHEETS_PUSH_CHUNK_SIZE));
  }

  pushToSheetButton.disabled = true;
  pushToSheetButton.textContent = `Dang day 1/${chunks.length}...`;

  try {
    let totalRowsWritten = 0;
    let totalRowsUpdated = 0;
    let totalRowsSkipped = 0;

    for (let chunkIndex = 0; chunkIndex < chunks.length; chunkIndex++) {
      const chunk = chunks[chunkIndex];
      pushToSheetButton.textContent = `Dang day ${chunkIndex + 1}/${chunks.length}...`;

      const controller = new AbortController();
      const timeoutId = setTimeout(() => {
        controller.abort();
      }, SHEETS_PUSH_TIMEOUT_MS);

      let response;
      try {
        response = await fetch(sheetsUrl, {
          method: "POST",
          headers: { "Content-Type": "text/plain" },
          body: JSON.stringify({
            from_date: data.from_date,
            to_date: data.to_date,
            items: chunk,
            chunk_index: chunkIndex + 1,
            chunk_total: chunks.length,
          }),
          signal: controller.signal,
        });
      } finally {
        clearTimeout(timeoutId);
      }

      const text = await response.text();
      let result;
      try {
        result = JSON.parse(text);
      } catch (_e) {
        result = { message: text };
      }

      if (!response.ok || result.status === "error") {
        throw new Error(`Chunk ${chunkIndex + 1}/${chunks.length}: ${result.message || `HTTP ${response.status}`}`);
      }

      totalRowsWritten += Number(result.rows_written || 0);
      totalRowsUpdated += Number(result.rows_updated || 0);
      totalRowsSkipped += Number(result.rows_skipped || 0);
    }

    renderOutput({
      success: true,
      message: `Da day du lieu len Google Sheet thanh cong (${chunks.length} dot).`,
      rows_written: totalRowsWritten,
      rows_updated: totalRowsUpdated,
      rows_skipped: totalRowsSkipped,
      items_total: items.length,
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

document.addEventListener("DOMContentLoaded", () => {
  refreshTokenFromStorage();
  renderOutput(DEFAULT_OUTPUT_TEXT);
});

backendUrlInput.addEventListener("change", onFieldChange);
apiKeyInput.addEventListener("change", onFieldChange);
authTokenInput.addEventListener("change", onFieldChange);
routeSelect.addEventListener("change", onFieldChange);
rangeFromDateInput.addEventListener("change", onFieldChange);
rangeToDateInput.addEventListener("change", onFieldChange);
sheetsWebAppUrlInput.addEventListener("change", onFieldChange);

refreshTokenButton.addEventListener("click", refreshTokenFromStorage);
loadRoutesButton.addEventListener("click", loadRoutesFromBackend);
runTripRangeSummaryButton.addEventListener("click", runTripRangeSummary);
pushToSheetButton.addEventListener("click", pushToSheet);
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
