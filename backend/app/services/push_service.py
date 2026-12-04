from __future__ import annotations

import importlib
import json
import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.entities import Notification, Profile, PushSubscription, UserPreference

logger = logging.getLogger(__name__)


async def dispatch_notification(
    db: AsyncSession,
    *,
    titulo: str,
    mensaje: str,
    tipo: str = "info",
    categoria: str = "general",
    url_accion: str = "/dashboard",
    user_ids: list[str] | None = None,
    dependencia_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    send_web_push: bool = True,
) -> dict[str, int]:
    """Crea notificaciones in-app y envía Web Push VAPID a suscripciones activas."""
    target_user_ids: list[str] = []
    if user_ids:
        target_user_ids = list(dict.fromkeys(user_ids))
    else:
        stmt = select(Profile.id).where(Profile.activo.is_(True))
        if dependencia_id:
            stmt = stmt.where((Profile.dependencia_id == dependencia_id) | (Profile.role == "super_admin"))
        target_user_ids = list((await db.execute(stmt)).scalars().all())

    created = 0
    for uid in target_user_ids:
        db.add(
            Notification(
                user_id=uid,
                dependencia_id=dependencia_id,
                titulo=titulo,
                mensaje=mensaje,
                tipo=tipo,
                categoria=categoria,
                url_accion=url_accion,
                metadata_json=metadata or {},
            )
        )
        created += 1

    push_sent = 0
    push_failed = 0
    settings = get_settings()

    if send_web_push and target_user_ids and settings.VAPID_PRIVATE_KEY and settings.VAPID_PUBLIC_KEY:
        try:
            pywebpush_mod = importlib.import_module("pywebpush")
            WebPushException = pywebpush_mod.WebPushException
            webpush = pywebpush_mod.webpush

            subs = (
                await db.execute(
                    select(PushSubscription).where(
                        PushSubscription.user_id.in_(target_user_ids),
                        PushSubscription.activa.is_(True),
                    )
                )
            ).scalars().all()

            prefs_rows = (
                await db.execute(select(UserPreference).where(UserPreference.user_id.in_(target_user_ids)))
            ).scalars().all()
            prefs_map = {p.user_id: p for p in prefs_rows}

            payload = json.dumps(
                {
                    "title": titulo,
                    "body": mensaje,
                    "tag": f"{categoria}-{tipo}",
                    "url": url_accion,
                    "type": tipo,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )

            for sub in subs:
                pref = prefs_map.get(sub.user_id)
                if pref and not pref.push_habilitado:
                    continue
                if pref and isinstance(pref.push_eventos, dict) and categoria in pref.push_eventos:
                    if not pref.push_eventos[categoria]:
                        continue

                try:
                    webpush(
                        subscription_info={
                            "endpoint": sub.endpoint,
                            "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                        },
                        data=payload,
                        vapid_private_key=settings.VAPID_PRIVATE_KEY,
                        vapid_claims={"sub": settings.VAPID_SUBJECT},
                    )
                    sub.last_used_at = datetime.now(timezone.utc)
                    push_sent += 1
                except WebPushException as exc:
                    push_failed += 1
                    status_code = getattr(getattr(exc, "response", None), "status_code", None)
                    if status_code in (404, 410):
                        sub.activa = False
                    logger.warning("Fallo enviando Web Push: %s", exc)
        except ImportError:
            logger.info("pywebpush no instalado; notificaciones entregadas solo in-app.")

    return {"in_app_created": created, "push_sent": push_sent, "push_failed": push_failed}
