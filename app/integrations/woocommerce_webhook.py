import base64
import hashlib
import hmac


def verify_webhook_signature(
    payload: bytes,
    received_signature: str,
    secret: str
) -> bool:

    if not received_signature or not secret:
        return False

    digest = hmac.new(
        key=secret.encode("utf-8"),
        msg=payload,
        digestmod=hashlib.sha256
    ).digest()

    expected_signature = base64.b64encode(
        digest
    )

    return hmac.compare_digest(
        expected_signature,
        received_signature.encode("utf-8")
    )