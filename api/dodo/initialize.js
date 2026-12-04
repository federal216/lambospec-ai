const https = require('https');
const { isAllowedReturnUrl } = require('../../lib/handlers');

const LIVE_API_KEY = (process.env.DODO_PAYMENTS_LIVE_KEY || '').trim();
const LIVE_PRODUCT_ID = (process.env.DODO_LIVE_PRODUCT_ID || 'pdt_0NsdaQ7P6h6NjAauG3k4P').trim();
const KNOWN_WRONG_PRODUCT_IDS = new Set([
  'pdt_0Nt8pf2pUKLY9JcqXiaZo',
  'pdt_0Nt8pf7gAIjVRhPBRuTPL'
]);

const TEST_API_KEY = process.env.DODO_PAYMENTS_TEST_KEY || '';
const TEST_PRODUCT_ID = process.env.DODO_TEST_PRODUCT_ID || 'pdt_0NsdXpb0AXJ8AeTfGANYe';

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

  if (!LIVE_API_KEY || !LIVE_PRODUCT_ID || KNOWN_WRONG_PRODUCT_IDS.has(LIVE_PRODUCT_ID)) {
    return res.status(503).json({
      status: 'failed',
      reason: 'LamboSpec live Dodo product is not configured correctly.'
    });
  }

  try {
    const { email, modelName, buyerName = 'VIP Collector', returnUrl: clientReturnUrl } = req.body || {};

    if (!email) {
      return res.status(400).json({ status: 'failed', reason: 'Email address is required.' });
    }

    const host = req.headers['x-forwarded-host'] || req.headers.host || 'lambospec.ai';
    const protocol = req.headers['x-forwarded-proto'] || 'https';
    const returnUrl = isAllowedReturnUrl(clientReturnUrl)
      ? clientReturnUrl
      : (process.env.DODO_RETURN_URL || `${protocol}://${host}/?payment_success=true&dodo_paid=true`);

    // 1. First attempt: Live Mode API
    let liveResult = null;
    if (LIVE_API_KEY) {
      try {
        liveResult = await createCheckoutSession(
          'live.dodopayments.com',
          LIVE_API_KEY,
          LIVE_PRODUCT_ID,
          email,
          buyerName,
          modelName,
          returnUrl
        );
      } catch (err) {
        console.warn('Live mode request network error:', err.message);
      }
    }

    if (liveResult && liveResult.statusCode >= 200 && liveResult.statusCode < 300 && liveResult.data.checkout_url) {
      console.log('✅ Live Dodo Payments Checkout session created successfully');
      return res.json({
        status: 'success',
        mode: 'live',
        sessionId: liveResult.data.session_id,
        checkoutUrl: liveResult.data.checkout_url
      });
    }

    if (process.env.NODE_ENV === 'production') {
      return res.status(502).json({
        status: 'failed',
        reason: 'Live Dodo checkout is temporarily unavailable.'
      });
    }

    // 2. If Live mode is awaiting merchant underwriting (e.g. MERCHANT_NOT_LIVE), fallback seamlessly to Test Mode
    let testResult = null;
    if (TEST_API_KEY) {
      console.log('Live mode not active yet (underwriting in review), falling back to verified Test Mode session...');
      testResult = await createCheckoutSession(
        'test.dodopayments.com',
        TEST_API_KEY,
        TEST_PRODUCT_ID,
        email,
        buyerName,
        modelName,
        returnUrl
      );
    }

    if (testResult && testResult.statusCode >= 200 && testResult.statusCode < 300 && testResult.data.checkout_url) {
      return res.json({
        status: 'success',
        mode: 'test',
        sessionId: testResult.data.session_id,
        checkoutUrl: testResult.data.checkout_url
      });
    }

    // If both failed
    return res.status(400).json({
      status: 'failed',
      reason: testResult?.data?.message || 'Failed to create Dodo checkout session'
    });

  } catch (err) {
    console.error('Server error on Dodo initialize:', err);
    res.status(500).json({ status: 'failed', reason: err.message });
  }
};
