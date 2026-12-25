# People Book for Home Assistant

A private address book and gift idea keeper that runs as a Home Assistant app (add-on).
Users sign in with their Home Assistant account and each user only sees their own people.

## Install

Requires Home Assistant OS (the app store is not available on Home Assistant Container).

1. In Home Assistant open **Settings > Apps > Install app**, then the top-right menu > **Repositories**.
2. Add the URL of this Git repository.
3. Install **People Book**, start it, and turn on **Show in sidebar**.

See [DOCS.md](people_book/DOCS.md) for usage.

## Development

```
cd people_book
python -m unittest test_server.py
```

Raise `version` in `people_book/config.yaml` with every change, otherwise Home Assistant does not offer an update.
