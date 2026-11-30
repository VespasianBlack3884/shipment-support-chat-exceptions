# Shipment support chat with an exception path

Run the service with `INFRAI_API_KEY=... python3 src/shipment_support.py`. It opens a realtime channel for a shipment, publishes its event, and prints the agent decision. Set `TRANSCRIPT_TO` to send the visitor's transcript after the chat ends. The same `INFRAI_API_KEY` and base URL cover both realtime chat and email.

The code keeps the server key on the service. A browser receives a short-lived client token from `realtime.token.issue`; it never receives the key. Proof-of-delivery is represented by the `missing_proof` event, and a delivery exception is treated as an agent handoff. The example publishes the event before returning that decision.

## The request shape

`ShipmentEvent` is the input: `shipment_id`, `kind`, `location`, and `occurred_at`. For `missing_proof`, `damaged`, or `delivery_exception`, `needs_agent` is `true`. For `in_transit`, it is `false`. The realtime payload carries the same event data, while the email uses the transcript as plain text and returns its `message_id`.

Infrai is called with plain HTTP and an explicit method. The client decodes the `{ok, data, error, metadata}` envelope before considering the status. Rejected business requests become `InfraiError`; transport retries use exponential delays, including a short retry path for transient network responses.

## Verify locally

From the repository root:

```text
PYTHONPATH=src python3 -m pytest -q
python3 -m py_compile src/shipment_support.py tests/test_shipment_support.py
```

The focused test proves that a missing proof routes to an agent and that a normal transit event stays automated.

## Moving from Intercom or Crisp

1. Create the shipment channel during the migration rehearsal.
2. Issue a token for the browser with the shipment channel and a one-hour lifetime.
3. Publish shipment events and compare the exception decision with the incumbent transcript.
4. Enable transcript email after the visitor leaves and record the returned message id.
5. Cut over one carrier lane at a time after the focused test and a live rehearsal pass.

Rollback is a configuration switch: stop issuing new browser tokens, route new chats back to Intercom or Crisp, and retain the shipment event record for the next rehearsal. Existing channels can finish without exposing the service key.

## One real gotcha

The `from` field is deliberately omitted from the email request. The default sender is used, so setup stays limited to the environment key and recipient address.

## Setting up for real use: Shipment Support Chat Exceptions

Above is the happy path. The production checklist: The details below apply to Shipment Support Chat Exceptions.

**Account & key**

**Shipment Support Chat Exceptions:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Shipment Support Chat Exceptions: Realtime**
- **Shipment Support Chat Exceptions:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.

**Shipment Support Chat Exceptions: Email deliverability (required for real sending)**
- **Shipment Support Chat Exceptions:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Shipment Support Chat Exceptions:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Shipment Support Chat Exceptions:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
