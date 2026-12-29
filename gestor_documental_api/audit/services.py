from .models import AuditEvent


def record_event(
    *,
    user=None,
    action,
    entity_type,
    entity_id="",
    description="",
):
    """
    Registra un evento en la auditoría institucional.
    """

    if not getattr(user, "is_authenticated", False):
        user = None

    return AuditEvent.objects.create(
        user=user,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        description=description,
    )