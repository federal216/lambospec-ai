require('dotenv').config();
const express = require('express');
const cors = require('cors');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json({
  limit: '25mb',
  verify: (req, res, buf) => {
    req.rawBody = buf.toString('utf8');
  }
}));
app.use(express.urlencoded({ extended: true }));

// URLs
const BASE_HOST = process.env.APP_BASE_URL || `http://localhost:${PORT}`;
const SUCCESS_REDIRECT = process.env.APP_SUCCESS_URL || `${BASE_HOST}/?payment_success=true`;
const FAIL_REDIRECT = process.env.APP_FAIL_URL || `${BASE_HOST}/?payment_failed=true`;

// Default Pricing
const DEFAULT_PRICE_USD = process.env.PRICE_USD || '79.00';
const DEFAULT_PRICE_TRY = process.env.PRICE_TRY || '2750.00';

console.log('----------------------------------------------------');
console.log('🏎️ LamboSpec AI — Payment Server Starting');
console.log(`📡 Port: ${PORT}`);
console.log(`💵 Price: $${DEFAULT_PRICE_USD} USD / ${DEFAULT_PRICE_TRY} TL`);
console.log('----------------------------------------------------');

/**
 * Healthcheck & Configuration Status
 */
const statusHandler = require('./api/status');
app.all('/api/status', statusHandler);

/**
 * PayTR Gateway Endpoints
 */
const paytrInitialize = require('./api/paytr/initialize');
const paytrCallback = require('./api/paytr/callback');

app.all('/api/paytr/initialize', paytrInitialize);
app.all('/api/paytr/callback', paytrCallback);

/**
 * Dodo Payments Gateway Endpoint
 */
const dodoInitialize = require('./api/dodo/initialize');
app.all('/api/dodo/initialize', dodoInitialize);

/**
 * PDF Email Delivery & Payment Webhooks (Customer + karakoc.i@gmail.com)
 */
const deliverPdf = require('./api/deliver-pdf');
const dodoWebhook = require('./api/webhooks/dodo');
const whopWebhook = require('./api/webhooks/whop');
app.all('/api/deliver-pdf', deliverPdf);
app.all('/api/webhooks/dodo', dodoWebhook);
app.all('/api/webhooks/whop', whopWebhook);

app.get('/', (req, res) => res.sendFile(path.join(__dirname, 'index.html')));
app.use('/public', express.static(path.join(__dirname, 'public'), { dotfiles: 'deny', index: false }));

const publicRootFiles = new Set([
  'index.html',
  'pricing.html',
  'privacy.html',
  'refund.html',
  'terms.html',
  'robots.txt',
  'sitemap.xml',
  'manifest.json',
  'googled99f91aa3a1ea7aa.html',
  'lambospec_vip_female_presenter.mp4',
  'presenter_poster.jpg',
  'whop_lambospec_cover.jpg',
  'whop_cabinetscan_cover.jpg',
  'whop_chronospec_cover.jpg',
  'sample_report.pdf'
]);

app.use((req, res, next) => {
  let pathname;
  try {
    pathname = decodeURIComponent(req.path).toLowerCase();
  } catch {
    return res.status(400).end();
  }
  if (publicRootFiles.has(pathname.slice(1))) return next();
  return res.status(404).end();
});

app.use(express.static(path.join(__dirname), { dotfiles: 'deny', index: false }));

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`🚀 LamboSpec AI Server running on port ${PORT}`);
    console.log(`🌐 Local preview: http://localhost:${PORT}`);
  });
}

module.exports = app;
