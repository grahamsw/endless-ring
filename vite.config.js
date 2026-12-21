import { defineConfig } from 'vite';
import { execSync } from 'node:child_process';
import fs from 'node:fs';

function resolveBuildVersion() {
  const pkg = JSON.parse(fs.readFileSync(new URL('./package.json', import.meta.url), 'utf8'));
  let suffix = '';
  try {
    suffix = execSync('git rev-parse --short HEAD', { stdio: ['ignore', 'pipe', 'ignore'] })
      .toString()
      .trim();
  } catch {
    suffix = Date.now().toString(36);
  }
  return `${pkg.version}-${suffix}`;
}

function versionManifestPlugin(version) {
  const payload = JSON.stringify(
    {
      version,
      builtAt: new Date().toISOString(),
    },
    null,
    2
  );

  return {
    name: 'endless-ring-version-manifest',
    generateBundle() {
      this.emitFile({
        type: 'asset',
        fileName: 'version.json',
        source: payload + '\n',
      });
    },
    configureServer(server) {
      server.middlewares.use('/version.json', (_req, res) => {
        res.setHeader('Content-Type', 'application/json');
        res.setHeader('Cache-Control', 'no-store');
        res.end(payload);
      });
    },
  };
}

const APP_VERSION = resolveBuildVersion();

export default defineConfig({
  base: './',
  define: {
    __APP_VERSION__: JSON.stringify(APP_VERSION),
  },
  plugins: [versionManifestPlugin(APP_VERSION)],
  server: {
    port: 5173,
    host: true,
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
});
