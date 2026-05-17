const TARGET_URLS = [
  "https://*.vexere.com/*",
  "https://vexere.com/*"
];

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

function mergeHeadersPreferPrimary(primaryHeaders, fallbackHeaders) {
  const merged = { ...(fallbackHeaders || {}) };

  for (const [key, value] of Object.entries(primaryHeaders || {})) {
    merged[key] = value;
  }

  return merged;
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

chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get(["authToken", "backendUrl", "tripApiContext"], (items) => {
    chrome.storage.local.set({
      backendUrl: items.backendUrl || "https://employeesactivities-production.up.railway.app",
      authToken: items.authToken || "",
      tripApiContext: items.tripApiContext || null,
    });
  });
});

chrome.runtime.onMessage.addListener((message) => {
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
