from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import not_found
from app.models.entities import Notification, Profile, PushSubscription, UserPreference
from app.schemas.domain import NotificationOut, PushBroadcastRequest, PushSubscriptionCreate
from app.services.push_service import dispatch_notification
from app.services.rbac_service import ensure_dependencia_access

router = APIRouter(prefix="/notifications", tags=["Notificaciones y Web Push"])


@router.get("/vapid-public-key")
async def get_vapid_public_key(_: Profile = Depends(get_current_user)):
    settings = get_settings()
    return {
        "public_key": settings.VAPID_PUBLIC_KEY or None,
        "configured": bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY),
    }


@router.get("", response_model=dict)
async def list_notifications(
    limit: int = Query(default=30, ge=1, le=100),
    solo_no_leidas: bool = Query(default=False),
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notification).where(Notification.user_id == user.id)
    if solo_no_leidas:
        stmt = stmt.where(Notification.leida.is_(False))
    rows = list((await db.execute(stmt.order_by(desc(Notification.created_at)).limit(limit))).scalars().all())
    unread = int(
        (
            await db.execute(
                select(func.count(Notification.id)).where(Notification.user_id == user.id, Notification.leida.is_(False))
            )
        ).scalar_one()
    )
    return {
        "unread_count": unread,
        "items": [NotificationOut.model_validate(r) for r in rows],
    }


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    notif = (
        await db.execute(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    ).scalar_one_or_none()
    if not notif:
        raise not_found("Notificación no encontrada")
    notif.leida = True
    await db.commit()
    return {"message": "Marcada como leída"}


@router.post("/read-all")
async def mark_all_read(
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Notification).where(Notification.user_id == user.id, Notification.leida.is_(False)).values(leida=True)
    )
    await db.commit()
    return {"message": "Todas las notificaciones marcadas como leídas"}


@router.post("/push/subscribe", status_code=status.HTTP_201_CREATED)
async def subscribe_push(
    payload: PushSubscriptionCreate,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    existing = (
        await db.execute(select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint))
    ).scalar_one_or_none()
    ua = request.headers.get("user-agent", "")[:300]

    if existing:
        existing.user_id = user.id
        existing.p256dh = payload.keys.p256dh
        existing.auth = payload.keys.auth
        existing.user_agent = ua
        existing.device_label = payload.device_label or existing.device_label
        existing.activa = True
    else:
        db.add(
            PushSubscription(
                user_id=user.id,
                endpoint=payload.endpoint,
                p256dh=payload.keys.p256dh,
                auth=payload.keys.auth,
                user_agent=ua,
                device_label=payload.device_label or "Navegador Web PWA",
                activa=True,
            )
        )

    pref = (await db.execute(select(UserPreference).where(UserPreference.user_id == user.id))).scalar_one_or_none()
    if pref:
        pref.push_habilitado = True

    await db.commit()
    return {"message": "Suscripción Web Push registrada correctamente"}


@router.delete("/push/unsubscribe")
async def unsubscribe_push(
    endpoint: str = Query(min_length=5),
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = (
        await db.execute(
            select(PushSubscription).where(PushSubscription.endpoint == endpoint, PushSubscription.user_id == user.id)
        )
    ).scalar_one_or_none()
    if sub:
        sub.activa = False
        await db.commit()
    return {"message": "Suscripción Push desactivada"}


@router.post("/push/test")
async def send_test_push(
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stats = await dispatch_notification(
        db,
        titulo="Prueba de Notificación Push",
        mensaje="Las notificaciones en tiempo real del Sistema de Parte Numérico están operativas.",
        tipo="success",
        categoria="general",
        url_accion="/dashboard",
        user_ids=[user.id],
    )
    await db.commit()
    return {"message": "Notificación de prueba enviada", **stats}


@router.post("/broadcast")
async def broadcast_notification(
    payload: PushBroadcastRequest,
    user: Profile = Depends(require_permission("notifications:broadcast")),
    db: AsyncSession = Depends(get_db),
):
    dep_id = payload.dependencia_id
    if dep_id:
        await ensure_dependencia_access(db, user, dep_id)
    elif user.role != "super_admin":
        dep_id = user.dependencia_id

    stats = await dispatch_notification(
        db,
        titulo=payload.titulo,
        mensaje=payload.mensaje,
        tipo=payload.tipo,
        categoria="general",
        url_accion=payload.url_accion or "/dashboard",
        dependencia_id=dep_id,
    )
    await db.commit()
    return {"message": "Comunicado enviado", **stats}
