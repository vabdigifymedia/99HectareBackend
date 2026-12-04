from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.admin.models import Admin, AdminActionLog, PlatformSetting


class AdminRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, admin_id: int) -> Admin | None:
        result = await self.db.execute(
            select(Admin)
            .options(selectinload(Admin.user))
            .where(Admin.id == admin_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: int) -> Admin | None:
        result = await self.db.execute(
            select(Admin)
            .options(selectinload(Admin.user))
            .where(Admin.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_all_with_users(self) -> list[Admin]:
        result = await self.db.execute(
            select(Admin)
            .options(selectinload(Admin.user))
            .order_by(Admin.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_setting(self, key: str) -> PlatformSetting | None:
        result = await self.db.execute(
            select(PlatformSetting).where(PlatformSetting.key == key)
        )
        return result.scalar_one_or_none()

    async def upsert_setting(
        self,
        key: str,
        value: str | None,
        admin_id: int | None = None,
    ) -> PlatformSetting:
        setting = await self.get_setting(key)
        if setting:
            setting.value = value
            setting.updated_by_admin_id = admin_id
        else:
            setting = PlatformSetting(
                key=key,
                value=value,
                updated_by_admin_id=admin_id,
            )
            self.db.add(setting)
        await self.db.flush()
        await self.db.refresh(setting)
        return setting

    async def log_action(
        self,
        admin_id: int,
        action: str,
        entity_type: str | None = None,
        entity_id: int | None = None,
        description: str | None = None,
        ip_address: str | None = None,
    ) -> AdminActionLog:
        log = AdminActionLog(
            admin_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            ip_address=ip_address,
        )
        self.db.add(log)
        await self.db.flush()
        return log
