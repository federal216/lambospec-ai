const fs = require('fs');
const os = require('os');
const path = require('path');

const STORE_FILE = path.join(os.tmpdir(), 'federal216_paytr_orders.json');
const memoryOrders = new Map();

function buildAlphanumericMerchantOid(email) {
  const ts36 = Date.now().toString(36).toUpperCase();
  const cleanEmail = String(email || '').trim();
  const emailHex = Buffer.from(cleanEmail, 'utf8').toString('hex').toUpperCase();
  // PayTR merchant_oid must be strictly alphanumeric (max 64 chars, no underscores).
  // 'Z' is outside [0-9A-F], serving as a safe alphanumeric delimiter for stateless recovery on serverless cold starts.
  const candidate = `L${ts36}Z${emailHex}`;
  if (cleanEmail && candidate.length <= 64 && /^[A-Z0-9]+$/.test(candidate)) {
    return candidate;
  }
  const rand = Math.random().toString(36).slice(2, 8).toUpperCase().replace(/[^A-Z0-9]/g, 'A');
  return `LAMBO${ts36}${rand}`;
}

function recoverEmailFromMerchantOid(merchantOid) {
  const str = String(merchantOid || '');
  const zIdx = str.indexOf('Z');
  if (!str.startsWith('L') || str.startsWith('LAMBO') || zIdx < 2) return null;
  const hexPart = str.slice(zIdx + 1);
  if (!hexPart || hexPart.length % 2 !== 0 || !/^[0-9A-F]+$/i.test(hexPart)) return null;
  try {
    const decoded = Buffer.from(hexPart, 'hex').toString('utf8');
    return decoded.includes('@') ? decoded : null;
  } catch {
    return null;
  }
}

function savePaytrOrder(merchantOid, details) {
  if (!merchantOid) return;
  const record = { ...details, createdAt: Date.now() };
  memoryOrders.set(merchantOid, record);
  try {
    let data = {};
    if (fs.existsSync(STORE_FILE)) {
      data = JSON.parse(fs.readFileSync(STORE_FILE, 'utf8') || '{}');
    }
    data[merchantOid] = record;
    const keys = Object.keys(data);
    if (keys.length > 500) {
      for (const oldKey of keys.slice(0, keys.length - 500)) delete data[oldKey];
    }
    fs.writeFileSync(STORE_FILE, JSON.stringify(data));
  } catch {
    // Non-fatal
  }
}

function getPaytrOrder(merchantOid) {
  if (!merchantOid) return null;
  if (memoryOrders.has(merchantOid)) return memoryOrders.get(merchantOid);
  try {
    if (fs.existsSync(STORE_FILE)) {
      const data = JSON.parse(fs.readFileSync(STORE_FILE, 'utf8') || '{}');
      if (data[merchantOid]) {
        memoryOrders.set(merchantOid, data[merchantOid]);
        return data[merchantOid];
      }
    }
  } catch {
    // Non-fatal
  }
  const recoveredEmail = recoverEmailFromMerchantOid(merchantOid);
  if (recoveredEmail) {
    return { email: recoveredEmail, buyerName: 'VIP Collector', modelName: 'Lamborghini' };
  }
  return null;
}

module.exports = {
  buildAlphanumericMerchantOid,
  recoverEmailFromMerchantOid,
  savePaytrOrder,
  getPaytrOrder
};
