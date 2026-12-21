/**
 * Low-frequency background version checker for long-lived listening sessions.
 * Polls `./version.json` with `cache: 'no-store'` and notifies the UI once
 * when a newer build has been deployed.
 */

export const DEFAULT_POLL_INTERVAL_MS = 5 * 60 * 1000; // 5 minutes
const VISIBILITY_THROTTLE_MS = 60 * 1000; // at most once per minute on tab refocus

export function createVersionChecker({
  currentVersion,
  versionUrl = './version.json',
  intervalMs = DEFAULT_POLL_INTERVAL_MS,
  fetchImpl = (...args) => globalThis.fetch(...args),
  onUpdateAvailable = () => {},
} = {}) {
  let timerId = null;
  let notified = false;
  let lastCheckAt = 0;
  let visibilityHandler = null;

  async function checkNow() {
    if (!currentVersion || currentVersion === 'dev' || notified) return false;
    lastCheckAt = Date.now();
    try {
      const sep = versionUrl.includes('?') ? '&' : '?';
      const res = await fetchImpl(`${versionUrl}${sep}t=${lastCheckAt}`, {
        cache: 'no-store',
      });
      if (!res || !res.ok) return false;
      const data = await res.json();
      if (data && typeof data.version === 'string' && data.version !== currentVersion) {
        notified = true;
        stop();
        onUpdateAvailable(data.version, data);
        return true;
      }
    } catch {
      // Offline or transient error — retry on next scheduled poll
    }
    return false;
  }

  function start() {
    if (!currentVersion || currentVersion === 'dev' || timerId !== null) return;
    timerId = globalThis.setInterval(() => {
      checkNow();
    }, intervalMs);

    if (typeof document !== 'undefined' && document.addEventListener) {
      visibilityHandler = () => {
        if (document.visibilityState === 'visible' && Date.now() - lastCheckAt >= VISIBILITY_THROTTLE_MS) {
          checkNow();
        }
      };
      document.addEventListener('visibilitychange', visibilityHandler);
    }
  }

  function stop() {
    if (timerId !== null) {
      globalThis.clearInterval(timerId);
      timerId = null;
    }
    if (visibilityHandler && typeof document !== 'undefined' && document.removeEventListener) {
      document.removeEventListener('visibilitychange', visibilityHandler);
      visibilityHandler = null;
    }
  }

  return { checkNow, start, stop };
}

/**
 * Forces the browser to revalidate index.html from the server before reloading,
 * giving a reliable modern equivalent of a hard refresh.
 */
export async function forceHardReload(win = globalThis.window, fetchImpl = globalThis.fetch) {
  try {
    if (fetchImpl && win?.location?.href) {
      await fetchImpl(win.location.href, { cache: 'reload' });
    }
  } catch {
    // Proceed to reload even if pre-fetch fails
  }
  if (win?.location?.reload) {
    win.location.reload();
  }
}
