import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import path from 'node:path';

const frontendDir = path.resolve(import.meta.dirname, '..');

test('All 11 pages and reusable dropzone exist cleanly', () => {
  const expectedPages = [
    'LandingPage.tsx',
    'AuthPage.tsx',
    'DashboardPage.tsx',
    'ReportLostPage.tsx',
    'ReportFoundPage.tsx',
    'InvestigationPage.tsx',
    'MatchesPage.tsx',
    'VerificationPage.tsx',
    'NotificationsPage.tsx',
    'RecoveryPage.tsx',
    'AdminPage.tsx',
  ];
  for (const page of expectedPages) {
    assert.ok(fs.existsSync(path.join(frontendDir, 'src', 'pages', page)), `Missing page: ${page}`);
  }
  assert.ok(fs.existsSync(path.join(frontendDir, 'src', 'components', 'ImageUploadDropzone.tsx')));
});

test('App.tsx uses lazy code-splitting and Layout includes skip-to-content accessibility link', () => {
  const appSrc = fs.readFileSync(path.join(frontendDir, 'src', 'App.tsx'), 'utf-8');
  assert.match(appSrc, /lazy\(/);
  assert.match(appSrc, /<Suspense/);

  const layoutSrc = fs.readFileSync(path.join(frontendDir, 'src', 'components', 'Layout.tsx'), 'utf-8');
  assert.match(layoutSrc, /Skip to main content/);
  assert.match(layoutSrc, /aria-label="Primary navigation"/);
  assert.match(layoutSrc, /id="main-content"/);
});

test('Vercel SPA config, caching headers, and render-blocking optimizations are active', () => {
  const vercelJson = JSON.parse(fs.readFileSync(path.join(frontendDir, 'vercel.json'), 'utf-8'));
  assert.equal(vercelJson.rewrites[0].destination, '/index.html');
  const assetsHeaderRule = vercelJson.headers?.find((h) => h.source === '/assets/(.*)');
  assert.ok(assetsHeaderRule, 'Missing immutable cache rule for /assets/(.*)');
  const cacheHeader = assetsHeaderRule.headers.find((h) => h.key === 'Cache-Control');
  assert.match(cacheHeader.value, /immutable/);

  const htmlSrc = fs.readFileSync(path.join(frontendDir, 'index.html'), 'utf-8');
  assert.doesNotMatch(htmlSrc, /fonts\.googleapis\.com/);

  const viteSrc = fs.readFileSync(path.join(frontendDir, 'vite.config.ts'), 'utf-8');
  assert.match(viteSrc, /inlineCssPlugin/);

  const envProd = fs.readFileSync(path.join(frontendDir, '.env.production'), 'utf-8');
  assert.match(envProd, /VITE_API_BASE_URL=https:\/\/lost-and-found-detective-aw9h\.onrender\.com\/api/);
});
