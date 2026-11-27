# Contributing

PiChord is maintained by PiDream Studios. Issues and pull requests are welcome.

## Before you start

- Open an issue for anything larger than a bug fix so the approach can be agreed first.
- Keep the local-first rule: the instrument must keep working with no network.
- Do not add a dependency for something the standard library or an existing dependency already covers.

## Development

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
python -m ruff check app tests
```

Run the app with `python run.py`. Press pads with the pointer, or use a touchscreen on the Pi.

## Code

- Python 3.11 or newer, type hints on public functions.
- No comments in source files. Clear names and small functions instead.
- Screens own presentation only. Audio, file and database work belongs in the modules under `app/audio`, `app/library`, `app/sharing` and `app/storage`.
- Every new behaviour in those modules needs a test.
- Never commit audio samples, databases, credentials or tokens.

## Commits

Write the subject in the imperative, for example `Keep queue entries when a sample is renamed`. One topic per commit.
