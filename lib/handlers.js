const { OWNER_EMAIL, resolveProduct, resolveVerifiedProduct } = require('./products');
const { isValidEmail, sendPurchaseDossierEmails, getConfiguredProvider } = require('./mailer');
const {
  readRawRequestBody,
  verifyDodoWebhookSignature,
  verifyWhopWebhookSignature,
  verifyDodoPayment,
  verifyWhopPayment,
  verifyDeliveryProof
} = require('./verifier');
const { reservePayment, claimWebhookEvent, isPaymentLedgerConfigured } = require('./paymentLedger');

function setCorsHeaders(res) {
  res.setHeader('Access-Control-Allow-Credentials', 'true');
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,POST');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With');
}

function buildMetadataSummary(meta) {
  if (!meta || typeof meta !== 'object') return '';
  const parts = [];
  if (meta.model) parts.push(`Model: ${meta.model}`);
  if (meta.reference) parts.push(`Reference: ${meta.reference}`);
  if (meta.summary) parts.push(String(meta.summary));
  return parts.join(' | ');
}

function isAllowedReturnUrl(urlStr) {
  if (!urlStr || typeof urlStr !== 'string') return false;
  try {
    const parsed = new URL(urlStr);
    const host = parsed.hostname.toLowerCase();
    const isLocalDevelopment = process.env.NODE_ENV !== 'production' &&
      (host === 'localhost' || host === '127.0.0.1');
    if (parsed.protocol !== 'https:' && !isLocalDevelopment) return false;
    return (
      host === 'federal216.github.io' ||
      host === 'lambospec.ai' ||
      host === 'www.lambospec.ai' ||
      host === 'lambospec-ai.vercel.app' ||
      isLocalDevelopment
    );
  } catch {
    return false;
  }
}

async function parseJsonFromRequest(req) {
  if (req.body && typeof req.body === 'object' && !Buffer.isBuffer(req.body)) {
    return { rawBody: req.rawBody || JSON.stringify(req.body), body: req.body };
  }
  const rawBody = await readRawRequestBody(req);
  const body = rawBody ? JSON.parse(rawBody) : {};
  return { rawBody, body };
}

async function handleDeliverPdf(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method Not Allowed' });

  try {
    const { body } = await parseJsonFromRequest(req);
    const {
      customerEmail,
      buyerName,
      paymentMethod,
      paymentId,
      sessionId,
      transactionId,
      network,
      summaryText,
    } = body || {};

    const requestedProduct = resolveProduct({ defaultKey: defaultProductKey });

    const proof = await verifyDeliveryProof({
      paymentMethod,
      paymentId,
      sessionId,
      transactionId,
      network,
      product: requestedProduct
    });

    if (!proof.verified) {
      return res.status(402).json({
        ok: false,
        error: proof.reason || 'Payment proof could not be verified.'
      });
    }

    const finalProduct = String(paymentMethod || '').toLowerCase() === 'crypto'
      ? (proof.amountUsd === requestedProduct.priceUsd ? requestedProduct : null)
      : resolveVerifiedProduct({
          productId: proof.productId,
          planId: proof.planId,
          amountUsd: Number(proof.totalAmountCents) / 100,
          currency: proof.currency
        });
    if (!finalProduct) {
      return res.status(402).json({ ok: false, error: 'Verified payment does not match an active product and exact USD price.' });
    }

    if (proof.customerEmail && isValidEmail(customerEmail) &&
        proof.customerEmail.trim().toLowerCase() !== customerEmail.trim().toLowerCase()) {
      return res.status(403).json({ ok: false, error: 'Delivery email must match the email on the verified payment.' });
    }
    const finalEmail = String(paymentMethod || '').toLowerCase() === 'crypto'
      ? (isValidEmail(customerEmail) ? customerEmail.trim() : null)
      : proof.customerEmail;
    if (!isValidEmail(finalEmail)) {
      return res.status(400).json({
        ok: false,
        error: 'A valid customer email address is required to deliver the PDF dossier.'
      });
    }

    const verifiedTransactionId = proof.transactionId || transactionId || paymentId || sessionId;
    try {
      await reservePayment({
        provider: String(paymentMethod || '').toLowerCase(),
        transactionId: verifiedTransactionId,
        productKey: finalProduct.productKey,
        customerEmail: finalEmail
      });
    } catch (err) {
      return res.status(err.statusCode || 503).json({ ok: false, error: err.message });
    }

    const result = await sendPurchaseDossierEmails({
      product: finalProduct,
      customerEmail: finalEmail,
      buyerName: buyerName || proof.buyerName || 'VIP Client',
      paymentMethod: paymentMethod || 'checkout',
      transactionId: verifiedTransactionId,
      amountLabel: proof.amountLabel,
      summaryText: summaryText || buildMetadataSummary(proof.metadata)
    });

    const statusCode = result.ok ? 200 : 500;
    return res.status(statusCode).json(result);
  } catch (err) {
    console.error('Deliver PDF error:', err);
    return res.status(500).json({ ok: false, error: err.message || 'Internal delivery error' });
  }
}

async function handleDodoWebhook(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method Not Allowed' });

  try {
    const { rawBody, body: event } = await parseJsonFromRequest(req);
    const webhookSecret = process.env.DODO_WEBHOOK_SECRET;

    if (!webhookSecret) {
      return res.status(503).json({ ok: false, error: 'DODO_WEBHOOK_SECRET is required to verify delivery callbacks.' });
    }
    const sigCheck = verifyDodoWebhookSignature({
      rawBody,
      headers: req.headers || {},
      secret: webhookSecret
    });
    if (!sigCheck.verified) {
      return res.status(401).json({ ok: false, error: `Invalid Dodo webhook signature: ${sigCheck.reason}` });
    }

    const eventType = String(event?.type || event?.event_type || '').toLowerCase();
    const data = event?.data || event || {};
    const status = String(data.status || '').toLowerCase();

    const isSuccessEvent =
      eventType === 'payment.succeeded' ||
      eventType === 'checkout.session.completed' ||
      (!eventType && status === 'succeeded');

    if (!isSuccessEvent) {
      return res.status(200).json({ ok: true, ignored: true, eventType: eventType || status || 'unknown' });
    }

    const paymentId = data.payment_id || data.id || null;
    const sessionId = data.session_id || data.checkout_session_id || null;

    if (!paymentId && !sessionId) {
      return res.status(400).json({ ok: false, error: 'Dodo event is missing its payment reference.' });
    }
    const apiProof = await verifyDodoPayment({ paymentId, sessionId });
    if (!apiProof.verified || apiProof.mode !== 'live') {
      return res.status(402).json({ ok: false, error: 'Dodo payment could not be verified against live payment records.' });
    }

    const product = resolveVerifiedProduct({
      productId: apiProof.productId,
      amountUsd: Number(apiProof.totalAmountCents) / 100,
      currency: apiProof.currency
    });
    if (!product) {
      return res.status(402).json({ ok: false, error: 'Verified Dodo payment does not match an active product and exact USD price.' });
    }
    const customerEmail = apiProof.customerEmail;
    if (!isValidEmail(customerEmail)) {
      return res.status(400).json({ ok: false, error: 'Verified Dodo payment has no valid customer email.' });
    }
    const txId = apiProof.transactionId || paymentId || sessionId;
    try {
      if (!(await claimWebhookEvent({ provider: 'dodo', eventId: sigCheck.webhookId }))) {
        return res.status(200).json({ ok: true, ignored: true, duplicate: true });
      }
      await reservePayment({ provider: 'dodo', transactionId: txId, productKey: product.productKey, customerEmail });
    } catch (err) {
      return res.status(err.statusCode || 503).json({ ok: false, error: err.message });
    }

    const result = await sendPurchaseDossierEmails({
      product,
      customerEmail,
      buyerName: apiProof.buyerName || 'VIP Client',
      paymentMethod: 'dodo',
      transactionId: txId,
      amountLabel: apiProof.amountLabel,
      summaryText: buildMetadataSummary(apiProof.metadata)
    });

    return res.status(result.ownerSent ? 200 : 500).json(result);
  } catch (err) {
    console.error('Dodo webhook error:', err);
    return res.status(500).json({ ok: false, error: err.message });
  }
}

async function handleWhopWebhook(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method Not Allowed' });

  try {
    const { rawBody, body: event } = await parseJsonFromRequest(req);
    const webhookSecret = process.env.WHOP_WEBHOOK_SECRET;

    if (!webhookSecret) {
      return res.status(503).json({ ok: false, error: 'WHOP_WEBHOOK_SECRET is required to verify delivery callbacks.' });
    }
    const sigCheck = verifyWhopWebhookSignature({
      rawBody,
      headers: req.headers || {},
      secret: webhookSecret
    });
    if (!sigCheck.verified || !sigCheck.webhookId) {
      return res.status(401).json({ ok: false, error: `Invalid Whop webhook signature: ${sigCheck.reason || 'missing event ID'}` });
    }

    const action = String(event?.action || event?.type || event?.event || '').toLowerCase();
    const data = event?.data || event || {};
    const validActions = ['payment.succeeded', 'invoice.paid'];

    if (action && !validActions.includes(action)) {
      return res.status(200).json({ ok: true, ignored: true, action });
    }

    const txId = data.id || data.payment_id || data.membership_id || null;

    if (!process.env.WHOP_API_KEY) {
      return res.status(503).json({ ok: false, error: 'WHOP_API_KEY is required to corroborate Whop payment events.' });
    }
    const apiProof = await verifyWhopPayment({
      paymentId: data.payment_id || (String(txId || '').startsWith('pay_') ? txId : null)
    });
    if (!apiProof.verified) {
      return res.status(402).json({ ok: false, error: 'Whop payment could not be verified against live payment records.' });
    }

    const product = resolveVerifiedProduct({
      planId: apiProof.planId,
      productId: apiProof.productId,
      amountUsd: Number(apiProof.totalAmountCents) / 100,
      currency: apiProof.currency
    });
    if (!product) {
      return res.status(402).json({ ok: false, error: 'Verified Whop payment does not match an active product and exact USD price.' });
    }
    const customerEmail = apiProof.customerEmail;
    if (!isValidEmail(customerEmail)) {
      return res.status(400).json({ ok: false, error: 'Verified Whop payment has no valid customer email.' });
    }
    const verifiedTxId = apiProof.transactionId || txId;
    try {
      if (!(await claimWebhookEvent({ provider: 'whop', eventId: sigCheck.webhookId }))) {
        return res.status(200).json({ ok: true, ignored: true, duplicate: true });
      }
      await reservePayment({ provider: 'whop', transactionId: verifiedTxId, productKey: product.productKey, customerEmail });
    } catch (err) {
      return res.status(err.statusCode || 503).json({ ok: false, error: err.message });
    }

    const result = await sendPurchaseDossierEmails({
      product,
      customerEmail,
      buyerName: apiProof.buyerName || 'Whop VIP Client',
      paymentMethod: 'whop',
      transactionId: verifiedTxId,
      amountLabel: apiProof.amountLabel,
      summaryText: ''
    });

    return res.status(result.ownerSent ? 200 : 500).json(result);
  } catch (err) {
    console.error('Whop webhook error:', err);
    return res.status(500).json({ ok: false, error: err.message });
  }
}

function handleStatus(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  const product = resolveProduct({ defaultKey: defaultProductKey });
  const provider = getConfiguredProvider();
  const ledgerConfigured = isPaymentLedgerConfigured();
  const emailConfigured = Boolean(provider);
  return res.json({
    status: 'online',
    active: true,
    service: product.brandName,
    productKey: product.productKey,
    priceUsd: product.priceUsd.toFixed(2),
    ownerEmail: OWNER_EMAIL,
    emailConfigured,
    emailProvider: provider || 'unconfigured',
    fulfillmentReady: ledgerConfigured && emailConfigured,
    gateways: {
      dodo: Boolean(process.env.DODO_PAYMENTS_LIVE_KEY && process.env.DODO_WEBHOOK_SECRET && ledgerConfigured && emailConfigured),
      whop: Boolean(process.env.WHOP_API_KEY && process.env.WHOP_WEBHOOK_SECRET && ledgerConfigured && emailConfigured),
      crypto: Boolean(ledgerConfigured && emailConfigured),
      paytr: Boolean(process.env.PAYTR_MERCHANT_ID && process.env.PAYTR_MERCHANT_KEY && process.env.PAYTR_MERCHANT_SALT && process.env.PAYTR_TEST_MODE !== '1' && ledgerConfigured && emailConfigured)
    }
  });
}

module.exports = {
  setCorsHeaders,
  isAllowedReturnUrl,
  handleDeliverPdf,
  handleDodoWebhook,
  handleWhopWebhook,
  handleStatus
};
