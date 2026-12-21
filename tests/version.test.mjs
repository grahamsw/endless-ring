import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { createVersionChecker, forceHardReload } from '../src/ui/versionChecker.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('versionChecker triggers onUpdateAvailable exactly once when deployed version changes', async () => {
  let remoteVersion = '1.0.0-abc1234';
  const notified = [];

  const checker = createVersionChecker({
    currentVersion: '1.0.0-abc1234',
    fetchImpl: async (url, opts) => {
      assert.ok(url.startsWith('./version.json?t='), `expected cache-busted url, got ${url}`);
      assert.equal(opts.cache, 'no-store');
      return {
        ok: true,
        async json() {
          return { version: remoteVersion };
        },
      };
    },
    onUpdateAvailable(ver) {
      notified.push(ver);
    },
  });

  // Same version -> no notification
  assert.equal(await checker.checkNow(), false);
  assert.equal(notified.length, 0);

  // New deploy -> notifies once
  remoteVersion = '1.0.0-def5678';
  assert.equal(await checker.checkNow(), true);
  assert.deepEqual(notified, ['1.0.0-def5678']);

  // Subsequent checks do not spam notifications
  assert.equal(await checker.checkNow(), false);
  assert.equal(notified.length, 1);
});

test('versionChecker fails silently on network errors and skips dev builds', async () => {
  let called = false;
  const offlineChecker = createVersionChecker({
    currentVersion: '1.0.0-abc1234',
    fetchImpl: async () => {
      throw new Error('offline');
    },
    onUpdateAvailable() {
      called = true;
    },
  });
  assert.equal(await offlineChecker.checkNow(), false);
  assert.equal(called, false);

  const devChecker = createVersionChecker({
    currentVersion: 'dev',
    fetchImpl: async () => {
      throw new Error('should not fetch in dev');
    },
  });
  assert.equal(await devChecker.checkNow(), false);
});

test('forceHardReload revalidates page with cache: reload before reloading', async () => {
  const calls = [];
  const mockWin = {
    location: {
      href: 'https://endless-ring.com/',
      reload() {
        calls.push('reload');
      },
    },
  };
  const mockFetch = async (url, opts) => {
    calls.push(['fetch', url, opts.cache]);
    return { ok: true };
  };

  await forceHardReload(mockWin, mockFetch);
  assert.deepEqual(calls, [
    ['fetch', 'https://endless-ring.com/', 'reload'],
    'reload',
  ]);
});

test('firebase.json disables stale caching on version.json, index.html, and data JSON', () => {
  const fb = JSON.parse(fs.readFileSync(path.join(ROOT, 'firebase.json'), 'utf8'));
  const headers = fb.hosting.headers || [];
  const bySource = new Map(headers.map((h) => [h.source, h.headers]));

  assert.ok(bySource.has('/version.json'), 'firebase.json must configure /version.json');
  assert.ok(bySource.has('/index.html'), 'firebase.json must configure /index.html');
  assert.ok(bySource.has('/data/**/*.json'), 'firebase.json must configure /data/**/*.json');

  for (const src of ['/version.json', '/index.html', '/data/**/*.json']) {
    const cc = bySource.get(src).find((h) => h.key === 'Cache-Control')?.value || '';
    assert.ok(cc.includes('no-cache'), `${src} should include no-cache, got ${cc}`);
  }

  const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
  for (const id of ['update-banner', 'update-reload-btn', 'update-dismiss-btn']) {
    assert.ok(html.includes(`id="${id}"`), `index.html missing #${id}`);
  }
});
