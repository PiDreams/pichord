# PiChord Sharing API

This is the contract between the PiChord client and a PiChord Sharing service. The service is not part of this repository. The client in `app/sharing/client.py` follows this document exactly.

Base URL is configured in Settings and must use HTTPS, except `localhost` or `127.0.0.1` during development. Authentication is an optional bearer token; when the service requires one, the same value is entered in Settings.

## Common

Request headers on every call:

```
Accept: application/json
Authorization: Bearer <token>        optional
```

Error responses are JSON with a readable message:

```
{ "message": "The file is larger than 100 MB." }
```

Status codes the client treats as temporary: 408, 425, 429 and any 5xx. Everything else in the 4xx range is permanent for that file.

## GET /v1/health

Checks that the service answers. No authentication is required for this call unless the deployment says otherwise.

```
200 OK
{ "status": "ok", "name": "PiChord Sharing" }
```

## POST /v1/samples

Uploads one sample as `multipart/form-data`.

Fields:

| Field       | Type   | Notes                                          |
| ----------- | ------ | ---------------------------------------------- |
| `file`      | file   | the WAV or MP3, required                       |
| `name`      | text   | display name, up to 120 characters             |
| `sample_id` | text   | local identifier, used for tracing             |
| `duration`  | text   | seconds, three decimals                        |

Header:

```
Idempotency-Key: <sha256 of sample id, file name and size>
```

Success:

```
201 Created
{ "id": "5f1c...", "size": 2048, "uploaded_at": "2026-11-26T18:20:11Z" }
```

A repeated request with the same idempotency key must not create a second record. Return `409 Conflict` with the same body shape as a successful upload, describing the record that already exists:

```
409 Conflict
{ "id": "5f1c...", "size": 2048, "uploaded_at": "2026-11-26T18:20:11Z" }
```

The client accepts 200, 201, 202 and 409, and validates `id` (non-empty string) and `size` (positive integer). Any other body is treated as a failed upload and the entry returns to the backlog.

## Server requirements

- Enforce the 100 MB limit before reading the whole body where possible, and reject anything larger.
- Accept only `audio/wav` and `audio/mpeg` content, and check the file signature rather than trusting the header.
- Store files outside the web root and serve them through an endpoint that sets a safe content type and `Content-Disposition`.
- Derive the stored name; never use the uploaded file name directly.
- Keep an idempotency key index with a uniqueness constraint.
- Rate limit per token and per address, and log rejected uploads.
- Do not require accounts in the first release, but support a bearer token so a deployment can gate uploads.
- Provide a way to delete a sample on request, and say in the privacy policy what is stored and for how long.

## Client flow

1. User queues a sample. A row is written to `upload_queue` with state `queued`.
2. The worker checks connectivity, then claims the row and posts it.
3. On success the row becomes `completed` with the remote id.
4. On a temporary failure the row returns to `queued` with a later `next_attempt_at`.
5. On a permanent failure or a missing local file the row becomes `failed` and waits for the user.

The local sample file is never removed, and no upload is attempted without a configured HTTPS service.
