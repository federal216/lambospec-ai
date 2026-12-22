const { test, describe, beforeEach, afterEach } = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const { PRODUCTS } = require('../lib/products');
const { USDT_TRC20_WALLET, setCustomFetcher, clearClaimedCryptoForTest } = require('../lib/verifier');
const app = require('../server');

const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8'));
const PRODUCT_KEY = pkg.name.includes('cabinet') ? 'cabinetscan' : (pkg.name.includes('chrono') ? 'chronospec' : 'lambospec');
const PRICE = PRODUCTS[PRODUCT_KEY].priceUsd;
const REAL_HASH = 'a'.repeat(63) + '1';

function post(server, body, urlPath = '/api/verify-payment') {
  return new Promise((resolve, reject) => {
    const raw = JSON.stringify(body);
    const req = http.request({
      hostname: '127.0.0.1', port: server.address().port, path: urlPath, method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(raw) }
    }, res => {
      let data = '';
      res.on('data', c => (data += c));
      res.on('end', () => resolve({ status: res.statusCode, json: JSON.parse(data || '{}') }));
    });
    req.on('error', reject);
    req.end(raw);
  });
}

function mockTron(valueUsd, extra = {}) {
  setCustomFetcher(async (url) => {
    if (url.includes('/transactions/trc20')) {
      return {
        statusCode: 200,
        data: {
          data: [{
            transaction_id: REAL_HASH,
            to: USDT_TRC20_WALLET,
            value: String(Math.round(valueUsd * 1e6)),
            block_timestamp: Date.now() - 60_000,
            ...extra
          }]
        }
      };
    }
    return { statusCode: 200, data: { data: [] } };
  });
}

describe('POST /api/verify-payment', () => {
  let server;
  beforeEach(async () => {
    delete process.env.DELIVERY_TEST_TOKEN;
    clearClaimedCryptoForTest();
    setCustomFetcher(null);
    await new Promise(r => { server = app.listen(0, '127.0.0.1', r); });
  });
  afterEach(async () => {
    setCustomFetcher(null);
    clearClaimedCryptoForTest();
    delete process.env.DELIVERY_TEST_TOKEN;
    await new Promise(r => server.close(r));
  });

  test('verifies a real USDT TRC20 transfer to our wallet', async () => {
    mockTron(PRICE);
    const r = await post(server, { paymentMethod: 'crypto', transactionId: REAL_HASH, network: 'usdt' });
    assert.equal(r.status, 200);
    assert.equal(r.json.verified, true);
  });

  test('blocks crypto replay attack across different products or emails', async () => {
    mockTron(100);
    const first = await post(server, {
      productKey: PRODUCT_KEY,
      customerEmail: 'legit@example.com',
      paymentMethod: 'crypto',
      transactionId: REAL_HASH,
      network: 'usdt'
    });
    assert.equal(first.status, 200);
    assert.equal(first.json.verified, true);

    // Same customer re-verifying for delivery is allowed
    const sameBuyer = await post(server, {
      productKey: PRODUCT_KEY,
      customerEmail: 'legit@example.com',
      paymentMethod: 'crypto',
      transactionId: REAL_HASH,
      network: 'usdt'
    });
    assert.equal(sameBuyer.status, 200);

    // Attacker replaying same TxID with another email is blocked
    const replayOtherEmail = await post(server, {
      productKey: PRODUCT_KEY,
      customerEmail: 'attacker@example.com',
      paymentMethod: 'crypto',
      transactionId: REAL_HASH,
      network: 'usdt'
    });
    assert.equal(replayOtherEmail.status, 402);
    assert.equal(replayOtherEmail.json.verified, false);

    // Replaying same TxID for a different product is blocked
    const otherProduct = PRODUCT_KEY === 'cabinetscan' ? 'chronospec' : 'cabinetscan';
    const replayOtherProduct = await post(server, {
      productKey: otherProduct,
      customerEmail: 'legit@example.com',
      paymentMethod: 'crypto',
      transactionId: REAL_HASH,
      network: 'usdt'
    });
    assert.equal(replayOtherProduct.status, 402);
    assert.equal(replayOtherProduct.json.verified, false);
  });

  test('rejects stale historical blockchain transactions (>72h old)', async () => {
    const thirtyDaysAgo = Date.now() - (30 * 24 * 60 * 60 * 1000);
    mockTron(PRICE, { block_timestamp: thirtyDaysAgo });
    const r = await post(server, { paymentMethod: 'crypto', transactionId: REAL_HASH, network: 'usdt' });
    assert.equal(r.status, 402);
    assert.equal(r.json.verified, false);
  });

  test('rejects failed/reverted on-chain transactions', async () => {
    mockTron(PRICE, { contract_ret: 'OUT_OF_ENERGY' });
    const r = await post(server, { paymentMethod: 'crypto', transactionId: REAL_HASH, network: 'usdt' });
    assert.equal(r.status, 402);
    assert.equal(r.json.verified, false);
  });

  test('rejects a made-up TxID (the old 8-character bypass)', async () => {
    mockTron(PRICE);
    const r = await post(server, { paymentMethod: 'crypto', transactionId: 'b'.repeat(64), network: 'usdt' });
    assert.equal(r.status, 402);
    assert.equal(r.json.verified, false);
  });

  test('rejects an underpaid transfer', async () => {
    mockTron(PRICE - 20);
    const r = await post(server, { paymentMethod: 'crypto', transactionId: REAL_HASH, network: 'usdt' });
    assert.equal(r.status, 402);
  });

  test('rejects missing or unsupported payment method', async () => {
    const r = await post(server, { transactionId: 'whatever-12345678' });
    assert.equal(r.status, 402);
  });

  test('ignores testToken even when DELIVERY_TEST_TOKEN is set', async () => {
    process.env.DELIVERY_TEST_TOKEN = 'secret-test-token';
    const r = await post(server, { testToken: 'secret-test-token', paymentMethod: 'dodo', paymentId: 'pay_x' });
    assert.notEqual(r.status, 200);
    assert.equal(r.json.verified, false);
  });
});
