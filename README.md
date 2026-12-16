# Property reminders with delivery events

The command a maintainer runs is `python scripts/run_campaign.py`. It builds one typed property record, sends a reminder for open work, and reads the resulting delivery events. Infrai keeps that flow to one API key and a small Python client; the example has no SDK dependency.

## Run the focused decision test

The input is a `PropertyCampaign` containing maintenance requests, tenant documents, and inspection reminders. The expected result is one email when any item is pending, with the pending item names in its body; a completed campaign returns no send. Verify it locally with:

```bash
python -m pytest -q
```

The test uses a recording gateway, so it does not need credentials.

## Try the real request

Set the key in the process environment, then run the executable example:

```bash
export INFRAI_API_KEY=your-key
export TENANT_EMAIL=recipient@example.com
python scripts/run_campaign.py
```

`src/property_campaign.py` sends `POST /v1/email/send` with `to`, `subject`, and `body`. The sender is selected by the account. The response envelope is decoded before its status is interpreted, and an unsuccessful envelope becomes `InfraiError`. The returned `message_id` is then passed to `GET /v1/email/event/list?message_id=...`, so opens and bounces can be observed by the property workflow.

The client retries HTTP 429 responses with `Retry-After` or exponential delay. A stable campaign request id is passed to the gateway so a retry has a consistent identity. Keep tenant addresses and document names out of logs in a real service; this sample prints only the event response needed for inspection.

## Migration cutover

1. Run the focused test and send one reminder to a controlled mailbox.
2. Compare the returned event records with the incumbent sendgrid/resend delivery records for one property.
3. Switch the reminder worker to `send_inspection_reminder` and retain the incumbent sender configuration for one review cycle.
4. If delivery review fails, point the worker back to the incumbent adapter and keep the property records unchanged. The campaign decision remains independently testable.

## Files

`src/property_campaign.py` contains the typed domain models, request boundary, and business decision. `scripts/run_campaign.py` is the runnable path. `tests/test_campaign.py` covers pending and completed property states.

## License

MIT

## Before you deploy: Property Campaign Events Python

Quick start is above. For a real deployment you'll also need: The details below apply to Property Campaign Events Python.

**Account & key**

**Property Campaign Events Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Campaign Events Python: Email deliverability (required for real sending)**
- **Property Campaign Events Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Campaign Events Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Campaign Events Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
