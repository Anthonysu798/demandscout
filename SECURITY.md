# Security policy

## Reporting a vulnerability

Please don't open a public issue for security problems. Report them privately through GitHub instead: **Security → Report a vulnerability** on this repository ([direct link](https://github.com/Anthonysu798/demandscout/security/advisories/new)).

Include what you found, how to reproduce it, and what an attacker could do with it. Expect a first reply within 7 days.

## What counts

- Leaking API keys or tokens (for example in logs, cache files or error messages).
- The HTTP server (`demandscout serve --http`) accepting requests without a valid bearer token.
- A source module that can be made to fetch arbitrary URLs (server-side request forgery) or write outside the cache directory.
- Anything that breaks the [access policy](CONTRIBUTING.md), such as a way to make DemandScout ignore `robots.txt` or exceed the X spending cap.

## Supported versions

Only the latest release gets security fixes.
