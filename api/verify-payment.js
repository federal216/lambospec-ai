const { handleVerifyPayment } = require('../lib/handlers');

module.exports = (req, res) => handleVerifyPayment(req, res, { defaultProductKey: 'lambospec' });
