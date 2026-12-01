# Secure Payment Verification and PDF Delivery

The public site contains only a six-page, generic illustrative sample PDF. It contains no real or fictional vehicle identity, appraisal values, or market claims. Regenerate it with `python engine/generate_sample_report.py`. The paid LamboSpec master is a general buyer reference guide—not a vehicle-specific inspection or valuation—and is stored under `lib/pdfs/`. It is included only in the serverless API bundle for server-side email fulfillment. The static site and Express static route do not serve that file. Regenerate the paid guide with `python engine/generate_master_dossier.py` when intentionally updating it.

## Production setup

Deploy the API and set these values in the deployment platform's encrypted environment variables:

- `DODO_PAYMENTS_LIVE_KEY`, `DODO_LIVE_PRODUCT_ID`, and `DODO_WEBHOOK_SECRET`.
- `WHOP_API_KEY` and `WHOP_WEBHOOK_SECRET` if Whop checkout is enabled.
- `PAYMENT_LEDGER_REST_URL` and `PAYMENT_LEDGER_REST_TOKEN` for a durable Upstash-compatible Redis REST store.
- An email provider, such as `SMTP_USER` plus `GMAIL_APP_PASSWORD`, or `RESEND_API_KEY` plus `RESEND_FROM`.
- `OWNER_EMAIL` for the archive recipient.
- `PAYTR_MERCHANT_ID`, `PAYTR_MERCHANT_KEY`, and `PAYTR_MERCHANT_SALT` only if PayTR checkout is intentionally enabled.

The payment ledger is required. Without it, fulfillment returns an error rather than issuing a PDF. It stores a payment-reference binding to the verified product and recipient, and records webhook event IDs to prevent cross-customer replay.

## Provider configuration

- Dodo webhooks: configure `/api/webhooks/dodo` for completed payment events and use the Standard Webhooks signing secret as `DODO_WEBHOOK_SECRET`.
- Whop webhooks: configure `/api/webhooks/whop` for `payment.succeeded` events and set the Standard Webhooks signing secret as `WHOP_WEBHOOK_SECRET`. `WHOP_API_KEY` is also required to corroborate each event with Whop's API.
- PayTR: production callbacks are accepted only with live credentials, a locally known order, the exact expected amount, and an available payment ledger.
- Crypto: customers submit a transaction hash; the server checks the exact amount, configured token contract, and receiving wallet before fulfillment. Browser-side chain scans do not authorize delivery.

Webhook signatures must be fresh (within five minutes). Payment IDs, amount, currency, product, and customer email are checked server-side; URL flags and browser state do not grant access.

## Deployment notes

- GitHub Pages builds a curated `_site` directory, removes any PDFs inherited from `public/`, then copies only the reviewed root `sample_report.pdf`. It does not publish `lib/`, `data/`, tests, or paid master PDFs.
- The Vercel API bundle includes `lib/pdfs/` for mail attachments. Its static PDF build explicitly allows only the reviewed `sample_report.pdf`; PDFs under `public/` are excluded.
- Set the frontend's `window.FEDERAL216_API_BASE` to the deployed API origin when serving the site from a separate static host.
- Test checkout flags are permitted only outside production and do not authorize production delivery.

## Exposed credential response

Provider credentials or recovery information previously committed to Git must be considered compromised. Revoke and rotate the affected API keys and webhook secrets, invalidate exposed recovery codes, and review provider access logs. Removing a value in a later commit does not remove it from Git history, clones, caches, or deployment artifacts.
