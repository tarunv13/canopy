"""Read alert mail from allowlisted senders only, and send the digest to the account owner."""
import email
import email.header
import imaplib
import smtplib
from datetime import date, timedelta
from email.message import EmailMessage

from . import config, newsletters, parsers


def _html_part(msg):
    for part in msg.walk():
        if part.get_content_type() == "text/html":
            return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
    return ""


def _text_part(msg):
    """Plain-text body; falls back to the HTML stripped to text."""
    for part in msg.walk():
        if part.get_content_type() == "text/plain":
            return part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")
    html = _html_part(msg)
    return parsers.visible_text(html) if html else ""


def _subject(msg):
    raw = msg.get("Subject", "")
    return str(email.header.make_header(email.header.decode_header(raw)))


def newsletter_items(msg, spec):
    """Records from one newsletter mail, tagged with the newsletter's name."""
    subject = _subject(msg)
    if spec.get("subject") and spec["subject"].lower() not in subject.lower():
        return []
    items = newsletters.parse(spec["parser"], _text_part(msg), subject, spec.get("archive"))
    for r in items:
        r["newsletter"] = spec["name"]
    return items


def read_alerts(user, password, days=14):
    """Read-only search, sender by sender, so the server never hands over any other mail."""
    items = []
    since = (date.today() - timedelta(days=days)).strftime("%d-%b-%Y")
    box = imaplib.IMAP4_SSL("imap.gmail.com")
    try:
        box.login(user, password)
        box.select("INBOX", readonly=True)
        for sender in config.ALERT_SENDERS:
            _, data = box.search(None, "FROM", f'"{sender}"', "SINCE", since)
            for num in (data[0] or b"").split():
                _, parts = box.fetch(num, "(BODY.PEEK[])")
                msg = email.message_from_bytes(parts[0][1])
                items += parsers.alert_links(_html_part(msg), config.ALERT_LINK_HOSTS)
        for spec in getattr(config, "NEWSLETTERS", []):
            sender = spec["from"]
            _, data = box.search(None, "FROM", f'"{sender}"', "SINCE", since)
            for num in (data[0] or b"").split():
                _, parts = box.fetch(num, "(BODY.PEEK[])")
                items += newsletter_items(email.message_from_bytes(parts[0][1]), spec)
    finally:
        try:
            box.logout()
        except Exception:
            pass
    return items


def send_digest(user, password, subject, text):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, user, subject
    msg.set_content(text)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as server:
        server.login(user, password)
        server.send_message(msg)
