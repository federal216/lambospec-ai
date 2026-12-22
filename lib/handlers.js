const fs = require('fs');
const os = require('os');
const path = require('path');
const nodemailer = require('nodemailer');
const { OWNER_EMAIL, normalizeProductKey, resolveProduct } = require('./products');
const { isValidEmail, sendPurchaseDossierEmails, getConfiguredProvider } = require('./mailer');
const {
  readRawRequestBody,
  verifyDodoWebhookSignature,
  verifyWhopWebhookSignature,
  verifyDodoPayment,
  verifyWhopPayment,
  verifyDeliveryProof
} = require('./verifier');

const WAITLIST_FILE = path.join(os.tmpdir(), 'federal216_waitlist.json');
const waitlistRateMap = new Map();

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
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') return false;
    const host = parsed.hostname.toLowerCase();
    return (
      host === 'federal216.github.io' ||
      host === 'hseenglish.app' ||
      host === 'localhost' ||
      host === '127.0.0.1' ||
      host.endsWith('.vercel.app') ||
      host.endsWith('lambospec.ai') ||
      host.endsWith('cabinetscan.ai') ||
      host.endsWith('chronospec.ai')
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
      productKey,
      customerEmail,
      buyerName,
      paymentMethod,
      paymentId,
      sessionId,
      transactionId,
      network,
      pdfBase64,
      filename,
      summaryText,
      testToken
    } = body || {};

    const product = resolveProduct({ productKey, defaultKey: defaultProductKey });

    const proof = await verifyDeliveryProof({
      paymentMethod,
      paymentId,
      sessionId,
      transactionId,
      network,
      testToken,
      product,
      customerEmail
    });

    if (!proof.verified) {
      return res.status(402).json({
        ok: false,
        error: proof.reason || 'Payment proof could not be verified.'
      });
    }

    const finalProduct = proof.productId || proof.planId || proof.metadata
      ? resolveProduct({
          productKey,
          productId: proof.productId,
          planId: proof.planId,
          metadata: proof.metadata,
          defaultKey: product.productKey
        })
      : product;

    const finalEmail = isValidEmail(customerEmail) ? customerEmail.trim() : proof.customerEmail;
    if (!isValidEmail(finalEmail)) {
      return res.status(400).json({
        ok: false,
        error: 'A valid customer email address is required to deliver the PDF dossier.'
      });
    }

    const result = await sendPurchaseDossierEmails({
      product: finalProduct,
      customerEmail: finalEmail,
      buyerName: buyerName || proof.buyerName || 'VIP Client',
      paymentMethod: paymentMethod || 'checkout',
      transactionId: proof.transactionId || transactionId || paymentId || sessionId || `TXN-${Date.now()}`,
      amountLabel: proof.amountLabel,
      pdfBase64,
      filename,
      summaryText: summaryText || buildMetadataSummary(proof.metadata)
    });

    const statusCode = result.ok ? 200 : 500;
    return res.status(statusCode).json(result);
  } catch (err) {
    console.error('Deliver PDF error:', err);
    return res.status(500).json({ ok: false, error: err.message || 'Internal delivery error' });
  }
}

async function handleVerifyPayment(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, verified: false, error: 'Method Not Allowed' });

  try {
    const { body } = await parseJsonFromRequest(req);
    const { productKey, paymentMethod, paymentId, sessionId, transactionId, network, customerEmail } = body || {};
    const product = resolveProduct({ productKey, defaultKey: defaultProductKey });

    // testToken is deliberately not accepted here: this endpoint only verifies real payments.
    const proof = await verifyDeliveryProof({
      paymentMethod,
      paymentId,
      sessionId,
      transactionId,
      network,
      product,
      customerEmail
    });

    if (!proof.verified) {
      return res.status(402).json({
        ok: false,
        verified: false,
        error: proof.reason || 'Payment proof could not be verified.'
      });
    }
    return res.json({
      ok: true,
      verified: true,
      network: proof.network || null,
      amountLabel: proof.amountLabel || null
    });
  } catch (err) {
    console.error('Verify payment error:', err);
    return res.status(500).json({ ok: false, verified: false, error: 'Verification error.' });
  }
}

async function handleDodoWebhook(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method Not Allowed' });

  try {
    const { rawBody, body: event } = await parseJsonFromRequest(req);
    const webhookSecret = process.env.DODO_WEBHOOK_SECRET;

    if (webhookSecret) {
      const sigCheck = verifyDodoWebhookSignature({
        rawBody,
        headers: req.headers || {},
        secret: webhookSecret
      });
      if (!sigCheck.verified) {
        return res.status(401).json({ ok: false, error: `Invalid Dodo webhook signature: ${sigCheck.reason}` });
      }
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

    let apiProof = { verified: false };
    if (paymentId || sessionId) {
      apiProof = await verifyDodoPayment({ paymentId, sessionId });
    }

    if (!webhookSecret && !apiProof.verified) {
      return res.status(401).json({
        ok: false,
        error: 'Unverified Dodo webhook: set DODO_WEBHOOK_SECRET or send a valid payment_id.'
      });
    }

    const metadata = { ...(data.metadata || {}), ...(apiProof.metadata || {}) };
    const rawTotal = apiProof.totalAmountCents ?? data.total_amount;
    const amountUsd = rawTotal ? Number(rawTotal) / 100 : undefined;
    const product = resolveProduct({
      productId: apiProof.productId || data.product_cart?.[0]?.product_id,
      metadata,
      amountUsd,
      defaultKey: defaultProductKey
    });

    const customerEmail = apiProof.customerEmail || data.customer?.email || null;
    const buyerName = apiProof.buyerName || data.customer?.name || 'VIP Client';
    const txId = apiProof.transactionId || paymentId || sessionId || `DODO-${Date.now()}`;
    const amountLabel = apiProof.amountLabel || (
      data.total_amount ? `${(Number(data.total_amount) / 100).toFixed(2)} ${data.currency || 'USD'}` : null
    );

    const result = await sendPurchaseDossierEmails({
      product,
      customerEmail,
      buyerName,
      paymentMethod: 'dodo',
      transactionId: txId,
      amountLabel,
      summaryText: buildMetadataSummary(metadata)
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

    if (webhookSecret) {
      const sigCheck = verifyWhopWebhookSignature({
        rawBody,
        headers: req.headers || {},
        secret: webhookSecret
      });
      if (!sigCheck.verified) {
        return res.status(401).json({ ok: false, error: `Invalid Whop webhook signature: ${sigCheck.reason}` });
      }
    }

    const action = String(event?.action || event?.type || event?.event || '').toLowerCase();
    const data = event?.data || event || {};
    const validActions = ['payment.succeeded', 'membership.went_valid', 'membership.activated', 'invoice.paid'];

    if (!action) {
      return res.status(400).json({ ok: false, error: 'Missing Whop event type.' });
    }
    if (!validActions.includes(action)) {
      return res.status(200).json({ ok: true, ignored: true, action });
    }

    const txId = data.id || data.payment_id || data.membership_id || null;
    if (!txId) {
      return res.status(400).json({ ok: false, error: 'Missing Whop transaction or membership ID.' });
    }

    let apiProof = { verified: false };
    if (!webhookSecret) {
      if (!process.env.WHOP_API_KEY) {
        return res.status(503).json({
          ok: false,
          error: 'WHOP_WEBHOOK_SECRET or WHOP_API_KEY must be configured to verify Whop webhooks.'
        });
      }
      apiProof = await verifyWhopPayment({
        paymentId: data.payment_id || (String(txId || '').startsWith('pay_') ? txId : null),
        membershipId: data.membership_id || (String(txId || '').startsWith('mem_') ? txId : null)
      });
      if (!apiProof.verified) {
        return res.status(401).json({ ok: false, error: 'Unverified Whop event.' });
      }
    }

    const lineItem = Array.isArray(data.line_items) ? data.line_items[0] : null;
    const customerEmail =
      apiProof.customerEmail ||
      data.customer_email ||
      data.user?.email ||
      data.email ||
      data.customer?.email ||
      data.member?.email ||
      data.receipt_email ||
      null;
    const buyerName =
      apiProof.buyerName ||
      data.user?.name ||
      data.user?.username ||
      data.customer_name ||
      data.customer?.name ||
      'Whop VIP Client';

    const amountObj =
      data.usd_total ||
      data.total ||
      data.amount_charged ||
      data.final_amount ||
      data.subtotal ||
      data.amount ||
      lineItem?.subtotal;
    let whopAmountUsd;
    if (amountObj && typeof amountObj === 'object' && amountObj.amount !== undefined) {
      const parsed = Number(amountObj.amount);
      if (!Number.isNaN(parsed)) whopAmountUsd = !String(amountObj.amount).includes('.') && parsed > 500 ? parsed / 100 : parsed;
    } else if (amountObj !== undefined && amountObj !== null) {
      const rawStr = String(amountObj);
      const parsed = Number(rawStr);
      if (!Number.isNaN(parsed)) {
        whopAmountUsd = !rawStr.includes('.') && parsed > 500 ? parsed / 100 : parsed;
      }
    }

    const whopTitleKey =
      normalizeProductKey(data.product?.slug) ||
      normalizeProductKey(data.product?.title) ||
      normalizeProductKey(lineItem?.product_title) ||
      normalizeProductKey(lineItem?.label) ||
      normalizeProductKey(data.product_name) ||
      normalizeProductKey(data.plan?.name);

    const product = resolveProduct({
      productKey: whopTitleKey,
      planId: apiProof.planId || data.variant_id || data.plan_id || data.plan?.id,
      productId: data.product_id || data.product?.id || lineItem?.product_id,
      metadata: data.metadata,
      amountUsd: whopAmountUsd,
      defaultKey: defaultProductKey
    });

    const currency = String(data.currency || data.total?.currency || 'USD').toUpperCase();
    const amountLabel = whopAmountUsd
      ? `$${whopAmountUsd.toFixed(2)} ${currency}`
      : null;

    const result = await sendPurchaseDossierEmails({
      product,
      customerEmail,
      buyerName,
      paymentMethod: 'whop',
      transactionId: txId || `WHOP-${Date.now()}`,
      amountLabel,
      summaryText: buildMetadataSummary(data.metadata)
    });

    return res.status(result.ownerSent ? 200 : 500).json(result);
  } catch (err) {
    console.error('Whop webhook error:', err);
    return res.status(500).json({ ok: false, error: err.message });
  }
}

async function handleWaitlist(req, res) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'Method Not Allowed' });

  try {
    const ip = String(req.headers['x-forwarded-for'] || req.socket?.remoteAddress || 'unknown').split(',')[0].trim();
    const now = Date.now();
    const recent = (waitlistRateMap.get(ip) || []).filter(ts => now - ts < 60 * 60 * 1000);
    if (recent.length >= 10) {
      return res.status(429).json({ ok: false, error: 'Too many waitlist submissions. Please try again later.' });
    }
    recent.push(now);
    waitlistRateMap.set(ip, recent);

    const { body } = await parseJsonFromRequest(req);
    const email = String(body?.email || '').trim();
    const platform = String(body?.platform || 'Apple App Store').trim().slice(0, 64);
    const source = String(body?.source || 'hseenglish.app').trim().slice(0, 80);

    if (!isValidEmail(email)) {
      return res.status(400).json({ ok: false, error: 'Please enter a valid email address.' });
    }

    try {
      let existing = [];
      if (fs.existsSync(WAITLIST_FILE)) {
        existing = JSON.parse(fs.readFileSync(WAITLIST_FILE, 'utf8') || '[]');
      }
      if (!existing.some(e => String(e.email).toLowerCase() === email.toLowerCase())) {
        existing.push({ email, platform, source, createdAt: new Date().toISOString() });
        if (existing.length > 1000) existing = existing.slice(-1000);
        fs.writeFileSync(WAITLIST_FILE, JSON.stringify(existing, null, 2));
      }
    } catch {
      // Non-fatal in read-only environments
    }

    let notified = false;
    const provider = getConfiguredProvider();
    if (provider === 'smtp' && (process.env.GMAIL_APP_PASSWORD || process.env.SMTP_PASS)) {
      try {
        const host = process.env.SMTP_HOST || 'smtp.gmail.com';
        const port = parseInt(process.env.SMTP_PORT || '465', 10);
        const user = (process.env.SMTP_USER || OWNER_EMAIL).trim();
        const pass = (process.env.GMAIL_APP_PASSWORD || process.env.SMTP_PASS || '').replace(/\s+/g, '');
        const transporter = nodemailer.createTransport({ host, port, secure: port === 465, auth: { user, pass } });
        await transporter.sendMail({
          from: process.env.EMAIL_FROM || `HSE English Waitlist <${user}>`,
          to: 'hseenglishdestek@gmail.com',
          cc: OWNER_EMAIL,
          replyTo: email,
          subject: `[HSE English Waitlist] Yeni Bildirim Kaydı (${platform}): ${email}`,
          text: `Yeni mağaza bildirim kaydı:\nE-posta: ${email}\nPlatform: ${platform}\nKaynak: ${source}\nTarih: ${new Date().toISOString()}`
        });
        notified = true;
      } catch (mailErr) {
        console.warn('Waitlist notification email warning:', mailErr.message);
      }
    }

    return res.status(200).json({ ok: true, saved: true, notified });
  } catch (err) {
    console.error('Waitlist handler error:', err);
    return res.status(500).json({ ok: false, error: 'Could not save waitlist registration.' });
  }
}

function handleStatus(req, res, { defaultProductKey }) {
  setCorsHeaders(res);
  if (req.method === 'OPTIONS') return res.status(200).end();
  const product = resolveProduct({ defaultKey: defaultProductKey });
  const provider = getConfiguredProvider();
  return res.json({
    status: 'online',
    active: true,
    service: product.brandName,
    productKey: product.productKey,
    priceUsd: product.priceUsd.toFixed(2),
    ownerEmail: OWNER_EMAIL,
    emailConfigured: Boolean(provider),
    emailProvider: provider || 'unconfigured',
    gateways: {
      dodo: true,
      whop: true,
      crypto: true,
      paytr: product.productKey === 'lambospec'
    }
  });
}

module.exports = {
  setCorsHeaders,
  isAllowedReturnUrl,
  handleDeliverPdf,
  handleVerifyPayment,
  handleDodoWebhook,
  handleWhopWebhook,
  handleWaitlist,
  handleStatus
};
