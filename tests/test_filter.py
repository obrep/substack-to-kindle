from email.message import EmailMessage

import pytest

from processor import is_substack_email


def make(subject, sender, **headers):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    for k, v in headers.items():
        msg[k.replace("_", "-")] = v
    return msg


PE = "The Pragmatic Engineer <pragmaticengineer@substack.com>"


@pytest.mark.parametrize(
    "msg,expected",
    [
        (make("The Pulse: Outlook", PE, X_Mailgun_Tag="post",
              List_Post="<https://newsletter.pragmaticengineer.com/p/the-pulse>"), True),
        # Paid/podcast issue with an unexpected tag still has List-Post
        (make("Podcast ep", PE, X_Mailgun_Tag="podcast",
              List_Post="<https://x.substack.com/p/ep>"), True),
        (make("Your payment receipt", PE, X_Mailgun_Tag="subscription-receipt"), False),
        (make("Receipt with a new subject", PE, X_Mailgun_Tag="subscription-receipt"), False),
        (make("123456 is your Substack verification code",
              "Substack <no-reply@substack.com>", X_Mailgun_Tag="login"), False),
        (make("Did you just sign into your Substack account?",
              "Substack <no-reply@substack.com>", X_Mailgun_Tag="login"), False),
        # Forwarded: no Mailgun headers, Substack only in References
        (make("Fw: The Pulse", "Me <me@proton.me>",
              References="<abc@mg1.substack.com>"), True),
        (make("Fw: 123456 is your Substack verification code", "Me <me@proton.me>",
              References="<abc@mg1.substack.com>"), False),
        (make("Fw: Did you just sign into your Substack account?", "Me <me@proton.me>",
              References="<abc@mg1.substack.com>"), False),
        # Not Substack at all
        (make("Hello", "Someone <a@example.com>", X_Mailgun_Tag="post"), False),
    ],
)
def test_is_substack_email(msg, expected):
    assert is_substack_email(msg) is expected
