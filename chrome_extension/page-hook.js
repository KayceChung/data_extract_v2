(() => {
  const TRIP_API_PATH = "/api/v1/trip/get_trips";

  function headersToObject(headers) {
    if (!headers) {
      return {};
    }

    if (headers instanceof Headers) {
      const out = {};
      headers.forEach((value, key) => {
        out[key] = value;
      });
      return out;
    }

    if (Array.isArray(headers)) {
      const out = {};
      for (const pair of headers) {
        if (!Array.isArray(pair) || pair.length < 2) {
          continue;
        }
        out[String(pair[0])] = String(pair[1]);
      }
      return out;
    }

    if (typeof headers === "object") {
      return { ...headers };
    }

    return {};
  }

  function shouldCapture(url, headers) {
    if (typeof url !== "string" || !url) {
      return false;
    }

    const headerMap = headers && typeof headers === "object" ? headers : {};
    const hasAuthorization = Boolean(headerMap.Authorization || headerMap.authorization);
    return url.includes(TRIP_API_PATH) || hasAuthorization;
  }

  function emit(url, headers) {
    let resolvedUrl = url;
    try {
      resolvedUrl = new URL(url, window.location.origin).href;
    } catch (_error) {
      resolvedUrl = url;
    }

    window.postMessage(
      {
        type: "VEXERE_TRIP_CAPTURE",
        payload: {
          url: resolvedUrl,
          headers: headers || {},
          updatedAt: new Date().toISOString(),
          source: "page-hook",
        },
      },
      "*"
    );
  }

  function emitTripResponse(url, statusCode, responseData) {
    let resolvedUrl = url;
    try {
      resolvedUrl = new URL(url, window.location.origin).href;
    } catch (_error) {
      resolvedUrl = url;
    }

    window.postMessage(
      {
        type: "VEXERE_TRIP_RESPONSE",
        payload: {
          url: resolvedUrl,
          statusCode: Number.isFinite(Number(statusCode)) ? Number(statusCode) : null,
          responseData,
          updatedAt: new Date().toISOString(),
          source: "page-hook",
        },
      },
      "*"
    );
  }

  function safeParseJson(text) {
    if (typeof text !== "string") {
      return null;
    }
    const raw = text.trim();
    if (!raw) {
      return null;
    }
    try {
      return JSON.parse(raw);
    } catch (_error) {
      return null;
    }
  }

  function isTripUrl(url) {
    return typeof url === "string" && url.includes(TRIP_API_PATH);
  }

  const originalFetch = window.fetch;
  window.fetch = function patchedFetch(input, init) {
    const url = typeof input === "string" ? input : input?.url;

    try {
      const headers = {
        ...headersToObject(input?.headers),
        ...headersToObject(init?.headers),
      };

      if (shouldCapture(url, headers)) {
        emit(url, headers);
      }
    } catch (_error) {
      // Ignore hook errors.
    }

    return originalFetch.apply(this, arguments).then((response) => {
      try {
        if (isTripUrl(url)) {
          response
            .clone()
            .text()
            .then((bodyText) => {
              const parsed = safeParseJson(bodyText);
              if (parsed) {
                emitTripResponse(url, response.status, parsed);
              }
            })
            .catch(() => {
              // Ignore body parse errors.
            });
        }
      } catch (_error) {
        // Ignore hook errors.
      }

      return response;
    });
  };

  const originalOpen = XMLHttpRequest.prototype.open;
  const originalSetRequestHeader = XMLHttpRequest.prototype.setRequestHeader;
  const originalSend = XMLHttpRequest.prototype.send;

  XMLHttpRequest.prototype.open = function patchedOpen(method, url) {
    this.__vexereUrl = typeof url === "string" ? url : "";
    this.__vexereHeaders = this.__vexereHeaders || {};
    return originalOpen.apply(this, arguments);
  };

  XMLHttpRequest.prototype.setRequestHeader = function patchedSetRequestHeader(name, value) {
    this.__vexereHeaders = this.__vexereHeaders || {};
    this.__vexereHeaders[name] = value;
    return originalSetRequestHeader.apply(this, arguments);
  };

  XMLHttpRequest.prototype.send = function patchedSend() {
    try {
      const url = this.__vexereUrl || "";
      const headers = this.__vexereHeaders || {};
      if (shouldCapture(url, headers)) {
        emit(url, headers);
      }

      if (isTripUrl(url)) {
        this.addEventListener("loadend", () => {
          try {
            const parsed = safeParseJson(this.responseText);
            if (parsed) {
              emitTripResponse(url, this.status, parsed);
            }
          } catch (_error) {
            // Ignore response parse errors.
          }
        });
      }
    } catch (_error) {
      // Ignore hook errors.
    }

    return originalSend.apply(this, arguments);
  };
})();
