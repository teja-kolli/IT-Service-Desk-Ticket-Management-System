from .models import Notification


def notify(recipient, ticket, notification_type, title, message=""):
    """Create an in-app notification; safe when recipient is unavailable."""
    if not recipient or not recipient.is_active or recipient.is_deactivated:
        return None
    return Notification.create_for(recipient, ticket, notification_type, title, message)
