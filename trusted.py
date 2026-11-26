"""Well-known sender domains. Mail from these is shown as 'Trusted sender' (green)."""
from email.utils import parseaddr

TRUSTED_DOMAINS = [
    "google.com", "youtube.com", "kaggle.com", "instagram.com", "facebookmail.com", "facebook.com",
    "meta.com", "whatsapp.com", "github.com", "linkedin.com", "microsoft.com", "microsoftonline.com",
    "apple.com", "amazon.com", "amazon.in", "paypal.com", "zoom.us", "slack.com", "notion.so",
    "canva.com", "openai.com", "anthropic.com", "x.com", "twitter.com", "telegram.org",
    "flipkart.com", "swiggy.in", "zomato.com", "paytm.com", "phonepe.com", "naukri.com",
    "coursera.org", "udemy.com", "nptel.ac.in", "hdfcbank.com", "sbi.co.in", "icicibank.com",
    "snapchat.com", "snap.com", "discord.com", "spotify.com", "netflix.com", "pinterest.com", "reddit.com", "redditmail.com", "quora.com", "medium.com", "dropbox.com", "adobe.com", "uber.com", "myntra.com", "jio.com", "airtel.in", "irctc.co.in", "figma.com", "stackoverflow.com", "stackexchange.com", "huggingface.co", "nvidia.com", "unstop.com", "primevideo.com", "hotstar.com", "bookmyshow.com", "cred.club", "razorpay.com",
]


def is_trusted(from_header, extra=()):
    addr = parseaddr(from_header or "")[1].lower()
    if "@" not in addr:
        return False
    domain = addr.split("@")[-1]
    return any(domain == d or domain.endswith("." + d) for d in list(TRUSTED_DOMAINS) + list(extra))
