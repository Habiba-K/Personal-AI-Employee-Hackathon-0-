"""WhatsApp service for Twilio API integration.

This module provides the WhatsAppService class which handles WhatsApp messaging
via the Twilio API, including message sending with retry and webhook handling.
"""

import os
import time
from typing import Any, Dict, Optional

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException


class WhatsAppServiceError(Exception):
    """Exception raised when WhatsApp service operations fail."""
    pass


class WhatsAppService:
    """Service for WhatsApp messaging via Twilio API.

    This service provides WhatsApp message sending with automatic retry logic
    and webhook handling for incoming messages and responses.

    Usage:
        service = WhatsAppService(
            account_sid="your_sid",
            auth_token="your_token",
            from_number="+14155238886"
        )

        # Send message
        message_id = service.send_message(
            to_number="+1234567890",
            message="Hello from the workflow system!"
        )

        # Parse incoming message
        task_id, decision = service.parse_approval_response(
            "Approved TASK-20260113-0001"
        )

    Attributes:
        account_sid: Twilio account SID
        auth_token: Twilio auth token
        from_number: Twilio WhatsApp number (e.g., +14155238886)
        client: Twilio client instance
        max_retries: Maximum number of retry attempts
        retry_delay: Delay between retries in seconds
    """

    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        from_number: Optional[str] = None,
        max_retries: int = 3,
        retry_delay: float = 2.0
    ):
        """Initialize WhatsApp service.

        Args:
            account_sid: Twilio account SID (defaults to TWILIO_ACCOUNT_SID env var)
            auth_token: Twilio auth token (defaults to TWILIO_AUTH_TOKEN env var)
            from_number: Twilio WhatsApp number (defaults to TWILIO_WHATSAPP_NUMBER env var)
            max_retries: Maximum number of retry attempts
            retry_delay: Delay between retries in seconds
        """
        self.account_sid = account_sid or os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = auth_token or os.getenv("TWILIO_AUTH_TOKEN")
        self.from_number = from_number or os.getenv("TWILIO_WHATSAPP_NUMBER")
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        if not self.account_sid or not self.auth_token:
            raise WhatsAppServiceError(
                "Twilio credentials not provided. Set TWILIO_ACCOUNT_SID and "
                "TWILIO_AUTH_TOKEN environment variables or pass them to constructor."
            )

        if not self.from_number:
            raise WhatsAppServiceError(
                "Twilio WhatsApp number not provided. Set TWILIO_WHATSAPP_NUMBER "
                "environment variable or pass it to constructor."
            )

        # Ensure from_number has whatsapp: prefix
        if not self.from_number.startswith("whatsapp:"):
            self.from_number = f"whatsapp:{self.from_number}"

        # Initialize Twilio client
        try:
            self.client = Client(self.account_sid, self.auth_token)
        except Exception as e:
            raise WhatsAppServiceError(f"Failed to initialize Twilio client: {e}")

    def send_message(
        self,
        to_number: str,
        message: str,
        retry: bool = True
    ) -> str:
        """Send WhatsApp message with retry logic.

        Args:
            to_number: Recipient phone number (e.g., +1234567890)
            message: Message text to send
            retry: If True, retry on failure (default: True)

        Returns:
            Message SID from Twilio

        Raises:
            WhatsAppServiceError: If message sending fails after retries
        """
        # Ensure to_number has whatsapp: prefix
        if not to_number.startswith("whatsapp:"):
            to_number = f"whatsapp:{to_number}"

        attempts = 0
        last_error = None

        while attempts < (self.max_retries if retry else 1):
            try:
                # Send message via Twilio
                message_obj = self.client.messages.create(
                    from_=self.from_number,
                    body=message,
                    to=to_number
                )

                return message_obj.sid

            except TwilioRestException as e:
                last_error = e
                attempts += 1

                if attempts < self.max_retries and retry:
                    # Wait before retrying
                    time.sleep(self.retry_delay * attempts)
                else:
                    raise WhatsAppServiceError(
                        f"Failed to send WhatsApp message after {attempts} attempts: {e}"
                    )

            except Exception as e:
                raise WhatsAppServiceError(f"Unexpected error sending WhatsApp message: {e}")

        # Should not reach here, but just in case
        raise WhatsAppServiceError(f"Failed to send WhatsApp message: {last_error}")

    def send_approval_request(
        self,
        to_number: str,
        task_title: str,
        task_id: str,
        priority: str,
        plan_summary: str,
        impact_assessment: str,
        estimated_effort: str,
        expiry_date: str
    ) -> str:
        """Send approval request message.

        Args:
            to_number: Recipient phone number
            task_title: Title of the task
            task_id: Task ID
            priority: Task priority (High/Medium/Low)
            plan_summary: Summary of the plan
            impact_assessment: What will happen if approved
            estimated_effort: Estimated time to complete
            expiry_date: When approval expires (human-readable)

        Returns:
            Message SID from Twilio

        Raises:
            WhatsAppServiceError: If message sending fails
        """
        message = f"""🔔 APPROVAL REQUIRED

Task: {task_title}
ID: {task_id}
Priority: {priority}

Plan Summary:
{plan_summary}

Impact: {impact_assessment}

Estimated Time: {estimated_effort}

Reply with:
✅ "Approved {task_id}" to approve
❌ "Rejected {task_id} [reason]" to reject

Expires: {expiry_date}"""

        return self.send_message(to_number, message)

    def send_reminder(
        self,
        to_number: str,
        task_id: str,
        hours_remaining: int
    ) -> str:
        """Send approval reminder message.

        Args:
            to_number: Recipient phone number
            task_id: Task ID
            hours_remaining: Hours until expiry

        Returns:
            Message SID from Twilio

        Raises:
            WhatsAppServiceError: If message sending fails
        """
        message = f"""⏰ REMINDER: Approval Pending

Task ID: {task_id}

This approval request will expire in {hours_remaining} hours.

Please respond with:
✅ "Approved {task_id}" to approve
❌ "Rejected {task_id} [reason]" to reject"""

        return self.send_message(to_number, message)

    @staticmethod
    def parse_approval_response(message_text: str) -> Optional[tuple]:
        """Parse approval response from WhatsApp message.

        Args:
            message_text: Message text from WhatsApp

        Returns:
            Tuple of (task_id, decision, reason) if valid response, None otherwise
            - decision is "approved" or "rejected"
            - reason is the rejection reason (empty string for approvals)
        """
        message_lower = message_text.lower().strip()

        # Check for approval
        if message_lower.startswith("approved"):
            parts = message_text.split()
            if len(parts) >= 2:
                task_id = parts[1].strip()
                return (task_id, "approved", "")

        # Check for rejection
        if message_lower.startswith("rejected"):
            parts = message_text.split(maxsplit=2)
            if len(parts) >= 2:
                task_id = parts[1].strip()
                reason = parts[2].strip() if len(parts) > 2 else "No reason provided"
                return (task_id, "rejected", reason)

        return None

    def get_message_status(self, message_sid: str) -> Dict[str, Any]:
        """Get status of a sent message.

        Args:
            message_sid: Message SID from Twilio

        Returns:
            Dictionary with message status information

        Raises:
            WhatsAppServiceError: If status retrieval fails
        """
        try:
            message = self.client.messages(message_sid).fetch()

            return {
                "sid": message.sid,
                "status": message.status,
                "to": message.to,
                "from": message.from_,
                "body": message.body,
                "date_sent": message.date_sent.isoformat() if message.date_sent else None,
                "error_code": message.error_code,
                "error_message": message.error_message
            }

        except TwilioRestException as e:
            raise WhatsAppServiceError(f"Failed to get message status: {e}")
        except Exception as e:
            raise WhatsAppServiceError(f"Unexpected error getting message status: {e}")

    def validate_webhook_signature(
        self,
        url: str,
        params: Dict[str, str],
        signature: str
    ) -> bool:
        """Validate Twilio webhook signature.

        Args:
            url: Full URL of the webhook endpoint
            params: POST parameters from webhook
            signature: X-Twilio-Signature header value

        Returns:
            True if signature is valid, False otherwise
        """
        from twilio.request_validator import RequestValidator

        validator = RequestValidator(self.auth_token)
        return validator.validate(url, params, signature)

    def __repr__(self) -> str:
        """String representation of WhatsApp service."""
        return f"<WhatsAppService(from_number='{self.from_number}')>"
