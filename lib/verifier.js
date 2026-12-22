const crypto = require('crypto');
const fs = require('fs');
const os = require('os');
const path = require('path');
const https = require('https');

const USDT_TRC20_WALLET = 'TUzD8hJcCsdjPZaS1man4vLAufiqzYpKWi';
const USDC_ERC20_WALLET = '0x45824b71c98b4922723be312fa6fc8af6be0e090';
const USDT_TRC20_CONTRACT = 'TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t';
const USDC_ERC20_CONTRACT = '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48';

const CLAIMED_CRYPTO_FILE = path.join(os.tmpdir(), 'federal216_claimed_crypto_tx.json');
const claimedCryptoMemory = new Map();

let customFetcher = null;

function clearClaimedCryptoForTest() {
  claimedCryptoMemory.clear();
  try {
    if (fs.existsSync(CLAIMED_CRYPTO_FILE)) fs.unlinkSync(CLAIMED_CRYPTO_FILE);
  } catch {
    // ignore
  }
}

function setCustomFetcher(fn) {
  customFetcher = fn;
  if (fn === null) {
    // Reset ephemeral anti-replay state between isolated test runs
    clearClaimedCryptoForTest();
  }
}

function loadClaimedCryptoRecord(normHash) {
  if (claimedCryptoMemory.has(normHash)) return claimedCryptoMemory.get(normHash);
  try {
    if (fs.existsSync(CLAIMED_CRYPTO_FILE)) {
      const parsed = JSON.parse(fs.readFileSync(CLAIMED_CRYPTO_FILE, 'utf8') || '{}');
      if (parsed[normHash]) {
        claimedCryptoMemory.set(normHash, parsed[normHash]);
        return parsed[normHash];
      }
    }
  } catch {
    // ignore
  }
  return null;
}

function saveClaimedCryptoRecord(normHash, record) {
  claimedCryptoMemory.set(normHash, record);
  try {
    let parsed = {};
    if (fs.existsSync(CLAIMED_CRYPTO_FILE)) {
      parsed = JSON.parse(fs.readFileSync(CLAIMED_CRYPTO_FILE, 'utf8') || '{}');
    }
    parsed[normHash] = record;
    const keys = Object.keys(parsed);
    if (keys.length > 1000) {
      for (const oldKey of keys.slice(0, keys.length - 1000)) delete parsed[oldKey];
    }
    fs.writeFileSync(CLAIMED_CRYPTO_FILE, JSON.stringify(parsed));
  } catch {
    // non-fatal in read-only environments
  }
}

/**
 * Prevents replay attacks across products and different customer emails.
 * Allows idempotent re-verification by the same product + customer (e.g. verify -> deliver-pdf).
 */
function checkAndClaimCryptoHash({ txHash, productKey, customerEmail }) {
  const normHash = String(txHash || '').trim().toLowerCase();
  if (!normHash) return { allowed: false, reason: 'Empty transaction hash.' };

  const normProduct = productKey ? String(productKey).trim().toLowerCase() : null;
  const normEmail = customerEmail ? String(customerEmail).trim().toLowerCase() : null;

  const existing = loadClaimedCryptoRecord(normHash);
  if (existing) {
    if (existing.productKey && normProduct && existing.productKey !== normProduct) {
      return {
        allowed: false,
        reason: 'This blockchain transaction hash has already been redeemed for another product.'
      };
    }
    if (existing.customerEmail && normEmail && existing.customerEmail !== normEmail) {
      return {
        allowed: false,
        reason: 'This blockchain transaction hash has already been redeemed by another customer.'
      };
    }
    if (!existing.customerEmail && normEmail) {
      saveClaimedCryptoRecord(normHash, {
        ...existing,
        customerEmail: normEmail,
        updatedAt: Date.now()
      });
    }
    return { allowed: true };
  }

  saveClaimedCryptoRecord(normHash, {
    productKey: normProduct,
    customerEmail: normEmail,
    claimedAt: Date.now()
  });
  return { allowed: true };
}

function isCryptoTimestampFresh(txTimestampMs) {
  if (txTimestampMs === undefined || txTimestampMs === null) return true;
  const ts = typeof txTimestampMs === 'number' ? txTimestampMs : Date.parse(String(txTimestampMs));
  if (Number.isNaN(ts) || ts <= 0) return true;
  const maxAgeHours = Math.max(1, Number(process.env.CRYPTO_MAX_AGE_HOURS || 72));
  const maxAgeMs = maxAgeHours * 60 * 60 * 1000;
  return (Date.now() - ts) <= maxAgeMs;
}

function getJsonHttps(urlStr, headers = {}) {
  if (customFetcher) {
    return customFetcher(urlStr, headers);
  }
  return new Promise((resolve, reject) => {
    const parsed = new URL(urlStr);
    const req = https.request({
      hostname: parsed.hostname,
      port: parsed.port || 443,
      path: `${parsed.pathname}${parsed.search}`,
      method: 'GET',
      headers: {
        'User-Agent': 'Federal216-Delivery-Verifier/1.1',
        Accept: 'application/json',
        ...headers
      }
    }, (res) => {
      let raw = '';
      res.on('data', chunk => { raw += chunk; });
      res.on('end', () => {
        let data = null;
        try { data = JSON.parse(raw || '{}'); } catch { data = { raw }; }
        resolve({ statusCode: res.statusCode, data });
      });
    });
    req.on('error', reject);
    req.end();
  });
}

function readRawRequestBody(req) {
  if (typeof req.rawBody === 'string') return Promise.resolve(req.rawBody);
  if (Buffer.isBuffer(req.rawBody)) return Promise.resolve(req.rawBody.toString('utf8'));
  if (typeof req.body === 'string') return Promise.resolve(req.body);
  if (req.body && typeof req.body === 'object' && Object.keys(req.body).length > 0) {
    return Promise.resolve(JSON.stringify(req.body));
  }
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', chunk => { raw += chunk; });
    req.on('end', () => resolve(raw));
    req.on('error', reject);
  });
}

function safeTimingEqual(a, b) {
  const bufA = Buffer.from(String(a));
  const bufB = Buffer.from(String(b));
  if (bufA.length !== bufB.length) return false;
  return crypto.timingSafeEqual(bufA, bufB);
}

function getHeaderCaseInsensitive(headers, name) {
  if (!headers || typeof headers !== 'object') return undefined;
  if (headers[name] !== undefined) return headers[name];
  const target = name.toLowerCase();
  for (const key of Object.keys(headers)) {
    if (key.toLowerCase() === target) return headers[key];
  }
  return undefined;
}

function verifyStandardWebhookHmac({ rawBody, webhookId, webhookTs, webhookSig, candidateKeys }) {
  if (!webhookId || !webhookTs || !webhookSig) {
    return { verified: false, reason: 'missing_signature_headers' };
  }
  const signedContent = `${webhookId}.${webhookTs}.${rawBody}`;
  const parts = String(webhookSig).split(/\s+/).filter(Boolean);
  for (const keyBytes of candidateKeys) {
    const expected = crypto.createHmac('sha256', keyBytes).update(signedContent).digest('base64');
    for (const part of parts) {
      const commaIdx = part.indexOf(',');
      const sig = commaIdx >= 0 ? part.slice(commaIdx + 1).trim() : part.trim();
      if (sig && safeTimingEqual(sig, expected)) {
        return { verified: true };
      }
    }
  }
  return { verified: false, reason: 'signature_mismatch' };
}

function verifyDodoWebhookSignature({ rawBody, headers, secret }) {
  if (!secret) return { verified: false, reason: 'no_secret' };
  const webhookId = getHeaderCaseInsensitive(headers, 'webhook-id');
  const webhookTs = getHeaderCaseInsensitive(headers, 'webhook-timestamp');
  const webhookSig = getHeaderCaseInsensitive(headers, 'webhook-signature');
  const cleanSecret = secret.startsWith('whsec_') ? secret.slice(6) : secret;
  return verifyStandardWebhookHmac({
    rawBody,
    webhookId,
    webhookTs,
    webhookSig,
    candidateKeys: [Buffer.from(cleanSecret, 'base64')]
  });
}

function verifyWhopWebhookSignature({ rawBody, headers, secret }) {
  if (!secret) return { verified: false, reason: 'no_secret' };
  const webhookId = getHeaderCaseInsensitive(headers, 'webhook-id');
  const webhookTs = getHeaderCaseInsensitive(headers, 'webhook-timestamp');
  const stdSig = getHeaderCaseInsensitive(headers, 'webhook-signature');

  if (webhookId && webhookTs && stdSig) {
    const candidateKeys = [Buffer.from(secret, 'utf8')];
    if (secret.startsWith('whsec_')) {
      candidateKeys.push(Buffer.from(secret.slice(6), 'base64'));
    }
    return verifyStandardWebhookHmac({
      rawBody,
      webhookId,
      webhookTs,
      webhookSig: stdSig,
      candidateKeys
    });
  }

  const sigHeader =
    getHeaderCaseInsensitive(headers, 'x-whop-signature') ||
    getHeaderCaseInsensitive(headers, 'whop-signature') ||
    stdSig;
  if (!sigHeader) return { verified: false, reason: 'missing_whop_signature' };

  const hexDigest = crypto.createHmac('sha256', secret).update(rawBody).digest('hex');
  const b64Digest = crypto.createHmac('sha256', secret).update(rawBody).digest('base64');

  const candidates = String(sigHeader)
    .split(/[,\s]+/)
    .map(s => s.replace(/^sha256=/i, '').replace(/^v1=/i, '').trim())
    .filter(Boolean);

  for (const cand of candidates) {
    if (safeTimingEqual(cand, hexDigest) || safeTimingEqual(cand, b64Digest)) {
      return { verified: true };
    }
  }
  return { verified: false, reason: 'signature_mismatch' };
}

async function verifyDodoPayment({ paymentId, sessionId }) {
  const hosts = [
    { host: 'live.dodopayments.com', key: (process.env.DODO_PAYMENTS_LIVE_KEY || '').trim(), mode: 'live' },
    { host: 'test.dodopayments.com', key: (process.env.DODO_PAYMENTS_TEST_KEY || '').trim(), mode: 'test' }
  ];

  for (const { host, key, mode } of hosts) {
    if (!key) continue;
    if (paymentId) {
      try {
        const res = await getJsonHttps(`https://${host}/payments/${encodeURIComponent(paymentId)}`, {
          Authorization: `Bearer ${key}`
        });
        if (res.statusCode >= 200 && res.statusCode < 300 && res.data) {
          const st = String(res.data.status || '').toLowerCase();
          if (st === 'succeeded' || st === 'paid' || st === 'completed') {
            return {
              verified: true,
              mode,
              transactionId: res.data.payment_id || paymentId,
              customerEmail: res.data.customer?.email || null,
              buyerName: res.data.customer?.name || null,
              productId: res.data.product_cart?.[0]?.product_id || null,
              metadata: res.data.metadata || {},
              totalAmountCents: res.data.total_amount ?? null,
              amountLabel: res.data.total_amount
                ? `${(Number(res.data.total_amount) / 100).toFixed(2)} ${res.data.currency || 'USD'}`
                : null
            };
          }
        }
      } catch {
        // Try next mode
      }
    }

    if (sessionId) {
      try {
        const res = await getJsonHttps(`https://${host}/checkouts/${encodeURIComponent(sessionId)}`, {
          Authorization: `Bearer ${key}`
        });
        if (res.statusCode >= 200 && res.statusCode < 300 && res.data) {
          const payStatus = String(res.data.payment_status || res.data.status || '').toLowerCase();
          if (res.data.payment_id) {
            const nested = await verifyDodoPayment({ paymentId: res.data.payment_id });
            if (nested.verified) return nested;
          }
          if (payStatus === 'succeeded' || payStatus === 'paid' || payStatus === 'completed') {
            return {
              verified: true,
              mode,
              transactionId: res.data.payment_id || res.data.session_id || sessionId,
              customerEmail: res.data.customer_email || res.data.customer?.email || null,
              buyerName: res.data.customer_name || res.data.customer?.name || null,
              productId: res.data.product_cart?.[0]?.product_id || null,
              metadata: res.data.metadata || {}
            };
          }
        }
      } catch {
        // Try next mode
      }
    }
  }

  return { verified: false, reason: 'Dodo payment not found or not succeeded.' };
}

async function verifyWhopPayment({ paymentId, membershipId }) {
  const apiKey = process.env.WHOP_API_KEY;
  if (!apiKey) {
    return { verified: false, reason: 'WHOP_API_KEY not configured on server; Whop webhook handles automatic delivery.' };
  }
  const targetId = paymentId || membershipId;
  if (!targetId) return { verified: false, reason: 'Missing Whop payment/membership ID.' };

  const endpoints = paymentId
    ? [
        `https://api.whop.com/api/v5/company/payments/${encodeURIComponent(paymentId)}`,
        `https://api.whop.com/api/v1/payments/${encodeURIComponent(paymentId)}`
      ]
    : [
        `https://api.whop.com/api/v5/company/memberships/${encodeURIComponent(membershipId)}`,
        `https://api.whop.com/api/v1/memberships/${encodeURIComponent(membershipId)}`
      ];

  for (const url of endpoints) {
    try {
      const res = await getJsonHttps(url, { Authorization: `Bearer ${apiKey}` });
      if (res.statusCode >= 200 && res.statusCode < 300 && res.data) {
        const d = res.data.data || res.data;
        const valid = Boolean(d.valid) || ['paid', 'succeeded', 'active', 'completed'].includes(
          String(d.status || d.substatus || '').toLowerCase()
        );
        if (valid) {
          return {
            verified: true,
            transactionId: d.id || targetId,
            customerEmail: d.user?.email || d.member?.email || d.customer_email || d.email || null,
            buyerName: d.user?.name || d.user?.username || d.member?.name || null,
            planId: d.plan_id || d.plan?.id || null
          };
        }
      }
    } catch {
      // ignore
    }
  }

  return { verified: false, reason: 'Whop payment/membership not verified.' };
}

async function verifyCryptoTransaction({ network, txHash, minUsd = 70, productKey = null, customerEmail = null }) {
  const cleanHash = String(txHash || '').trim();
  if (!/^(0x)?[a-fA-F0-9]{16,128}$/.test(cleanHash)) {
    return { verified: false, reason: 'Invalid blockchain transaction hash format.' };
  }

  const net = String(network || '').toLowerCase();
  const isUsdc = net.includes('usdc') || net.includes('erc20') || cleanHash.startsWith('0x');

  if (!isUsdc) {
    // USDT TRC20 verification via TronGrid
    try {
      const accUrl = `https://api.trongrid.io/v1/accounts/${USDT_TRC20_WALLET}/transactions/trc20?limit=40&contract_address=${USDT_TRC20_CONTRACT}&only_to=true&order_by=block_timestamp,desc`;
      const res = await getJsonHttps(accUrl);
      const list = res?.data?.data || [];
      const match = list.find(tx =>
        String(tx.transaction_id || '').toLowerCase() === cleanHash.toLowerCase() &&
        String(tx.to || '').toLowerCase() === USDT_TRC20_WALLET.toLowerCase()
      );
      if (match) {
        if (match.contract_ret && String(match.contract_ret).toUpperCase() !== 'SUCCESS') {
          return { verified: false, reason: `TRC20 transaction failed on-chain (${match.contract_ret}).` };
        }
        if (!isCryptoTimestampFresh(match.block_timestamp)) {
          return { verified: false, reason: 'TRC20 transaction is too old to redeem for a new order. Contact support if needed.' };
        }
        const amount = parseInt(match.value, 10) / 1e6;
        if (amount >= minUsd - 0.5) {
          const claim = checkAndClaimCryptoHash({ txHash: match.transaction_id, productKey, customerEmail });
          if (!claim.allowed) return { verified: false, reason: claim.reason };
          return {
            verified: true,
            network: 'USDT TRC20',
            transactionId: match.transaction_id,
            amountLabel: `${amount.toFixed(2)} USDT (TRC20)`
          };
        }
        return { verified: false, reason: `USDT amount (${amount.toFixed(2)}) is below required $${minUsd}.` };
      }

      // Fallback: direct transaction events lookup
      const txUrl = `https://api.trongrid.io/v1/transactions/${encodeURIComponent(cleanHash)}/events`;
      const evRes = await getJsonHttps(txUrl);
      const events = evRes?.data?.data || [];
      for (const ev of events) {
        if (
          String(ev.contract_address || '').toLowerCase() === USDT_TRC20_CONTRACT.toLowerCase() &&
          ev.event_name === 'Transfer' &&
          String(ev.result?.to || '').toLowerCase() === USDT_TRC20_WALLET.toLowerCase()
        ) {
          if (ev._unconfirmed === true || (ev.contract_ret && String(ev.contract_ret).toUpperCase() !== 'SUCCESS')) {
            return { verified: false, reason: 'TRC20 transaction is unconfirmed or reverted.' };
          }
          if (!isCryptoTimestampFresh(ev.block_timestamp)) {
            return { verified: false, reason: 'TRC20 transaction is too old to redeem for a new order. Contact support if needed.' };
          }
          const amount = parseInt(ev.result.value, 10) / 1e6;
          if (amount >= minUsd - 0.5) {
            const claim = checkAndClaimCryptoHash({ txHash: cleanHash, productKey, customerEmail });
            if (!claim.allowed) return { verified: false, reason: claim.reason };
            return {
              verified: true,
              network: 'USDT TRC20',
              transactionId: cleanHash,
              amountLabel: `${amount.toFixed(2)} USDT (TRC20)`
            };
          }
        }
      }
      return { verified: false, reason: 'TRC20 USDT transaction not found on-chain for our receiving wallet.' };
    } catch (err) {
      return { verified: false, reason: `TRC20 verification lookup unavailable: ${err.message}` };
    }
  }

  // USDC ERC20 verification via Blockscout
  try {
    const txTransfersUrl = `https://eth.blockscout.com/api/v2/transactions/${encodeURIComponent(cleanHash)}/token-transfers`;
    const res = await getJsonHttps(txTransfersUrl);
    const items = res?.data?.items || [];
    for (const item of items) {
      const isUsdcToken = String(item.token?.address_hash || '').toLowerCase() === USDC_ERC20_CONTRACT.toLowerCase();
      const isOurWallet = String(item.to?.hash || '').toLowerCase() === USDC_ERC20_WALLET.toLowerCase();
      if (isUsdcToken && isOurWallet && item.total) {
        const txStatus = String(item.status || item.tx_status || item.result || '').toLowerCase();
        if (txStatus === 'error' || txStatus === 'failed' || txStatus === 'reverted') {
          return { verified: false, reason: `ERC20 transaction failed on-chain (${txStatus}).` };
        }
        if (!isCryptoTimestampFresh(item.timestamp)) {
          return { verified: false, reason: 'ERC20 transaction is too old to redeem for a new order. Contact support if needed.' };
        }
        const decimals = parseInt(item.total.decimals || '6', 10);
        const amount = parseFloat(item.total.value) / Math.pow(10, decimals);
        if (amount >= minUsd - 0.5) {
          const claim = checkAndClaimCryptoHash({ txHash: cleanHash, productKey, customerEmail });
          if (!claim.allowed) return { verified: false, reason: claim.reason };
          return {
            verified: true,
            network: 'USDC ERC20',
            transactionId: cleanHash,
            amountLabel: `${amount.toFixed(2)} USDC (ERC20)`
          };
        }
        return { verified: false, reason: `USDC amount (${amount.toFixed(2)}) is below required $${minUsd}.` };
      }
    }

    return { verified: false, reason: 'ERC20 USDC transaction not found on-chain for our receiving wallet.' };
  } catch (err) {
    return { verified: false, reason: `ERC20 verification lookup unavailable: ${err.message}` };
  }
}

async function verifyDeliveryProof({ paymentMethod, paymentId, sessionId, transactionId, network, testToken, product, customerEmail }) {
  const allowTestToken = process.env.NODE_ENV !== 'production' || process.env.ALLOW_PROD_DELIVERY_TEST === '1';
  if (allowTestToken && testToken && process.env.DELIVERY_TEST_TOKEN && safeTimingEqual(testToken, process.env.DELIVERY_TEST_TOKEN)) {
    return {
      verified: true,
      transactionId: transactionId || `TEST-${Date.now()}`,
      amountLabel: `$${product.priceUsd.toFixed(2)} USD (Test)`
    };
  }

  const method = String(paymentMethod || '').toLowerCase();
  if (method === 'dodo') {
    return verifyDodoPayment({ paymentId: paymentId || transactionId, sessionId });
  }
  if (method === 'crypto') {
    return verifyCryptoTransaction({
      network: network || 'usdt',
      txHash: transactionId,
      minUsd: product.priceUsd,
      productKey: product?.productKey || null,
      customerEmail: customerEmail || null
    });
  }
  if (method === 'whop') {
    return verifyWhopPayment({ paymentId: paymentId || transactionId, membershipId: sessionId });
  }

  return { verified: false, reason: 'Unsupported or unverified payment method.' };
}

module.exports = {
  USDT_TRC20_WALLET,
  USDC_ERC20_WALLET,
  USDT_TRC20_CONTRACT,
  USDC_ERC20_CONTRACT,
  setCustomFetcher,
  clearClaimedCryptoForTest,
  readRawRequestBody,
  verifyDodoWebhookSignature,
  verifyWhopWebhookSignature,
  verifyDodoPayment,
  verifyWhopPayment,
  verifyCryptoTransaction,
  verifyDeliveryProof
};
