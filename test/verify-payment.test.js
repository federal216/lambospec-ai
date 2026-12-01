const { test, describe, beforeEach, afterEach } = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');

const { PRODUCTS } = require('../lib/products');
const { USDT_TRC20_WALLET, setCustomFetcher } = require('../lib/verifier');
const app = require('../server');

const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8'));
const PRODUCT_KEY = pkg.name.includes('cabinet') ? 'cabinetscan' : (pkg.name.includes('chrono') ? 'chronospec' : 'lambospec');
const PRICE = PRODUCTS[PRODUCT_KEY].priceUsd;
const REAL_HASH = 'a'.repeat(63) + '1';

function post(server, body) {
  return new Promise((resolve, reject) => {
    const raw = JSON.stringify(body);
    const req = http.request({
      hostname: '127.0.0.1', port: server.address().port, path: '/api/verify-payment', method: 'POST',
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

function mockTron(valueUsd) {
  setCustomFetcher(async (url) => {
    if (url.includes('/transactions/trc20')) {
      return { statusCode: 200, data: { data: [{ transaction_id: REAL_HASH, to: USDT_TRC20_WALLET, value: String(Math.round(valueUsd * 1e6)) }] } };
    }
    return { statusCode: 200, data: { data: [] } };
  });
}

describe('POST /api/verify-payment', () => {
  let server;
  beforeEach(async () => {
    delete process.env.DELIVERY_TEST_TOKEN;
    setCustomFetcher(null);
    await new Promise(r => { server = app.listen(0, '127.0.0.1', r); });
  });
  afterEach(async () => {
    setCustomFetcher(null);
    delete process.env.DELIVERY_TEST_TOKEN;
    await new Promise(r => server.close(r));
  });

  test('verifies a real USDT TRC20 transfer to our wallet', async () => {
    mockTron(PRICE);
    const r = await post(server, { paymentMethod: 'crypto', transactionId: REAL_HASH, network: 'usdt' });
    assert.equal(r.status, 200);
    assert.equal(r.json.verified, true);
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
