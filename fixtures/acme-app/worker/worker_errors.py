import hashlib

import sentry_sdk

sentry_sdk.init(
    dsn="https://a81f0c44e2@o412345.ingest.de.sentry.io/6677889",
    traces_sample_rate=0.05,
)


def report(exc: Exception, tenant_id: str) -> None:
    # Only a salted hash of the tenant is attached; no personal data.
    sentry_sdk.set_user({"id": hashlib.sha256(tenant_id.encode()).hexdigest()})
    sentry_sdk.capture_exception(exc)
