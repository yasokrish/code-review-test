import hashlib
import hmac

from app.models.github import WebhookPayload
from app.utils.logging import get_logger

logger = get_logger(__name__)

SUPPORTED_PR_ACTIONS = {"opened", "synchronize", "reopened", "edited"}


class WebhookService:
    def __init__(self, webhook_secret: str):
        self.webhook_secret = webhook_secret

    def verify_signature(self, payload_body: bytes, signature_header: str | None) -> bool:
        if not signature_header:
            logger.warning("Missing X-Hub-Signature-256 header")
            return False

        expected_prefix = "sha256="
        if not signature_header.startswith(expected_prefix):
            logger.warning("Invalid signature format")
            return False

        received_sig = signature_header[len(expected_prefix) :]
        computed = hmac.new(
            self.webhook_secret.encode("utf-8"),
            payload_body,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(received_sig, computed)

    def should_process_event(self, event_type: str, payload: WebhookPayload) -> bool:
        if event_type != "pull_request":
            logger.info("Ignoring webhook event type: %s", event_type)
            return False

        if payload.action not in SUPPORTED_PR_ACTIONS:
            logger.info("Ignoring pull_request action: %s", payload.action)
            return False

        if payload.pull_request_number is None:
            logger.warning("Webhook payload missing pull request number")
            return False

        return True
