const https = require('https');
const { isAllowedReturnUrl } = require('../../lib/handlers');
const { getConfiguredProvider } = require('../../lib/mailer');

function createCheckoutSession(host, apiKey, productId, email, buyerName, modelName, returnUrl) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      product_cart: [{ product_id: productId, quantity: 1 }],
      customer: { email, name: buyerName },
      return_url: returnUrl,
      metadata: {
        app: 'lambospec',
        product: 'LamboSpec AI Master Supercar Dossier',
        model: modelName || 'Lamborghini',
        customer_email: email,
        timestamp: Date.now().toString()
      }
    });

    const options = {
      hostname: host,
      port: 443,
      path: '/checkouts',
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      }
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          resolve({ statusCode: res.statusCode, data: json });
        } catch (e) {
          reject(e);
        }
      });
    });

    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

module.exports = async (req, res) => {
  // CORS
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,POST');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With');

  if (req.method === 'OPTIONS') return res.status(200).end();
  if (req.method !== 'POST') return res.status(405).json({ status: 'failed', reason: 'Method Not Allowed' });

  try {
    const { email, modelName, buyerName = 'LamboSpec Buyer', returnUrl: clientReturnUrl } = req.body || {};

    if (!email || !/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]{2,}$/.test(String(email).trim())) {
      return res.status(400).json({ status: 'failed', reason: 'Email address is required.' });
    }
    const liveKey = process.env.DODO_PAYMENTS_LIVE_KEY;
    const liveProductId = process.env.DODO_LIVE_PRODUCT_ID || 'pdt_0NsdaQ7P6h6NjAauG3k4P';
    if (!liveKey || !process.env.DODO_WEBHOOK_SECRET ||
        !process.env.PAYMENT_LEDGER_REST_URL || !process.env.PAYMENT_LEDGER_REST_TOKEN ||
        !getConfiguredProvider()) {
      return res.status(503).json({ status: 'failed', reason: 'Live payment verification and fulfillment are not fully configured.' });
    }

    const returnUrl = isAllowedReturnUrl(clientReturnUrl)
      ? clientReturnUrl
      : (process.env.DODO_RETURN_URL || 'https://lambospec.ai/?payment_return=dodo');

    const mode = 'live';
    const gatewayHost = 'live.dodopayments.com';
    const apiKey = liveKey;
    const productId = liveProductId;
    let checkout;
    try {
      checkout = await createCheckoutSession(
        gatewayHost,
        apiKey,
        productId,
        email,
        buyerName,
        modelName,
        returnUrl
      );
    } catch (err) {
      console.error('Dodo checkout initialization failed:', err);
      return res.status(502).json({ status: 'failed', reason: 'Unable to initialize Dodo checkout.' });
    }

    if (checkout.statusCode >= 200 && checkout.statusCode < 300 && checkout.data.checkout_url) {
      return res.json({
        status: 'success',
        mode,
        sessionId: checkout.data.session_id,
        checkoutUrl: checkout.data.checkout_url
      });
    }

    return res.status(502).json({
      status: 'failed',
      reason: checkout.data?.message || 'Failed to create Dodo checkout session.'
    });

  } catch (err) {
    console.error('Server error on Dodo initialize:', err);
    res.status(500).json({ status: 'failed', reason: err.message });
  }
};
