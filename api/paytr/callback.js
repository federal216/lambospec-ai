const crypto = require('crypto');
const { getPaytrOrder } = require('../../lib/paytrOrders');
const { PRODUCTS } = require('../../lib/products');
const { sendPurchaseDossierEmails } = require('../../lib/mailer');

function safeTimingEqualStr(a, b) {
  const bufA = Buffer.from(String(a || ''));
  const bufB = Buffer.from(String(b || ''));
  if (bufA.length !== bufB.length) return false;
  return crypto.timingSafeEqual(bufA, bufB);
}

module.exports = async (req, res) => {
  if (req.method !== 'POST') {
    return res.status(405).send('Method Not Allowed');
  }

  const merchantKey = (process.env.PAYTR_MERCHANT_KEY || '').trim();
  const merchantSalt = (process.env.PAYTR_MERCHANT_SALT || '').trim();
  if (!merchantKey || !merchantSalt) {
    return res.status(503).send('PAYTR credentials not configured.');
  }

  const { merchant_oid, status, total_amount, hash, failed_reason_code, failed_reason_msg } = req.body || {};

  if (!merchant_oid || !status || !total_amount || !hash) {
    return res.status(400).send('PAYTR notification missing required parameters.');
  }

  const expectedHash = crypto
    .createHmac('sha256', merchantKey)
    .update(`${merchant_oid}${merchantSalt}${status}${total_amount}`)
    .digest('base64');

  if (!safeTimingEqualStr(hash, expectedHash)) {
    console.error('PayTR callback signature mismatch');
    return res.status(400).send('PAYTR notification failed: bad hash.');
  }

  if (status === 'success') {
    try {
      const orderInfo = getPaytrOrder(merchant_oid) || {};
      await sendPurchaseDossierEmails({
        product: PRODUCTS.lambospec,
        customerEmail: orderInfo.email || null,
        buyerName: orderInfo.buyerName || 'VIP Collector',
        paymentMethod: 'paytr',
        transactionId: merchant_oid,
        amountLabel: orderInfo.amountLabel || `${(Number(total_amount) / 100).toFixed(2)}`,
        summaryText: orderInfo.modelName ? `Model: ${orderInfo.modelName}` : ''
      });
    } catch (err) {
      console.error('PayTR PDF email delivery failed:', err);
    }
    return res.send('OK');
  }

  console.warn(`PayTR Payment FAILED: Order ${merchant_oid}, Code: ${failed_reason_code}, Reason: ${failed_reason_msg}`);
  return res.send('OK');
};
