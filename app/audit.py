from flask import request
from flask_login import current_user

from app import db
from app.models import AuditLog


def log_action(action: str, entity: str, details: str) -> None:
    if not current_user.is_authenticated:
        return

    audit = AuditLog(
        user_id=current_user.id,
        action=action,
        entity=entity,
        details=details,
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
    )
    db.session.add(audit)
