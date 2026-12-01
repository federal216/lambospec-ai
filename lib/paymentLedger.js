const crypto = require('crypto');

const RETENTION_SECONDS = 60 * 60 * 24 * 365;
let testAdapter = null;

class PaymentLedgerUnavailableError extends Error {
  constructor() {
    super('Durable payment ledger is not configured; fulfillment is disabled.');
    this.name = 'PaymentLedgerUnavailableError';
    this.statusCode = 503;
  }
}

class PaymentReplayError extends Error {
  constructor() {
    super('This payment reference is already bound to another order.');
    this.name = 'PaymentReplayError';
    this.statusCode = 409;
  }
}

function setPaymentLedgerAdapterForTest(adapter) {
  testAdapter = adapter;
}

function getLedgerConfig() {
  const baseUrl = process.env.PAYMENT_LEDGER_REST_URL;
  const token = process.env.PAYMENT_LEDGER_REST_TOKEN;
  if (!baseUrl || !token) throw new PaymentLedgerUnavailableError();
  return { baseUrl: baseUrl.replace(/\/+$/, ''), token };
}

function isPaymentLedgerConfigured() {
  return Boolean(process.env.PAYMENT_LEDGER_REST_URL && process.env.PAYMENT_LEDGER_REST_TOKEN);
}

async function ledgerRequest(command, key, value) {
  if (testAdapter) return testAdapter(command, key, value);

  const { baseUrl, token } = getLedgerConfig();
  const path = command === 'get'
    ? `/get/${encodeURIComponent(key)}`
    : `/set/${encodeURIComponent(key)}/${encodeURIComponent(value)}?nx=true&ex=${RETENTION_SECONDS}`;
  const response = await fetch(`${baseUrl}${path}`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  if (!response.ok) throw new Error(`Payment ledger request failed (${response.status}).`);
  const result = await response.json();
  return result.result;
}

function ledgerKey(kind, provider, reference) {
  const digest = crypto.createHash('sha256')
    .update(`${String(provider).toLowerCase()}:${String(reference).trim().toLowerCase()}`)
    .digest('hex');
  return `lambospec:${kind}:${digest}`;
}

async function reservePayment({ provider, transactionId, productKey, customerEmail }) {
  if (!transactionId || !productKey || !customerEmail) {
    throw new Error('Verified payment reference, product, and customer email are required.');
  }
  const key = ledgerKey('payment', provider, transactionId);
  const binding = JSON.stringify({
    provider: String(provider),
    productKey: String(productKey),
    customerEmail: String(customerEmail).trim().toLowerCase()
  });
  const created = await ledgerRequest('set', key, binding);
  if (created === 'OK') return { replay: false };

  const prior = await ledgerRequest('get', key);
  if (prior === binding) return { replay: true };
  throw new PaymentReplayError();
}

async function claimWebhookEvent({ provider, eventId }) {
  if (!eventId) throw new Error('Signed webhook event ID is required.');
  const key = ledgerKey('event', provider, eventId);
  return (await ledgerRequest('set', key, 'processed')) === 'OK';
}

module.exports = {
  PaymentLedgerUnavailableError,
  PaymentReplayError,
  setPaymentLedgerAdapterForTest,
  isPaymentLedgerConfigured,
  reservePayment,
  claimWebhookEvent
};
