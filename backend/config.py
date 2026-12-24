import os
import secrets


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = [origin.strip() for origin in os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",") if origin.strip()]
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_urlsafe(48)
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or SECRET_KEY
    TRANSLATION_MODEL_DIR = os.environ.get("JOBBOARD_TRANSLATION_MODEL_DIR")
    if "JOBBOARD_LOCAL_TRANSLATIONS" in os.environ:
        LOCAL_TRANSLATION_ENABLED = os.environ["JOBBOARD_LOCAL_TRANSLATIONS"].lower() in {"1", "true", "yes"}
    if "JOBBOARD_MACHINE_TRANSLATED_TITLES" in os.environ:
        MACHINE_TRANSLATED_TITLES = os.environ["JOBBOARD_MACHINE_TRANSLATED_TITLES"].lower() in {"1", "true", "yes"}
    if "JOBBOARD_MACHINE_TRANSLATED_DESCRIPTIONS" in os.environ:
        MACHINE_TRANSLATED_DESCRIPTIONS = os.environ["JOBBOARD_MACHINE_TRANSLATED_DESCRIPTIONS"].lower() in {"1", "true", "yes"}
    if "JOBBOARD_MACHINE_TRANSLATED_PAY_AND_VISA" in os.environ:
        MACHINE_TRANSLATED_PAY_AND_VISA = os.environ["JOBBOARD_MACHINE_TRANSLATED_PAY_AND_VISA"].lower() in {"1", "true", "yes"}
    TRANSLATOR_KEY = os.environ.get("AZURE_TRANSLATOR_KEY")
    TRANSLATOR_REGION = os.environ.get("AZURE_TRANSLATOR_REGION")
    STRIPE_SECRET_KEY = os.environ.get("STRIPE_SECRET_KEY")
    STRIPE_WEBHOOK_SECRET = os.environ.get("STRIPE_WEBHOOK_SECRET")
    STRIPE_BILLING_PORTAL_CONFIGURATION = os.environ.get("STRIPE_BILLING_PORTAL_CONFIGURATION")
    PUBLIC_APP_URL = os.environ.get("PUBLIC_APP_URL") or os.environ.get("RENDER_EXTERNAL_URL", "")
    RESUME_ENCRYPTION_KEY = os.environ.get("RESUME_ENCRYPTION_KEY")
    # Outbound email (Zoho ZeptoMail). Unset token = no email is sent.
    ZEPTOMAIL_TOKEN = os.environ.get("ZEPTOMAIL_TOKEN")
    ZEPTOMAIL_API_URL = os.environ.get("ZEPTOMAIL_API_URL", "https://api.zeptomail.com/v1.1/email")
    MAIL_FROM = os.environ.get("MAIL_FROM", "notifications@ijoboard.com")
    MAIL_REPLY_TO = os.environ.get("MAIL_REPLY_TO", "support@ijoboard.com")
    # The 24-month résumé notice and deletion run only when this is "true", separately from the mail token,
    # so employer emails can be switched on without starting deletions.
    RESUME_DELETION = os.environ.get("JOBBOARD_RESUME_DELETION", "").strip().lower() == "true"
    JOBBOARD_ENV = os.environ.get("JOBBOARD_ENV", "development")
    JAPAN_PUBLISHER_APPLICATIONS_ONLY = os.environ.get("JOBBOARD_JAPAN_PUBLISHER_APPLICATIONS_ONLY", "").lower() == "true"
    PLACEMENT_PRICES = {key: int(os.environ.get(f"JOBBOARD_{key.upper()}_CENTS", default))
                        for key, default in (("standard", 2900), ("featured", 5900),
                                             ("spotlight", 9900), ("sponsor", 4900))}
