from datetime import datetime, timezone
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.common.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from app.core.security import hash_password
from app.modules.admin.models import Admin
from app.modules.admin.repository import AdminRepository
from app.modules.admin.schemas import (
    AdminMeResponse,
    PlatformSettingsResponse,
    SubadminCreateRequest,
    SubadminResponse,
    SubadminUpdateRequest,
)
from app.modules.agents.models import Agent
from app.modules.agents.repository import AgentRepository
from app.modules.builders.models import Builder
from app.modules.builders.repository import BuilderRepository
from app.modules.inquiries.schemas import (
    InquiryAdminApproveRequest,
    InquiryAdminRejectRequest,
    InquiryResponse,
)
from app.modules.inquiries.service import InquiryService
from app.modules.properties.models import Property
from app.modules.properties.repository import PropertyRepository
from app.modules.reports.models import Report
from app.modules.reports.service import ReportService
from app.modules.users.models import User
from app.modules.users.service import UserService


class AdminService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = AdminRepository(db)
        self.user_service = UserService(db)
        self.property_repo = PropertyRepository(db)
        self.agent_repo = AgentRepository(db)
        self.builder_repo = BuilderRepository(db)
        self.report_service = ReportService(db)
        self.inquiry_service = InquiryService(db)

    # ── Users Management ──────────────────────────────────────────────

    async def get_users(
        self,
        filters: dict[str, Any],
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[User], int]:
        return await self.user_service.list_users(filters=filters, page=page, page_size=page_size)

    # ── Properties Management ─────────────────────────────────────────

    async def get_properties(
        self,
        filters: dict[str, Any],
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Property], int]:
        offset = (max(1, page) - 1) * page_size
        return await self.property_repo.list_properties(
            filters=filters,
            offset=offset,
            limit=page_size,
            sort_by="newest",
        )

    async def approve_property(
        self,
        admin: Admin,
        property_id: int,
    ) -> Property:
        prop = await self.property_repo.get_by_id(property_id)
        if not prop:
            raise NotFoundException(f"Property with ID {property_id} not found")

        prop.status = "ACTIVE"
        prop.is_verified = True
        prop.is_active = True
        prop.published_at = datetime.now(timezone.utc)

        await self.property_repo.update(prop)
        await self.repo.log_action(
            admin_id=admin.id,
            action="APPROVE_PROPERTY",
            entity_type="Property",
            entity_id=property_id,
            description="Property approved and published by admin",
        )
        await self.db.commit()

        detailed = await self.property_repo.get_by_id_detailed(property_id)
        return detailed or prop

    async def reject_property(
        self,
        admin: Admin,
        property_id: int,
        reason: str | None = None,
    ) -> Property:
        prop = await self.property_repo.get_by_id(property_id)
        if not prop:
            raise NotFoundException(f"Property with ID {property_id} not found")

        prop.status = "REJECTED"
        prop.is_verified = False
        prop.is_active = False

        await self.property_repo.update(prop)
        await self.repo.log_action(
            admin_id=admin.id,
            action="REJECT_PROPERTY",
            entity_type="Property",
            entity_id=property_id,
            description=reason or "Property rejected by admin",
        )
        await self.db.commit()

        detailed = await self.property_repo.get_by_id_detailed(property_id)
        return detailed or prop

    # ── Agents & Builders Verification ────────────────────────────────

    async def verify_agent(
        self,
        admin: Admin,
        agent_id: int,
        status: str = "VERIFIED",
    ) -> Agent:
        agent = await self.agent_repo.get_by_id(agent_id)
        if not agent:
            raise NotFoundException(f"Agent with ID {agent_id} not found")

        agent.verification_status = status
        agent.is_active = True
        if agent.user:
            agent.user.is_verified = True

        await self.agent_repo.update(agent)
        await self.repo.log_action(
            admin_id=admin.id,
            action="VERIFY_AGENT",
            entity_type="Agent",
            entity_id=agent_id,
            description=f"Agent verification status set to {status}",
        )
        await self.db.commit()
        return agent

    async def verify_builder(
        self,
        admin: Admin,
        builder_id: int,
        status: str = "VERIFIED",
    ) -> Builder:
        builder = await self.builder_repo.get_by_id(builder_id)
        if not builder:
            raise NotFoundException(f"Builder with ID {builder_id} not found")

        builder.verification_status = status
        builder.is_active = True
        if builder.user:
            builder.user.is_verified = True

        await self.builder_repo.update(builder)
        await self.repo.log_action(
            admin_id=admin.id,
            action="VERIFY_BUILDER",
            entity_type="Builder",
            entity_id=builder_id,
            description=f"Builder verification status set to {status}",
        )
        await self.db.commit()
        return builder

    # ── Reports Management ────────────────────────────────────────────

    async def get_reports(
        self,
        filters: dict[str, Any],
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Report], int]:
        return await self.report_service.list_reports(filters=filters, page=page, page_size=page_size)

    async def resolve_report(
        self,
        admin: Admin,
        report_id: int,
        admin_notes: str | None = None,
    ) -> Report:
        resolved = await self.report_service.resolve_report(
            report_id=report_id,
            admin_id=admin.id,
            admin_notes=admin_notes,
        )
        await self.repo.log_action(
            admin_id=admin.id,
            action="RESOLVE_REPORT",
            entity_type="Report",
            entity_id=report_id,
            description=admin_notes or "Report marked as resolved",
        )
        await self.db.commit()
        return resolved

    # ── Inquiries & Middle-Payment Management ─────────────────────────

    async def get_inquiries(
        self,
        status: str | None = None,
        is_admin_approved: bool | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[InquiryResponse], int]:
        return await self.inquiry_service.list_admin_inquiries(
            status=status,
            is_admin_approved=is_admin_approved,
            page=page,
            page_size=page_size,
        )

    async def approve_inquiry(
        self,
        admin: Admin,
        inquiry_id: int,
        admin_notes: str | None = None,
    ) -> InquiryResponse:
        approved = await self.inquiry_service.approve_inquiry(
            inquiry_id=inquiry_id,
            data=InquiryAdminApproveRequest(admin_notes=admin_notes),
        )
        if not approved:
            raise NotFoundException(f"Inquiry with ID {inquiry_id} not found")

        await self.repo.log_action(
            admin_id=admin.id,
            action="APPROVE_INQUIRY",
            entity_type="Inquiry",
            entity_id=inquiry_id,
            description=admin_notes or "Inquiry approved; lead unlocked for agent/owner",
        )
        await self.db.commit()
        return approved

    async def reject_inquiry(
        self,
        admin: Admin,
        inquiry_id: int,
        reason: str | None = None,
    ) -> InquiryResponse:
        rejected = await self.inquiry_service.reject_inquiry(
            inquiry_id=inquiry_id,
            data=InquiryAdminRejectRequest(reason=reason),
        )
        if not rejected:
            raise NotFoundException(f"Inquiry with ID {inquiry_id} not found")

        await self.repo.log_action(
            admin_id=admin.id,
            action="REJECT_INQUIRY",
            entity_type="Inquiry",
            entity_id=inquiry_id,
            description=reason or "Inquiry rejected by admin",
        )
        await self.db.commit()
        return rejected

    # ── Platform Settings (Official Helpline Phone) ───────────────────

    OFFICIAL_INQUIRY_PHONE_KEY = "official_inquiry_phone"

    async def get_platform_settings(self) -> PlatformSettingsResponse:
        setting = await self.repo.get_setting(self.OFFICIAL_INQUIRY_PHONE_KEY)
        return PlatformSettingsResponse(
            official_inquiry_phone=setting.value if setting and setting.value else None,
            updated_at=setting.updated_at if setting else None,
        )

    async def update_platform_settings(
        self,
        admin: Admin,
        official_inquiry_phone: str | None,
    ) -> PlatformSettingsResponse:
        cleaned = (official_inquiry_phone or "").strip()
        if cleaned:
            digits = "".join(c for c in cleaned if c.isdigit())
            if len(digits) < 7:
                raise BadRequestException(
                    "Please enter a valid official helpline number with at least 7 digits."
                )
        stored_value = cleaned or None
        setting = await self.repo.upsert_setting(
            key=self.OFFICIAL_INQUIRY_PHONE_KEY,
            value=stored_value,
            admin_id=admin.id,
        )
        await self.repo.log_action(
            admin_id=admin.id,
            action="UPDATE_PLATFORM_SETTINGS",
            entity_type="PlatformSetting",
            entity_id=setting.id,
            description=(
                f"Official inquiry helpline set to {stored_value}"
                if stored_value
                else "Official inquiry helpline cleared"
            ),
        )
        await self.db.commit()
        return PlatformSettingsResponse(
            official_inquiry_phone=setting.value,
            updated_at=setting.updated_at,
        )

    # ── Superadmin & Subadmin Management ──────────────────────────────

    SUPER_ADMIN_EMAIL = "admin@99hectares.com"

    @classmethod
    def _is_superadmin(cls, admin: Admin) -> bool:
        email = (admin.user.email if admin.user else "").strip().lower()
        return email == cls.SUPER_ADMIN_EMAIL

    @classmethod
    def _require_superadmin(cls, admin: Admin) -> None:
        if not cls._is_superadmin(admin):
            raise ForbiddenException(
                "Only the Super Admin (admin@99hectares.com) is authorized to create or manage subadmins."
            )

    @classmethod
    def _serialize_subadmin(cls, admin_obj: Admin) -> SubadminResponse:
        user = admin_obj.user
        email = (user.email if user else "") or ""
        is_super = email.strip().lower() == cls.SUPER_ADMIN_EMAIL
        return SubadminResponse(
            id=admin_obj.id,
            user_id=admin_obj.user_id,
            full_name=(user.full_name if user else "Administrator") or "Administrator",
            email=email,
            phone=user.phone if user else None,
            admin_level="SUPER_ADMIN" if is_super else admin_obj.admin_level,
            department=admin_obj.department,
            is_active=bool(admin_obj.is_active and (user.is_active if user else True)),
            is_super_admin=is_super,
            last_login_at=admin_obj.last_login_at,
            created_at=admin_obj.created_at,
            updated_at=admin_obj.updated_at,
        )

    async def get_admin_me(self, admin: Admin) -> AdminMeResponse:
        user = admin.user
        email = (user.email if user else "") or ""
        is_super = email.strip().lower() == self.SUPER_ADMIN_EMAIL
        return AdminMeResponse(
            id=admin.id,
            user_id=admin.user_id,
            full_name=(user.full_name if user else "Administrator") or "Administrator",
            email=email,
            phone=user.phone if user else None,
            admin_level="SUPER_ADMIN" if is_super else admin.admin_level,
            department=admin.department,
            is_active=admin.is_active,
            is_super_admin=is_super,
            last_login_at=admin.last_login_at,
            created_at=admin.created_at,
        )

    async def list_subadmins(self, admin: Admin) -> list[SubadminResponse]:
        self._require_superadmin(admin)
        admins = await self.repo.list_all_with_users()
        return [self._serialize_subadmin(a) for a in admins if a.user]

    async def create_subadmin(
        self,
        admin: Admin,
        data: SubadminCreateRequest,
    ) -> SubadminResponse:
        self._require_superadmin(admin)

        clean_email = data.email.strip().lower()
        if clean_email == self.SUPER_ADMIN_EMAIL:
            raise BadRequestException("Cannot create a subadmin with the Super Admin email.")

        existing_email = await self.user_service.repo.get_by_email(clean_email)
        if existing_email:
            raise ConflictException(f"Email '{clean_email}' is already registered.")

        clean_phone = data.phone.strip() if data.phone and data.phone.strip() else None
        if clean_phone:
            existing_phone = await self.user_service.repo.get_by_phone(clean_phone)
            if existing_phone:
                raise ConflictException("Phone number is already registered to another user.")

        user = User(
            full_name=data.full_name.strip(),
            email=clean_email,
            phone=clean_phone,
            password_hash=hash_password(data.password),
            role=UserRole.ADMIN.value,
            is_active=True,
            is_verified=True,
        )
        user = await self.user_service.repo.create(user)

        subadmin = Admin(
            user_id=user.id,
            admin_level=data.admin_level or "SUB_ADMIN",
            department=data.department.strip() if data.department and data.department.strip() else None,
            is_active=True,
        )
        self.db.add(subadmin)
        await self.db.flush()

        await self.repo.log_action(
            admin_id=admin.id,
            action="CREATE_SUBADMIN",
            entity_type="Admin",
            entity_id=subadmin.id,
            description=f"Subadmin created for {clean_email} ({subadmin.admin_level})",
        )
        await self.db.commit()

        created = await self.repo.get_by_id(subadmin.id)
        return self._serialize_subadmin(created or subadmin)

    async def update_subadmin(
        self,
        admin: Admin,
        subadmin_id: int,
        data: SubadminUpdateRequest,
    ) -> SubadminResponse:
        self._require_superadmin(admin)
        target = await self.repo.get_by_id(subadmin_id)
        if not target:
            raise NotFoundException(f"Admin with ID {subadmin_id} not found")

        if target.id == admin.id or (
            target.user and target.user.email.strip().lower() == self.SUPER_ADMIN_EMAIL
        ):
            raise BadRequestException("Cannot modify or deactivate the Super Admin account here.")

        if data.full_name is not None and target.user:
            target.user.full_name = data.full_name.strip()
        if data.department is not None:
            target.department = data.department.strip() or None
        if data.admin_level is not None:
            target.admin_level = data.admin_level
        if data.is_active is not None:
            target.is_active = data.is_active
            if target.user:
                target.user.is_active = data.is_active

        await self.repo.log_action(
            admin_id=admin.id,
            action="UPDATE_SUBADMIN",
            entity_type="Admin",
            entity_id=target.id,
            description=f"Updated subadmin #{target.id} (active={target.is_active}, level={target.admin_level})",
        )
        await self.db.commit()
        refreshed = await self.repo.get_by_id(target.id)
        return self._serialize_subadmin(refreshed or target)

    async def delete_subadmin(self, admin: Admin, subadmin_id: int) -> None:
        self._require_superadmin(admin)
        target = await self.repo.get_by_id(subadmin_id)
        if not target:
            raise NotFoundException(f"Admin with ID {subadmin_id} not found")

        if target.id == admin.id or (
            target.user and target.user.email.strip().lower() == self.SUPER_ADMIN_EMAIL
        ):
            raise BadRequestException("Cannot delete the Super Admin account.")

        target_email = target.user.email if target.user else f"admin#{subadmin_id}"
        if target.user:
            await self.db.delete(target.user)
        else:
            await self.db.delete(target)

        await self.repo.log_action(
            admin_id=admin.id,
            action="DELETE_SUBADMIN",
            entity_type="Admin",
            entity_id=subadmin_id,
            description=f"Deleted subadmin {target_email}",
        )
        await self.db.commit()
