(function injectPageHook() {
  try {
    if (!chrome?.runtime?.id) {
      return;
    }

    const script = document.createElement("script");
    script.src = chrome.runtime.getURL("page-hook.js");
    script.async = false;
    script.onload = () => {
      script.remove();
    };
    (document.head || document.documentElement).appendChild(script);
  } catch (_error) {
    // Ignore injection errors.
  }
})();

function safeRuntimeSendMessage(message) {
  try {
    if (!chrome?.runtime?.id) {
      return;
    }

    chrome.runtime.sendMessage(message, () => {
      // Avoid uncaught runtime errors when extension context changed.
      void chrome.runtime.lastError;
    });
  } catch (_error) {
    // Ignore sendMessage errors when extension is reloaded.
  }
}

window.addEventListener("message", (event) => {
  if (event.source !== window) {
    return;
  }

  const data = event.data;
  if (!data || data.type !== "VEXERE_TRIP_CAPTURE") {
    if (!data || data.type !== "VEXERE_TRIP_RESPONSE") {
      return;
    }

    safeRuntimeSendMessage({
      type: "VEXERE_TRIP_RESPONSE",
      payload: data.payload,
    });
    return;
  }

  safeRuntimeSendMessage({
    type: "VEXERE_TRIP_CAPTURE",
    payload: data.payload,
  });
});
