const TARGET_URLS = [
  "https://*.vexere.com/*",
  "https://vexere.com/*"
];

const MAX_NETWORK_LOGS = 120;
const MAX_TRIP_CAPTURE_HISTORY = 10;
const MAX_CAPTURE_ITEMS_PER_DAY = 1200;
let networkCaptureEnabled = false;
const pendingNetworkRequests = new Map();

chrome.storage.local.get(["networkCaptureEnabled"], (items) => {
  networkCaptureEnabled = Boolean(items.networkCaptureEnabled);
  migrateStoredCaptureData();
});

const TRIP_API_PATH = "/api/v1/trip/get_trips";
const FORWARDED_HEADER_NAMES = new Set([
  "accept",
  "accept-language",
  "authorization",
  "content-type",
  "cookie",
  "device-id",
  "if-none-match",
  "origin-request-id",
  "origin-request-product",
  "priority",
  "productname",
  "x-data-mode",
  "x-requested-with",
  "x-signature",
]);

function toHeaderMap(requestHeaders) {
  const output = {};
  for (const header of requestHeaders || []) {
    if (!header || !header.name || !header.value) {
      continue;
    }
    const key = header.name.toLowerCase();
    if (!FORWARDED_HEADER_NAMES.has(key)) {
      continue;
    }
    output[header.name] = header.value;
  }
  return output;
}

function toAllHeaderMap(requestHeaders) {
  const output = {};
  for (const header of requestHeaders || []) {
    if (!header || !header.name || header.value == null) {
      continue;
    }
    output[String(header.name)] = String(header.value);
  }
  return output;
}

function sanitizeNetworkHeaders(headers) {
  if (!headers || typeof headers !== "object") {
    return {};
  }

  const allowList = new Set([
    "accept",
    "content-type",
    "x-data-mode",
    "x-requested-with",
    "origin-request-id",
    "origin-request-product",
    "productname",
  ]);

  const out = {};
  for (const [key, value] of Object.entries(headers)) {
    const lower = String(key || "").toLowerCase();
    if (!allowList.has(lower)) {
      continue;
    }

    const text = String(value == null ? "" : value).slice(0, 220);
    if (!text) {
      continue;
    }
    out[key] = text;
  }
  return out;
}

function trimUrl(url) {
  const text = String(url || "");
  return text.length > 360 ? `${text.slice(0, 360)}...` : text;
}

function shouldTrackNetwork(details) {
  const type = String(details?.type || "").toLowerCase();
  if (type === "xmlhttprequest" || type === "fetch") {
    return true;
  }

  const url = String(details?.url || "");
  return url.includes(TRIP_API_PATH);
}

function appendNetworkLog(logItem) {
  chrome.storage.local.get(["networkLogs"], (items) => {
    const logs = Array.isArray(items.networkLogs) ? items.networkLogs : [];
    logs.push(logItem);
    const sliced = logs.length > MAX_NETWORK_LOGS ? logs.slice(logs.length - MAX_NETWORK_LOGS) : logs;
    chrome.storage.local.set({ networkLogs: sliced });
  });
}

function trackNetworkRequest(details) {
  if (!networkCaptureEnabled) {
    return;
  }

  if (!shouldTrackNetwork(details)) {
    return;
  }

  pendingNetworkRequests.set(details.requestId, {
    requestId: details.requestId,
    url: details.url,
    method: details.method,
    type: details.type,
    tabId: details.tabId,
    initiator: details.initiator,
    startTime: details.timeStamp,
    requestHeaders: {},
  });
}

function attachNetworkHeaders(details) {
  if (!networkCaptureEnabled) {
    return;
  }

  const pending = pendingNetworkRequests.get(details.requestId);
  if (!pending) {
    return;
  }
  pending.requestHeaders = sanitizeNetworkHeaders(toAllHeaderMap(details.requestHeaders));
}

function completeNetworkRequest(details) {
  if (!networkCaptureEnabled) {
    return;
  }

  const pending = pendingNetworkRequests.get(details.requestId) || {
    requestId: details.requestId,
    url: details.url,
    method: "GET",
    type: details.type,
    tabId: details.tabId,
    initiator: details.initiator,
    startTime: details.timeStamp,
    requestHeaders: {},
  };
  pendingNetworkRequests.delete(details.requestId);

  appendNetworkLog({
    id: `${Date.now()}_${details.requestId}`,
    time: new Date().toISOString(),
    status: "completed",
    requestId: details.requestId,
    url: trimUrl(pending.url || details.url),
    method: pending.method || details.method || "GET",
    type: pending.type || details.type,
    tabId: pending.tabId,
    initiator: pending.initiator,
    statusCode: details.statusCode,
    ip: details.ip || null,
    fromCache: Boolean(details.fromCache),
    durationMs: typeof pending.startTime === "number" && typeof details.timeStamp === "number"
      ? Math.max(0, Math.round(details.timeStamp - pending.startTime))
      : null,
    requestHeaders: pending.requestHeaders || {},
  });
}

function failNetworkRequest(details) {
  if (!networkCaptureEnabled) {
    return;
  }

  const pending = pendingNetworkRequests.get(details.requestId) || {
    requestId: details.requestId,
    url: details.url,
    method: "GET",
    type: details.type,
    tabId: details.tabId,
    initiator: details.initiator,
    startTime: details.timeStamp,
    requestHeaders: {},
  };
  pendingNetworkRequests.delete(details.requestId);

  appendNetworkLog({
    id: `${Date.now()}_${details.requestId}`,
    time: new Date().toISOString(),
    status: "failed",
    requestId: details.requestId,
    url: trimUrl(pending.url || details.url),
    method: pending.method || details.method || "GET",
    type: pending.type || details.type,
    tabId: pending.tabId,
    initiator: pending.initiator,
    error: details.error || "unknown_error",
    durationMs: typeof pending.startTime === "number" && typeof details.timeStamp === "number"
      ? Math.max(0, Math.round(details.timeStamp - pending.startTime))
      : null,
    requestHeaders: pending.requestHeaders || {},
  });
}

function mergeHeadersPreferPrimary(primaryHeaders, fallbackHeaders) {
  const merged = { ...(fallbackHeaders || {}) };

  for (const [key, value] of Object.entries(primaryHeaders || {})) {
    merged[key] = value;
  }

  return merged;
}

function parseCaptureDateFromUrl(url) {
  const text = typeof url === "string" ? url.trim() : "";
  if (!text) {
    return null;
  }

  try {
    const parsed = new URL(text);
    const raw = (parsed.searchParams.get("date") || "").trim();
    if (/^\d{2}-\d{2}-\d{4}$/.test(raw)) {
      return `${raw.slice(0, 2)}/${raw.slice(3, 5)}/${raw.slice(6, 10)}`;
    }
    if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) {
      return `${raw.slice(8, 10)}/${raw.slice(5, 7)}/${raw.slice(0, 4)}`;
    }
    if (/^\d{2}\/\d{2}\/\d{4}$/.test(raw)) {
      return raw;
    }
  } catch (_error) {
    // Ignore URL parse errors.
  }

  return null;
}

function extractTripRowsFromPayload(payload) {
  if (!payload || typeof payload !== "object") {
    return [];
  }

  const candidates = [
    payload?.data?.data?.data,
    payload?.data?.data,
    payload?.data,
    payload?.result,
    payload,
  ];

  for (const candidate of candidates) {
    if (!Array.isArray(candidate)) {
      continue;
    }
    if (candidate.length === 0) {
      return [];
    }

    if (Array.isArray(candidate[0]) || (candidate[0] && typeof candidate[0] === "object")) {
      return candidate;
    }
  }

  return [];
}

function normalizeFieldName(value) {
  return String(value == null ? "" : value)
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

function buildFieldIndexMapFromUrl(url) {
  const map = {};
  try {
    const parsed = new URL(String(url || ""));
    const rawFields = String(parsed.searchParams.get("fields") || "").trim();
    if (!rawFields) {
      return map;
    }

    const fields = rawFields.split(",").map((field) => field.trim()).filter(Boolean);
    fields.forEach((field, index) => {
      const key = normalizeFieldName(field);
      if (!key) {
        return;
      }
      map[key] = index;
    });
  } catch (_error) {
    // Ignore URL parse error.
  }

  return map;
}

function getValueByFieldAliases(row, fieldIndexMap, aliases) {
  for (const alias of aliases) {
    const key = normalizeFieldName(alias);
    if (!(key in fieldIndexMap)) {
      continue;
    }
    const idx = fieldIndexMap[key];
    if (!Number.isInteger(idx) || idx < 0 || idx >= row.length) {
      continue;
    }
    return row[idx];
  }
  return null;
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

function normalizeTripRow(row, fieldIndexMap) {
  if (Array.isArray(row)) {
    const hasFieldMap = fieldIndexMap && Object.keys(fieldIndexMap).length > 0;
    if (hasFieldMap) {
      const tripIdRaw = getValueByFieldAliases(row, fieldIndexMap, ["Id"]);
      const routeNameRaw = getValueByFieldAliases(row, fieldIndexMap, ["Name", "RouteName"]);
      const departureTimeRaw = getValueByFieldAliases(row, fieldIndexMap, ["OfficialTime", "Time", "ArrivalTime"]);
      const teamInfoRaw = getValueByFieldAliases(row, fieldIndexMap, ["TeamInfo", "DefaultTeamInfo"]);
      const vehicleInfoRaw = getValueByFieldAliases(row, fieldIndexMap, ["VehicleInfo"]);
      const fromAreaRaw = getValueByFieldAliases(row, fieldIndexMap, ["FromArea"]);
      const toAreaRaw = getValueByFieldAliases(row, fieldIndexMap, ["ToArea"]);
      const noteRaw = getValueByFieldAliases(row, fieldIndexMap, ["Note", "ExtraNote"]);

      return {
        tripId: tripIdRaw != null ? String(tripIdRaw).trim() : "",
        routeName: routeNameRaw != null ? String(routeNameRaw).trim() : "",
        departureTime: departureTimeRaw != null ? String(departureTimeRaw).trim() : "",
        teamInfo: teamInfoRaw,
        vehicleInfo: vehicleInfoRaw,
        fromArea: fromAreaRaw,
        toArea: toAreaRaw,
        note: noteRaw != null ? String(noteRaw).trim() : "",
      };
    }

    // Legacy fallback for older captures using long field list ordering.
    if (row.length >= 15) {
      return {
        tripId: row[0] != null ? String(row[0]).trim() : "",
        routeName: row[1] != null ? String(row[1]).trim() : "",
        departureTime: row[8] != null ? String(row[8]).trim() : "",
        teamInfo: row[10],
        vehicleInfo: row[11],
        fromArea: row[12],
        toArea: row[13],
        note: row[14] != null ? String(row[14]).trim() : "",
      };
    }

    return {
      tripId: row[0] != null ? String(row[0]).trim() : "",
      routeName: "",
      departureTime: "",
      teamInfo: null,
      vehicleInfo: null,
      fromArea: null,
      toArea: null,
      note: "",
    };
  }

  if (row && typeof row === "object") {
    const tripId = row.Id ?? row.id ?? row.trip_id;
    return {
      tripId: tripId != null ? String(tripId).trim() : "",
      routeName:
        row.Name != null ? String(row.Name).trim()
        : row.name != null ? String(row.name).trim()
        : row.RouteName != null ? String(row.RouteName).trim()
        : "",
      departureTime:
        row.Time != null ? String(row.Time).trim()
        : row.departure_time != null ? String(row.departure_time).trim()
        : "",
      teamInfo: row.TeamInfo ?? row.team_info,
      vehicleInfo: row.VehicleInfo ?? row.vehicle_info,
      fromArea: row.FromArea ?? row.from_area,
      toArea: row.ToArea ?? row.to_area,
      note:
        row.Note != null ? String(row.Note).trim()
        : row.note != null ? String(row.note).trim()
        : row.ExtraNote != null ? String(row.ExtraNote).trim()
        : "",
    };
  }

  return null;
}

function buildItemsFromRowsWithUrl(rows, captureDate, captureUrl) {
  const fieldIndexMap = buildFieldIndexMapFromUrl(captureUrl);
  const items = [];
  const seen = new Set();

  for (const row of rows || []) {
    const normalized = normalizeTripRow(row, fieldIndexMap);
    if (!normalized || !normalized.tripId) {
      continue;
    }

    if (seen.has(normalized.tripId)) {
      continue;
    }
    seen.add(normalized.tripId);

    const tu = parseAreaName(normalized.fromArea);
    const den = parseAreaName(normalized.toArea);
    const routeName = normalized.routeName || [tu, den].filter(Boolean).join(" - ");
    const drivers = parseDriverNames(normalized.teamInfo);

    items.push({
      ngay: captureDate || "",
      trip_id: normalized.tripId,
      tuyen: routeName,
      tu,
      den,
      gio_xuat_ben: normalized.departureTime || "",
      tai_xe_1: drivers.driver1 || "",
      tai_xe_2: drivers.driver2 || "",
      bks: extractLicensePlate(normalized.vehicleInfo),
      note: normalized.note || "",
    });

    if (items.length >= MAX_CAPTURE_ITEMS_PER_DAY) {
      break;
    }
  }

  return items;
}

function migrateStoredCaptureData() {
  chrome.storage.local.get(["tripCaptureHistory", "latestTripCapture"], (items) => {
    const history = Array.isArray(items.tripCaptureHistory) ? items.tripCaptureHistory : [];
    let changed = false;

    const compacted = history.map((entry) => {
      if (!entry || typeof entry !== "object") {
        changed = true;
        return null;
      }

      const captureDate = entry.captureDate || null;
      let compactItems = Array.isArray(entry.items) ? entry.items : [];
      if (compactItems.length === 0 && Array.isArray(entry.rows)) {
        compactItems = buildItemsFromRowsWithUrl(entry.rows, captureDate, entry.url || "");
        changed = true;
      }
      if (entry.rows) {
        changed = true;
      }

      return {
        id: entry.id || `${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
        captureDate,
        url: trimUrl(entry.url || ""),
        rowCount: Number.isFinite(Number(entry.rowCount)) ? Number(entry.rowCount) : compactItems.length,
        statusCode: Number.isFinite(Number(entry.statusCode)) ? Number(entry.statusCode) : null,
        updatedAt: entry.updatedAt || new Date().toISOString(),
        source: entry.source || "migration",
        items: compactItems.slice(0, MAX_CAPTURE_ITEMS_PER_DAY),
      };
    }).filter(Boolean);

    const sliced = compacted.slice(-MAX_TRIP_CAPTURE_HISTORY);
    const latest = sliced.length > 0 ? sliced[sliced.length - 1] : null;
    if (changed) {
      chrome.storage.local.set({
        tripCaptureHistory: sliced,
        latestTripCapture: latest,
      });
    }
  });
}

function upsertTripCaptureHistory(snapshot) {
  chrome.storage.local.get(["tripCaptureHistory"], (items) => {
    const existing = Array.isArray(items.tripCaptureHistory) ? items.tripCaptureHistory : [];
    const next = existing.filter((entry) => {
      if (!entry || typeof entry !== "object") {
        return false;
      }
      if (!snapshot.captureDate || !entry.captureDate) {
        return true;
      }
      return entry.captureDate !== snapshot.captureDate;
    });

    next.push(snapshot);
    const sliced = next.length > MAX_TRIP_CAPTURE_HISTORY ? next.slice(next.length - MAX_TRIP_CAPTURE_HISTORY) : next;
    chrome.storage.local.set({
      latestTripCapture: snapshot,
      tripCaptureHistory: sliced,
    });
  });
}

function toAbsoluteTripUrl(url, fallbackUrl) {
  const raw = typeof url === "string" ? url.trim() : "";
  if (!raw) {
    return fallbackUrl || "";
  }

  if (/^https?:\/\//i.test(raw)) {
    return raw;
  }

  if (fallbackUrl && /^https?:\/\//i.test(fallbackUrl)) {
    return fallbackUrl;
  }

  return raw.startsWith("/") ? `https://nhaxe.vexere.com${raw}` : `https://nhaxe.vexere.com/${raw}`;
}

function storeAuthorization(details) {
  const headers = details.requestHeaders || [];
  const nowIso = new Date().toISOString();

  if (details.url && details.url.includes(TRIP_API_PATH)) {
    chrome.storage.local.set({
      tripApiContext: {
        url: details.url,
        headers: toHeaderMap(headers),
        updatedAt: nowIso,
      },
    });
  }

  const authHeader = headers.find((header) => header.name && header.name.toLowerCase() === "authorization");
  if (!authHeader || !authHeader.value) {
    return;
  }

  chrome.storage.local.set({
    authToken: authHeader.value,
    authTokenUpdatedAt: nowIso,
    authTokenSourceUrl: details.url,
  });
}

chrome.webRequest.onBeforeSendHeaders.addListener(
  storeAuthorization,
  { urls: TARGET_URLS, types: ["xmlhttprequest", "other"] },
  ["requestHeaders", "extraHeaders"]
);

chrome.webRequest.onBeforeRequest.addListener(
  trackNetworkRequest,
  { urls: TARGET_URLS },
  []
);

chrome.webRequest.onBeforeSendHeaders.addListener(
  attachNetworkHeaders,
  { urls: TARGET_URLS },
  ["requestHeaders", "extraHeaders"]
);

chrome.webRequest.onCompleted.addListener(
  completeNetworkRequest,
  { urls: TARGET_URLS },
  []
);

chrome.webRequest.onErrorOccurred.addListener(
  failNetworkRequest,
  { urls: TARGET_URLS },
  []
);

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get([
    "authToken",
    "backendUrl",
    "tripApiContext",
    "networkCaptureEnabled",
    "networkLogs",
    "latestTripCapture",
    "tripCaptureHistory",
  ], (items) => {
    networkCaptureEnabled = Boolean(items.networkCaptureEnabled);
    chrome.storage.local.set({
      backendUrl: items.backendUrl || "https://employeesactivities-production.up.railway.app",
      authToken: items.authToken || "",
      tripApiContext: items.tripApiContext || null,
      networkCaptureEnabled,
      networkLogs: Array.isArray(items.networkLogs) ? items.networkLogs : [],
      latestTripCapture: items.latestTripCapture || null,
      tripCaptureHistory: Array.isArray(items.tripCaptureHistory) ? items.tripCaptureHistory : [],
    });
  });
});

chrome.runtime.onMessage.addListener((message) => {
  if (message?.type === "NETWORK_CAPTURE_SET") {
    networkCaptureEnabled = Boolean(message.enabled);
    chrome.storage.local.set({ networkCaptureEnabled });
    return;
  }

  if (message?.type === "NETWORK_CAPTURE_CLEAR") {
    chrome.storage.local.set({ networkLogs: [] });
    return;
  }

  if (message?.type === "NETWORK_CAPTURE_GET") {
    // This type expects async response handled in popup via storage directly.
    return;
  }

  if (message?.type === "TRIP_CAPTURE_CLEAR") {
    chrome.storage.local.set({ latestTripCapture: null, tripCaptureHistory: [] });
    return;
  }

  if (message?.type === "VEXERE_TRIP_RESPONSE") {
    const payload = message.payload || {};
    const url = typeof payload.url === "string" ? payload.url : "";
    const responseData = payload.responseData;
    const rows = extractTripRowsFromPayload(responseData);
    if (!url || rows.length === 0) {
      return;
    }

    const updatedAt = typeof payload.updatedAt === "string" ? payload.updatedAt : new Date().toISOString();
    const captureDate = parseCaptureDateFromUrl(url);
    const itemsForSheet = buildItemsFromRowsWithUrl(rows, captureDate, url);
    const snapshot = {
      id: `${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
      captureDate,
      url: trimUrl(url),
      rowCount: rows.length,
      statusCode: Number.isFinite(Number(payload.statusCode)) ? Number(payload.statusCode) : null,
      updatedAt,
      source: payload.source || "page-hook",
      items: itemsForSheet,
    };
    upsertTripCaptureHistory(snapshot);
    return;
  }

  if (!message || message.type !== "VEXERE_TRIP_CAPTURE") {
    return;
  }

  const payload = message.payload || {};
  const url = typeof payload.url === "string" ? payload.url : "";
  const headers = payload.headers && typeof payload.headers === "object" ? payload.headers : {};
  const updatedAt = typeof payload.updatedAt === "string" ? payload.updatedAt : new Date().toISOString();

  if (!url) {
    return;
  }

  if (url.includes(TRIP_API_PATH)) {
    chrome.storage.local.get(["tripApiContext"], (items) => {
      const existing = items.tripApiContext || {};
      const existingHeaders = existing.headers && typeof existing.headers === "object" ? existing.headers : {};
      const mergedHeaders = mergeHeadersPreferPrimary(headers, existingHeaders);
      const absoluteUrl = toAbsoluteTripUrl(url, existing.url);

      chrome.storage.local.set({
        tripApiContext: {
          url: absoluteUrl,
          headers: mergedHeaders,
          updatedAt,
          source: payload.source || "page-hook",
        },
      }, () => {
        // Sau khi lưu tripApiContext, gửi headers về backend FastAPI
        const apiHeaders = {
          "Authorization": mergedHeaders["Authorization"] || mergedHeaders["authorization"] || "",
          "Cookie": mergedHeaders["Cookie"] || mergedHeaders["cookie"] || "",
          "Device-Id": mergedHeaders["Device-Id"] || mergedHeaders["device-id"] || "",
          "Origin-Request-Id": mergedHeaders["Origin-Request-Id"] || mergedHeaders["origin-request-id"] || "",
          "X-Signature": mergedHeaders["X-Signature"] || mergedHeaders["x-signature"] || "",
        };
        fetch("http://127.0.0.1:8001/update_env_vexere", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(apiHeaders),
        }).catch(() => {});
      });

      const authValue = headers.Authorization || headers.authorization || existingHeaders.Authorization || existingHeaders.authorization;
      if (authValue) {
        chrome.storage.local.set({
          authToken: authValue,
          authTokenUpdatedAt: updatedAt,
          authTokenSourceUrl: url,
        });
      }
    });
    return;
  }

  const authValue = headers.Authorization || headers.authorization;
  if (authValue) {
    chrome.storage.local.set({
      authToken: authValue,
      authTokenUpdatedAt: updatedAt,
      authTokenSourceUrl: url,
    });
  }
});
