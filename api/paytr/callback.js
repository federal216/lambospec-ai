const crypto = require('crypto');
const { getPaytrOrder } = require('../../lib/paytrOrders');
const { PRODUCTS } = require('../../lib/products');
const { sendPurchaseDossierEmails } = require('../../lib/mailer');
const { reservePayment } = require('../../lib/paymentLedger');

module.exports = async (req, res) => {
  if (req.method !== 'POST') {
    return res.status(405).send('Method Not Allowed');
  }
  const merchantKey = process.env.PAYTR_MERCHANT_KEY;
  const merchantSalt = process.env.PAYTR_MERCHANT_SALT;
  if (!merchantKey || !merchantSalt || process.env.PAYTR_TEST_MODE === '1') {
    return res.status(503).send('PayTR live verification is not configured.');
  }

  const { merchant_oid, status, total_amount, hash, failed_reason_code, failed_reason_msg } = req.body || {};

  if (!merchant_oid || !status || !total_amount || !hash) {
    return res.status(400).send('PAYTR notification missing required parameters.');
  }

  // Calculate expected hash
  const expectedHash = crypto
    .createHmac('sha256', merchantKey)
    .update(`${merchant_oid}${merchantSalt}${status}${total_amount}`)
    .digest('base64');

  const expectedBuffer = Buffer.from(expectedHash);
  const receivedBuffer = Buffer.from(String(hash));
  if (expectedBuffer.length !== receivedBuffer.length || !crypto.timingSafeEqual(expectedBuffer, receivedBuffer)) {
    console.error('PayTR callback signature mismatch.');
    return res.status(400).send('PAYTR notification failed: bad hash.');
  }

  if (status === 'success') {
    try {
      const orderInfo = getPaytrOrder(merchant_oid);
      if (!orderInfo?.email || !/^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]{2,}$/.test(orderInfo.email)) {
        return res.status(503).send('PayTR order details are unavailable; fulfillment is disabled.');
      }
      const expectedCents = Math.round(Number(String(orderInfo.amountLabel).split(' ')[0]) * 100);
      if (!Number.isSafeInteger(expectedCents) || Number(total_amount) !== expectedCents) {
        return res.status(402).send('PayTR amount does not match the order.');
      }
      await reservePayment({
        provider: 'paytr',
        transactionId: merchant_oid,
        productKey: 'lambospec',
        customerEmail: orderInfo.email
      });
      const delivery = await sendPurchaseDossierEmails({
        product: PRODUCTS.lambospec,
        customerEmail: orderInfo.email,
        buyerName: orderInfo.buyerName || 'VIP Collector',
        paymentMethod: 'paytr',
        transactionId: merchant_oid,
        amountLabel: orderInfo.amountLabel || `${(Number(total_amount) / 100).toFixed(2)}`,
        summaryText: orderInfo.modelName ? `Model: ${orderInfo.modelName}` : ''
      });
      if (!delivery.ok) return res.status(503).send('PayTR payment verified but email delivery failed.');
    } catch (err) {
      console.error('PayTR PDF email delivery failed:', err.message);
      return res.status(err.statusCode || 503).send('PayTR fulfillment could not be verified.');
    }
    return res.send('OK');
  } else {
    console.warn(`❌ PayTR Payment FAILED: Order ${merchant_oid}, Code: ${failed_reason_code}, Reason: ${failed_reason_msg}`);
    return res.send('OK');
  }
};
