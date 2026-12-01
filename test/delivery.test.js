const { test, describe, beforeEach, afterEach } = require('node:test');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const { OWNER_EMAIL, PRODUCTS, resolveProduct } = require('../lib/products');
const { setPaymentLedgerAdapterForTest } = require('../lib/paymentLedger');
const {
  resolvePdfBuffer,
  sendPurchaseDossierEmails,
  setCustomTransport,
  clearOrderStateForTest
} = require('../lib/mailer');
const {
  USDT_TRC20_WALLET,
  USDC_ERC20_WALLET,
  USDT_TRC20_CONTRACT,
  USDC_ERC20_CONTRACT,
  setCustomFetcher
} = require('../lib/verifier');

function detectRepoProductKey() {
  const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8'));
  if (pkg.name.includes('cabinet')) return 'cabinetscan';
  if (pkg.name.includes('chrono')) return 'chronospec';
  return 'lambospec';
}

const DEFAULT_KEY = detectRepoProductKey();
const app = require('../server');
const ENV_KEYS = [
  'DODO_PAYMENTS_LIVE_KEY',
  'DODO_LIVE_PRODUCT_ID',
  'DODO_WEBHOOK_SECRET',
  'WHOP_API_KEY',
  'WHOP_WEBHOOK_SECRET',
  'PAYMENT_LEDGER_REST_URL',
  'PAYMENT_LEDGER_REST_TOKEN',
  'PAYTR_MERCHANT_KEY',
  'PAYTR_MERCHANT_SALT',
  'PAYTR_TEST_MODE',
  'DELIVERY_TEST_TOKEN'
];

function httpRequest(server, method, urlPath, body, headers = {}) {
  return new Promise((resolve, reject) => {
    const addr = server.address();
    const rawBody = typeof body === 'string' ? body : (body ? JSON.stringify(body) : '');
    const req = http.request({
      hostname: '127.0.0.1',
      port: addr.port,
      path: urlPath,
      method,
      headers: {
        ...(rawBody ? { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(rawBody) } : {}),
        ...headers
      }
    }, (res) => {
      let data = '';
      res.on('data', c => { data += c; });
      res.on('end', () => {
        let json = null;
        try { json = JSON.parse(data); } catch { json = data; }
        resolve({ status: res.statusCode, body: json });
      });
    });
    req.on('error', reject);
    if (rawBody) req.write(rawBody);
    req.end();
  });
}

describe(`${DEFAULT_KEY} PDF email delivery & verification`, () => {
  let server;
  let sentEmails = [];
  let originalEnv;
  let ledger;

  beforeEach(async () => {
    originalEnv = Object.fromEntries(ENV_KEYS.map(key => [key, process.env[key]]));
    process.env.DODO_PAYMENTS_LIVE_KEY = 'test-live-api-key';
    process.env.DODO_LIVE_PRODUCT_ID = PRODUCTS.lambospec.dodoProductIds[0];
    process.env.PAYMENT_LEDGER_REST_URL = 'https://ledger.test';
    process.env.PAYMENT_LEDGER_REST_TOKEN = 'test-ledger-token';
    process.env.PAYTR_MERCHANT_KEY = 'test-paytr-key';
    process.env.PAYTR_MERCHANT_SALT = 'test-paytr-salt';
    process.env.PAYTR_TEST_MODE = '0';
    ledger = new Map();
    setPaymentLedgerAdapterForTest(async (command, key, value) => {
      if (command === 'get') return ledger.get(key) || null;
      if (ledger.has(key)) return null;
      ledger.set(key, value);
      return 'OK';
    });
    sentEmails = [];
    clearOrderStateForTest();
    setCustomTransport(async (msg) => {
      sentEmails.push(msg);
      return { provider: 'mock', messageId: `msg_${sentEmails.length}` };
    });
    setCustomFetcher(null);
    delete process.env.DODO_WEBHOOK_SECRET;
    delete process.env.WHOP_WEBHOOK_SECRET;
    delete process.env.WHOP_API_KEY;

    await new Promise(resolve => {
      server = app.listen(0, '127.0.0.1', resolve);
    });
  });

  afterEach(async () => {
    setCustomTransport(null);
    setCustomFetcher(null);
    setPaymentLedgerAdapterForTest(null);
    for (const key of ENV_KEYS) {
      if (originalEnv[key] === undefined) delete process.env[key];
      else process.env[key] = originalEnv[key];
    }
    if (server) {
      await new Promise(resolve => server.close(resolve));
    }
  });

  test('resolves product catalog and owner email correctly', () => {
    assert.equal(OWNER_EMAIL, 'karakoc.i@gmail.com');
    const prod = resolveProduct({ defaultKey: DEFAULT_KEY });
    assert.equal(prod.productKey, DEFAULT_KEY);
    const { buffer } = resolvePdfBuffer({ product: prod });
    assert.equal(buffer.subarray(0, 4).toString('ascii'), '%PDF');
    assert.ok(buffer.length > 10000, 'Expected real 10-page PDF > 10KB');
  });

  test('ignores client-supplied PDF data and always loads the private master guide', () => {
    const prod = PRODUCTS.lambospec;
    const fakePdf = Buffer.from('%PDF-1.4\n' + '0'.repeat(200) + '\n%%EOF');
    const res = resolvePdfBuffer({
      product: prod,
      pdfBase64: `data:application/pdf;base64,${fakePdf.toString('base64')}`,
      filename: 'Custom Test.pdf'
    });
    assert.equal(res.source, 'private_master_pdf');
    assert.ok(res.buffer.length > fakePdf.length);
    assert.equal(res.filename, 'Custom_Test.pdf');
  });

  test('sends PDF to both customer and karakoc.i@gmail.com with idempotency and partial-retry recovery', async () => {
    let failFirstCustomer = true;
    setCustomTransport(async (msg) => {
      if (failFirstCustomer && msg.to === 'buyer@example.com') {
        failFirstCustomer = false;
        throw new Error('Transient customer SMTP error');
      }
      sentEmails.push(msg);
      return { provider: 'mock', messageId: `ok_${sentEmails.length}` };
    });

    const first = await sendPurchaseDossierEmails({
      product: PRODUCTS[DEFAULT_KEY],
      customerEmail: 'buyer@example.com',
      buyerName: 'Test Buyer',
      paymentMethod: 'dodo',
      transactionId: 'TXN_RETRY_1'
    });
    assert.equal(first.customerSent, false);
    assert.equal(first.ownerSent, true);
    assert.equal(sentEmails.length, 1);
    assert.equal(sentEmails[0].to, 'karakoc.i@gmail.com');

    // Retry should send ONLY to customer, without duplicating owner email
    const second = await sendPurchaseDossierEmails({
      product: PRODUCTS[DEFAULT_KEY],
      customerEmail: 'buyer@example.com',
      buyerName: 'Test Buyer',
      paymentMethod: 'dodo',
      transactionId: 'TXN_RETRY_1'
    });
    assert.equal(second.ok, true);
    assert.equal(second.customerSent, true);
    assert.equal(second.ownerSent, true);
    assert.equal(sentEmails.length, 2);
    assert.equal(sentEmails[1].to, 'buyer@example.com');
    assert.equal(sentEmails[1].pdfBuffer.subarray(0, 4).toString('ascii'), '%PDF');

    // Third call is fully deduplicated
    const third = await sendPurchaseDossierEmails({
      product: PRODUCTS[DEFAULT_KEY],
      customerEmail: 'buyer@example.com',
      paymentMethod: 'dodo',
      transactionId: 'TXN_RETRY_1'
    });
    assert.equal(third.deduplicated, true);
    assert.equal(sentEmails.length, 2);
  });

  test('GET /api/status reports online and karakoc.i@gmail.com', async () => {
    const res = await httpRequest(server, 'GET', '/api/status');
    assert.equal(res.status, 200);
    assert.equal(res.body.status, 'online');
    assert.equal(res.body.ownerEmail, 'karakoc.i@gmail.com');
  });

  test('public static serving exposes only the limited sample and hides paid or private files', async () => {
    const sample = await httpRequest(server, 'GET', '/sample_report.pdf');
    const publicSample = await httpRequest(server, 'GET', '/public/sample_report.pdf');
    const paidMaster = await httpRequest(server, 'GET', '/lib/pdfs/LamboSpec_10Page_Master_Dossier.pdf');
    const registry = await httpRequest(server, 'GET', '/data/PAYMENT_GATEWAYS_ACCOUNT_REGISTRY.md');
    const oldSample = await httpRequest(server, 'GET', '/sample_report_tr.pdf');
    const legacyPublicIndex = await httpRequest(server, 'GET', '/public/index.html');
    assert.equal(sample.status, 200);
    assert.equal(publicSample.status, 404);
    assert.equal(legacyPublicIndex.status, 404);
    assert.equal(paidMaster.status, 404);
    assert.equal(registry.status, 404);
    assert.equal(oldSample.status, 404);
    assert.notEqual((await httpRequest(server, 'GET', '/public/../lib/pdfs/LamboSpec_10Page_Master_Dossier.pdf')).status, 200);
    assert.notEqual((await httpRequest(server, 'GET', '/public/%2e%2e/lib/pdfs/LamboSpec_10Page_Master_Dossier.pdf')).status, 200);
  });

  test('public PDF and deployment artifacts contain only the limited illustrative sample', () => {
    const root = path.join(__dirname, '..');
    const sample = fs.readFileSync(path.join(root, 'sample_report.pdf'));
    assert.equal((sample.toString('latin1').match(/\/Type\s*\/Page\b/g) || []).length, 6);
    assert.match(sample.toString('latin1'), /LamboSpec AI - Limited Illustrative Buyer Guide Sample/);
    for (const unsupported of ['LP610', 'ZHWE', '$218,000', '$197,500', '$195,000']) {
      assert.equal(sample.includes(Buffer.from(unsupported)), false, `sample must not contain fabricated vehicle data: ${unsupported}`);
    }

    const publicRoot = path.join(root, 'public');
    const publicPdfs = [];
    const collectPdfs = directory => {
      for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
        const entryPath = path.join(directory, entry.name);
        if (entry.isDirectory()) collectPdfs(entryPath);
        else if (/\.pdf$/i.test(entry.name)) publicPdfs.push(path.relative(publicRoot, entryPath));
      }
    };
    collectPdfs(publicRoot);
    assert.deepEqual(publicPdfs, [], 'public source tree must not contain duplicate or unreviewed PDFs');

    const pagesWorkflow = fs.readFileSync(path.join(root, '.github', 'workflows', 'deploy_pages.yml'), 'utf8');
    assert.ok(pagesWorkflow.includes("find _site -type f -iname '*.pdf' -delete"), 'Pages staging must remove PDFs copied from public assets');
    assert.ok(pagesWorkflow.includes('cp sample_report.pdf _site/sample_report.pdf'), 'Pages staging must add only the reviewed sample');
    assert.ok(!pagesWorkflow.includes('lib/pdfs'), 'Pages must not stage private paid PDFs');

    const vercel = JSON.parse(fs.readFileSync(path.join(root, 'vercel.json'), 'utf8'));
    const pdfBuilds = vercel.builds.filter(build => build.use === '@vercel/static' && /\.pdf$/i.test(build.src));
    assert.deepEqual(pdfBuilds.map(build => build.src), ['sample_report.pdf'], 'Vercel must statically publish only the reviewed sample');
    const vercelIgnore = fs.readFileSync(path.join(root, '.vercelignore'), 'utf8');
    assert.ok(vercelIgnore.includes('public/*.pdf') && vercelIgnore.includes('public/**/*.pdf'), 'Vercel must exclude PDFs copied into public assets');
    const apiBuild = vercel.builds.find(build => build.use === '@vercel/node');
    assert.ok(apiBuild?.config?.includeFiles?.includes('lib/**'), 'serverless API bundle must include private PDF assets');
  });

  test('POST /api/dodo/initialize fails closed instead of falling back to test checkout', async () => {
    delete process.env.DODO_PAYMENTS_LIVE_KEY;
    const res = await httpRequest(server, 'POST', '/api/dodo/initialize', {
      email: 'buyer@example.com'
    });
    assert.equal(res.status, 503);
    assert.match(res.body.reason, /not fully configured/i);
  });

  test('POST /api/deliver-pdf rejects unverified payments', async () => {
    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      productKey: DEFAULT_KEY,
      customerEmail: 'buyer@example.com',
      paymentMethod: 'crypto',
      transactionId: 'deadbeef12345678'
    });
    assert.equal(res.status, 402);
    assert.equal(sentEmails.length, 0);
  });

  test('POST /api/deliver-pdf rejects URL-like client flags, test tokens, and client PDF data', async () => {
    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      productKey: 'lambospec',
      customerEmail: 'buyer@example.com',
      paymentMethod: 'dodo',
      payment_success: true,
      testToken: 'pretend',
      pdfBase64: Buffer.from('%PDF-1.4 ' + 'x'.repeat(200)).toString('base64')
    });
    assert.equal(res.status, 402);
    assert.equal(sentEmails.length, 0);
  });

  test('POST /api/deliver-pdf delivers Dodo verified purchase to customer + owner', async () => {
    setCustomFetcher(async (url) => {
      if (url.includes('/payments/pay_dodo_ok')) {
        return {
          statusCode: 200,
          data: {
            payment_id: 'pay_dodo_ok',
            status: 'succeeded',
            total_amount: Math.round(PRODUCTS[DEFAULT_KEY].priceUsd * 100),
            currency: 'USD',
            product_cart: [{ product_id: PRODUCTS.lambospec.dodoProductIds[0] }],
            customer: { email: 'dodo.buyer@example.com', name: 'Dodo Buyer' },
            metadata: { app: DEFAULT_KEY }
          }
        };
      }
      return { statusCode: 404, data: {} };
    });

    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      productKey: DEFAULT_KEY,
      paymentMethod: 'dodo',
      paymentId: 'pay_dodo_ok'
    });

    assert.equal(res.status, 200);
    assert.equal(res.body.ok, true);
    assert.equal(res.body.customerSent, true);
    assert.equal(res.body.ownerSent, true);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['dodo.buyer@example.com', 'karakoc.i@gmail.com']);
    assert.equal(sentEmails[0].pdfBuffer.subarray(0, 4).toString('ascii'), '%PDF');
    assert.equal(sentEmails[1].pdfBuffer.subarray(0, 4).toString('ascii'), '%PDF');
  });

  test('POST /api/deliver-pdf binds a verified Dodo payment to its provider email', async () => {
    setCustomFetcher(async url => ({
      statusCode: 200,
      data: {
        payment_id: 'pay_dodo_email_bound',
        status: 'succeeded',
        total_amount: 7900,
        currency: 'USD',
        product_cart: [{ product_id: PRODUCTS.lambospec.dodoProductIds[0] }],
        customer: { email: 'verified@example.com' }
      }
    }));
    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      paymentMethod: 'dodo',
      paymentId: 'pay_dodo_email_bound',
      customerEmail: 'attacker@example.com'
    });
    assert.equal(res.status, 403);
    assert.equal(sentEmails.length, 0);
  });

  test('POST /api/deliver-pdf fails closed when durable replay protection is unavailable', async () => {
    setPaymentLedgerAdapterForTest(null);
    delete process.env.PAYMENT_LEDGER_REST_URL;
    delete process.env.PAYMENT_LEDGER_REST_TOKEN;
    setCustomFetcher(async url => ({
      statusCode: 200,
      data: {
        payment_id: 'pay_dodo_no_ledger',
        status: 'succeeded',
        total_amount: 7900,
        currency: 'USD',
        product_cart: [{ product_id: PRODUCTS.lambospec.dodoProductIds[0] }],
        customer: { email: 'dodo.buyer@example.com' }
      }
    }));
    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      paymentMethod: 'dodo',
      paymentId: 'pay_dodo_no_ledger'
    });
    assert.equal(res.status, 503);
    assert.equal(sentEmails.length, 0);
  });

  test('POST /api/deliver-pdf verifies USDT TRC20 on TronGrid and emails both recipients', async () => {
    const txHash = 'a'.repeat(64);
    setCustomFetcher(async (url) => {
      if (url.includes('api.trongrid.io/v1/accounts/')) {
        return {
          statusCode: 200,
          data: {
            data: [{
              transaction_id: txHash,
              to: USDT_TRC20_WALLET,
              contract_address: USDT_TRC20_CONTRACT,
              value: String(Math.round(PRODUCTS[DEFAULT_KEY].priceUsd * 1e6))
            }]
          }
        };
      }
      return { statusCode: 200, data: { data: [] } };
    });

    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      productKey: DEFAULT_KEY,
      customerEmail: 'crypto.buyer@example.com',
      paymentMethod: 'crypto',
      network: 'usdt',
      transactionId: txHash
    });

    assert.equal(res.status, 200);
    assert.equal(res.body.ok, true);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['crypto.buyer@example.com', 'karakoc.i@gmail.com']);
  });

  test('POST /api/deliver-pdf rejects crypto underpayment and prevents transaction reuse for another email', async () => {
    const txHash = 'c'.repeat(64);
    let amount = 78.5;
    setCustomFetcher(async () => ({
      statusCode: 200,
      data: {
        data: [{
          transaction_id: txHash,
          to: USDT_TRC20_WALLET,
          contract_address: USDT_TRC20_CONTRACT,
          value: String(Math.round(amount * 1e6))
        }]
      }
    }));
    const first = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      customerEmail: 'crypto.buyer@example.com',
      paymentMethod: 'crypto',
      network: 'usdt',
      transactionId: txHash
    });
    assert.equal(first.status, 402);
    assert.equal(sentEmails.length, 0);

    amount = PRODUCTS.lambospec.priceUsd;
    const paid = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      customerEmail: 'crypto.buyer@example.com',
      paymentMethod: 'crypto',
      network: 'usdt',
      transactionId: txHash
    });
    assert.equal(paid.status, 200);
    const replay = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      customerEmail: 'other@example.com',
      paymentMethod: 'crypto',
      network: 'usdt',
      transactionId: txHash
    });
    assert.equal(replay.status, 409);
    assert.equal(sentEmails.filter(email => email.to === 'other@example.com').length, 0);
  });

  test('POST /api/deliver-pdf verifies USDC ERC20 on Blockscout and emails both recipients', async () => {
    const txHash = '0x' + 'b'.repeat(64);
    setCustomFetcher(async (url) => {
      if (url.includes('eth.blockscout.com/api/v2/transactions/')) {
        return {
          statusCode: 200,
          data: {
            items: [{
              transaction_hash: txHash,
              token: { address_hash: USDC_ERC20_CONTRACT },
              to: { hash: USDC_ERC20_WALLET },
              total: { decimals: '6', value: String(Math.round(PRODUCTS[DEFAULT_KEY].priceUsd * 1e6)) }
            }]
          }
        };
      }
      return { statusCode: 404, data: {} };
    });

    const res = await httpRequest(server, 'POST', '/api/deliver-pdf', {
      productKey: DEFAULT_KEY,
      customerEmail: 'usdc.buyer@example.com',
      paymentMethod: 'crypto',
      network: 'usdc',
      transactionId: txHash
    });

    assert.equal(res.status, 200);
    assert.equal(res.body.ok, true);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['karakoc.i@gmail.com', 'usdc.buyer@example.com']);
  });

  test('POST /api/webhooks/dodo verifies Standard Webhooks signature and delivers PDF to both', async () => {
    const rawSecret = Buffer.from('test-dodo-webhook-secret-key').toString('base64');
    process.env.DODO_WEBHOOK_SECRET = `whsec_${rawSecret}`;
    setCustomFetcher(async url => ({
      statusCode: 200,
      data: {
        payment_id: 'pay_wh_dodo_1',
        status: 'succeeded',
        total_amount: 7900,
        currency: 'USD',
        product_cart: [{ product_id: PRODUCTS.lambospec.dodoProductIds[0] }],
        customer: { email: 'dodo.webhook@example.com', name: 'Webhook Customer' },
        metadata: { app: DEFAULT_KEY }
      }
    }));

    const payload = JSON.stringify({
      type: 'payment.succeeded',
      data: {
        payment_id: 'pay_wh_dodo_1',
        status: 'succeeded',
        total_amount: Math.round(PRODUCTS[DEFAULT_KEY].priceUsd * 100),
        currency: 'USD',
        customer: { email: 'dodo.webhook@example.com', name: 'Webhook Customer' },
        metadata: { app: DEFAULT_KEY }
      }
    });

    const whId = 'msg_12345';
    const whTs = String(Math.floor(Date.now() / 1000));
    const sig = crypto
      .createHmac('sha256', Buffer.from(rawSecret, 'base64'))
      .update(`${whId}.${whTs}.${payload}`)
      .digest('base64');

    const badRes = await httpRequest(server, 'POST', '/api/webhooks/dodo', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': 'v1,invalid'
    });
    assert.equal(badRes.status, 401);

    const staleTs = String(Math.floor(Date.now() / 1000) - 301);
    const staleSig = crypto.createHmac('sha256', Buffer.from(rawSecret, 'base64'))
      .update(`${whId}.${staleTs}.${payload}`)
      .digest('base64');
    const staleRes = await httpRequest(server, 'POST', '/api/webhooks/dodo', payload, {
      'webhook-id': whId,
      'webhook-timestamp': staleTs,
      'webhook-signature': `v1,${staleSig}`
    });
    assert.equal(staleRes.status, 401);

    const okRes = await httpRequest(server, 'POST', '/api/webhooks/dodo', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': `v1,${sig}`
    });
    assert.equal(okRes.status, 200);
    assert.equal(okRes.body.ok, true);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['dodo.webhook@example.com', 'karakoc.i@gmail.com']);
    const duplicate = await httpRequest(server, 'POST', '/api/webhooks/dodo', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': `v1,${sig}`
    });
    assert.equal(duplicate.body.duplicate, true);
    assert.equal(sentEmails.length, 2);
  });

  test('POST /api/webhooks/whop verifies a fresh Standard Webhooks signature and live payment record', async () => {
    const secret = 'ws_test_whop_secret';
    process.env.WHOP_WEBHOOK_SECRET = secret;
    process.env.WHOP_API_KEY = 'test-whop-api-key';
    setCustomFetcher(async url => ({
      statusCode: 200,
      data: {
        id: 'pay_whop_999',
        status: 'paid',
        plan_id: PRODUCTS.lambospec.whopIds[0],
        amount: 79,
        currency: 'USD',
        user: { email: 'whop.buyer@example.com', name: 'Whop VIP' }
      }
    }));

    const payload = JSON.stringify({
      action: 'payment.succeeded',
      data: {
        id: 'pay_whop_999',
        final_amount: PRODUCTS[DEFAULT_KEY].priceUsd,
        currency: 'usd',
        user: { email: 'whop.buyer@example.com', name: 'Whop VIP' }
      }
    });

    const whId = 'msg_whop_legacy_1';
    const whTs = String(Math.floor(Date.now() / 1000));
    const sig = crypto.createHmac('sha256', Buffer.from(secret, 'utf8'))
      .update(`${whId}.${whTs}.${payload}`)
      .digest('base64');

    const badRes = await httpRequest(server, 'POST', '/api/webhooks/whop', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': 'v1,wrong_sig'
    });
    assert.equal(badRes.status, 401);

    const okRes = await httpRequest(server, 'POST', '/api/webhooks/whop', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': `v1,${sig}`
    });
    assert.equal(okRes.status, 200);
    assert.equal(okRes.body.ok, true);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['karakoc.i@gmail.com', 'whop.buyer@example.com']);
  });

  test('POST /api/webhooks/whop verifies Whop v1 Standard Webhooks ws_ secret and extracts customer_email/total/variant_id', async () => {
    const secret = 'ws_test_standard_webhooks_secret_123';
    process.env.WHOP_WEBHOOK_SECRET = secret;

    const payload = JSON.stringify({
      type: 'payment.succeeded',
      api_version: 'v1',
      data: {
        id: 'pay_whop_v1_888',
        customer_email: 'whop.v1.buyer@example.com',
        currency: 'usd',
        variant_id: 'plan_ikEY1bP1Pk7di',
        total: { amount: '99.00', currency: 'usd' },
        line_items: [{ product_title: 'CabinetScan AI VIP Clinical Dossier', product_id: 'prod_cabinet' }],
        user: { id: 'user_123', name: 'Whop V1 Buyer' }
      }
    });

    const whId = 'msg_whop_v1_123';
    const whTs = String(Math.floor(Date.now() / 1000));
    process.env.WHOP_API_KEY = 'test-whop-api-key';
    setCustomFetcher(async url => ({
      statusCode: 200,
      data: {
        id: 'pay_whop_v1_888',
        status: 'paid',
        plan_id: 'plan_ikEY1bP1Pk7di',
        amount: 99,
        currency: 'USD',
        user: { email: 'whop.v1.buyer@example.com', name: 'Whop V1 Buyer' }
      }
    }));
    const stdSig = crypto
      .createHmac('sha256', Buffer.from(secret, 'utf8'))
      .update(`${whId}.${whTs}.${payload}`)
      .digest('base64');

    const badRes = await httpRequest(server, 'POST', '/api/webhooks/whop', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': 'v1,bad_sig'
    });
    assert.equal(badRes.status, 401);

    const okRes = await httpRequest(server, 'POST', '/api/webhooks/whop', payload, {
      'webhook-id': whId,
      'webhook-timestamp': whTs,
      'webhook-signature': `v1,${stdSig}`
    });
    assert.equal(okRes.status, 200);
    assert.equal(okRes.body.ok, true);
    assert.equal(okRes.body.filename, PRODUCTS.cabinetscan.defaultFilename);
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['karakoc.i@gmail.com', 'whop.v1.buyer@example.com']);
  });

  test('POST /api/paytr/callback verifies HMAC and delivers PDF to customer + owner', async () => {
    const { savePaytrOrder } = require('../lib/paytrOrders');
    const oid = 'LAMBO_TEST_' + Date.now();
    savePaytrOrder(oid, {
      email: 'paytr.buyer@example.com',
      buyerName: 'PayTR Buyer',
      modelName: 'Huracan EVO',
      amountLabel: '79.00 USD'
    });

    const status = 'success';
    const totalAmount = '7900';
    const merchantKey = process.env.PAYTR_MERCHANT_KEY || 'dummy_key';
    const merchantSalt = process.env.PAYTR_MERCHANT_SALT || 'dummy_salt';
    const hash = crypto
      .createHmac('sha256', merchantKey)
      .update(`${oid}${merchantSalt}${status}${totalAmount}`)
      .digest('base64');

    const res = await httpRequest(server, 'POST', '/api/paytr/callback', {
      merchant_oid: oid,
      status,
      total_amount: totalAmount,
      hash
    });
    assert.equal(res.status, 200);
    assert.equal(res.body, 'OK');
    assert.deepEqual(sentEmails.map(e => e.to).sort(), ['karakoc.i@gmail.com', 'paytr.buyer@example.com']);
  });

  test('HTML index.html inline scripts compile cleanly and contain delivery hooks', () => {
    const htmlPath = path.join(__dirname, '..', 'index.html');
    const html = fs.readFileSync(htmlPath, 'utf8');
    assert.ok(html.includes('/api/deliver-pdf'), 'index.html must call /api/deliver-pdf');
    assert.ok(html.includes('emailRequiredModal'), 'email validation must use a blocking popup');
    assert.match(html, /async function switchPaymentTab\(tab\)\s*\{\s*if \(!requireDeliveryEmail\(\)\) return;/, 'payment-method selection must require a valid delivery email');
    assert.ok(html.includes("popup.querySelector('button')?.focus()"), 'the blocking email popup must receive focus');
    assert.ok(html.includes("document.getElementById('custEmail')?.focus()"), 'dismissing the popup must focus the delivery email field');
    assert.ok(html.toLowerCase().includes('blurred first-page preview'), 'checkout must show a blurred sample preview');
    assert.ok(!html.includes('payment_success=true'), 'URL flags must not grant payment status');
    assert.ok(!html.includes('link.download ='), 'the browser must not download the paid dossier');
    assert.ok(html.includes('karakoc.i@gmail.com'), 'index.html must reference owner email');
    assert.ok(html.includes('does not read listing URLs or verify market comps'), 'the calculator must disclose that listings are not verified');
    assert.ok(html.includes('not analyzed, uploaded'), 'the photo preview must disclose that it does not analyze or upload images');
    assert.ok(html.includes("window.location.hash === '#checkout'"), 'pricing-page checkout links must open the checkout modal');
    assert.ok(!html.includes('184+ VERIFIED SUPERCAR BUYERS'), 'unsupported buyer counts must not be shown');
    assert.ok(!html.includes('4.98 / 5.0'), 'unsupported ratings must not be shown');
    assert.ok(!html.includes('Elena Vance'), 'unverified presenter credentials must not be shown');
    assert.ok(!html.includes('lambospec_vip_female_presenter.mp4'), 'the page must not refer to a missing presenter video');
    assert.ok(!html.includes('autonomous pre-purchase defect forensics'), 'the page must describe the general guide, not unimplemented analysis');

    const pricingHtml = fs.readFileSync(path.join(__dirname, '..', 'pricing.html'), 'utf8');
    assert.ok(pricingHtml.includes('https://federal216.github.io/#checkout'), 'pricing CTA must lead to checkout');

    const vercelConfig = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'vercel.json'), 'utf8'));
    const apiBuild = vercelConfig.builds.find(build => build.use === '@vercel/node');
    assert.ok(apiBuild?.config?.includeFiles?.includes('lib/**'), 'serverless API bundle must include private PDF assets');

    const jsonLdRegex = /<script[^>]*type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/gi;
    let jsonLd;
    while ((jsonLd = jsonLdRegex.exec(html)) !== null) JSON.parse(jsonLd[1]);

    const scriptRegex = /<script(?![^>]*type="application\/ld\+json")(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi;
    let match;
    let count = 0;
    while ((match = scriptRegex.exec(html)) !== null) {
      count++;
      new vm.Script(match[1], { filename: `index.html#script-${count}` });
    }
    assert.ok(count > 0, 'Expected at least one inline script block');
  });
});
