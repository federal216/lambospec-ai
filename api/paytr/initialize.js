const crypto = require('crypto');
const https = require('https');
const querystring = require('querystring');
const { buildAlphanumericMerchantOid, savePaytrOrder } = require('../../lib/paytrOrders');

const DEFAULT_PRICE_USD = process.env.PRICE_USD || '79.00';
const DEFAULT_PRICE_TRY = process.env.PRICE_TRY || '2750.00';

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,POST');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-Requested-With');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ status: 'failed', reason: 'Method Not Allowed' });
  }

  const merchantId = (process.env.PAYTR_MERCHANT_ID || '').trim();
  const merchantKey = (process.env.PAYTR_MERCHANT_KEY || '').trim();
  const merchantSalt = (process.env.PAYTR_MERCHANT_SALT || '').trim();

  if (!merchantId || !merchantKey || !merchantSalt) {
    return res.status(503).json({
      status: 'failed',
      reason: 'PayTR Virtual POS credentials are not configured on this server.'
    });
  }

  try {
    const { email, modelName, currency = 'USD', buyerName = 'VIP Collector', phone = '05350000000' } = req.body || {};

    if (!email) {
      return res.status(400).json({ status: 'failed', reason: 'Email address is required.' });
    }

    const isTry = (currency || '').toUpperCase() === 'TRY' || (currency || '').toUpperCase() === 'TL';
    const rawPrice = isTry ? DEFAULT_PRICE_TRY : DEFAULT_PRICE_USD;
    const paytrCurrency = isTry ? 'TL' : 'USD';
    const payment_amount = Math.round(parseFloat(rawPrice) * 100);

    const host = req.headers['x-forwarded-host'] || req.headers.host || 'hseenglish.app';
    const protocol = req.headers['x-forwarded-proto'] || 'https';
    const baseUrl = `${protocol}://${host}`;

    const merchant_oid = buildAlphanumericMerchantOid(email);
    savePaytrOrder(merchant_oid, {
      email,
      buyerName,
      modelName: modelName || 'Lamborghini',
      amountLabel: `${rawPrice} ${paytrCurrency}`
    });
    const user_ip = req.headers['x-forwarded-for']?.split(',')[0].trim() || req.socket.remoteAddress || '85.105.0.1';
    const user_name = buyerName;
    const user_address = 'Digital Delivery / Cloud PDF Dossier, Istanbul, Turkey';
    const user_phone = phone;

    const merchant_ok_url = process.env.PAYTR_OK_URL || `${baseUrl}/?payment_success=true&paytr=1`;
    const merchant_fail_url = process.env.PAYTR_FAIL_URL || `${baseUrl}/?payment_failed=true&paytr=1`;

    const user_basket = Buffer.from(JSON.stringify([
      [`LamboSpec AI VIP Dossier (${modelName || 'Lamborghini'})`, rawPrice, 1]
    ])).toString('base64');

    const timeout_limit = '30';
    const no_installment = '1';
    const max_installment = '0';
    const test_mode = process.env.PAYTR_TEST_MODE === '0' ? '0' : '1';

    const hash_str = `${merchantId}${user_ip}${merchant_oid}${email}${payment_amount}${user_basket}${no_installment}${max_installment}${paytrCurrency}${test_mode}`;
    const paytr_token = crypto
      .createHmac('sha256', merchantKey)
      .update(hash_str + merchantSalt)
      .digest('base64');

    const postData = querystring.stringify({
      merchant_id: merchantId,
      user_ip,
      merchant_oid,
      email,
      payment_amount,
      paytr_token,
      user_basket,
      user_name,
      user_address,
      user_phone,
      merchant_ok_url,
      merchant_fail_url,
      timeout_limit,
      currency: paytrCurrency,
      test_mode,
      no_installment,
      max_installment,
      lang: 'en'
    });

    const options = {
      hostname: 'www.paytr.com',
      port: 443,
      path: '/odeme/api/get-token',
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Content-Length': Buffer.byteLength(postData)
      }
    };

    const request = https.request(options, (response) => {
      let data = '';
      response.on('data', (chunk) => { data += chunk; });
      response.on('end', () => {
        try {
          const json = JSON.parse(data);
          if (json.status === 'success') {
            return res.json({
              status: 'success',
              token: json.token,
              merchantOid: merchant_oid,
              iframeUrl: `https://www.paytr.com/odeme/guvenli/${json.token}`
            });
          }
          return res.status(400).json({
            status: 'failed',
            reason: json.reason || 'PayTR token could not be created.'
          });
        } catch {
          return res.status(500).json({ status: 'failed', reason: 'Invalid response from PayTR.' });
        }
      });
    });

    request.on('error', (e) => res.status(500).json({ status: 'failed', reason: e.message }));
    request.write(postData);
    request.end();
  } catch (err) {
    res.status(500).json({ status: 'failed', reason: err.message });
  }
};
