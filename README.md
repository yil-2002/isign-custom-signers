# iSign custom signers

Local source preparation for the pinned open-source Feather and KSign apps. See [upstream contracts](CONTRACTS.md), [pins](upstreams.json), and [patches](patches/). This repository contains build instructions and modifications, not private credentials or buyer files.

## Verification
- `python -m pytest -q tests/test_manifest.py` (FastAPI, httpx, pytest and Node.js installed).
- `python3 tests/check_swift_contract.py` executes both patched URL fragments when a matching macOS Swift SDK is installed.
- `actionlint .github/workflows/build-isign-signers.yml`.
- Launch **Build iSign signers** manually in GitHub Actions after pushing the source repository. The workflow builds both pinned upstreams, checks arm64 and produces unsigned IPA files and SHA256SUMS. No App Store signing credentials or GitHub secrets are needed.

## Manifest endpoint
The Oracle API implementation is `oracle-api/semilocal.py` (place under backend/api), with the local-only `main.patch` integrating it before the catch-all. The local-only Dockerfile and deploy script are excluded from the CI repository. Deployment to the existing API was verified separately. Standalone Cloudflare Workers implementation is under cloudflare-worker; after configuring Wrangler run `cd cloudflare-worker && wrangler deploy`. Migration requires changing the endpoint URL in both patches and rebuilding.

## Distribution gate
The live manifest endpoint is available; the verified catalog snapshot is unchanged. Download the CI artifacts and verify SHA256SUMS, then run the Oracle ARM64 zsign smoke and a separate real iPhone clean-install test. Fully Local stays available through upstream Settings and TLS certificate configuration. Semi Local defaults to loopback and the configured HTTPS manifest. PPQ Protection appends a stable suffix; actual Apple/device behavior still needs verification.
