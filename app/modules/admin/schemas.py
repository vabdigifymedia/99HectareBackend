from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class AdminCreate(BaseModel):
    user_id: int
    admin_level: str = Field(
        default="MODERATOR",
        max_length=30,
    )
    department: str | None = Field(
        default=None,
        max_length=100,
    )


class AdminUpdate(BaseModel):
    admin_level: str | None = Field(
        default=None,
        max_length=30,
    )

    department: str | None = Field(
        default=None,
        max_length=100,
    )

    is_active: bool | None = None


class AdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    admin_level: str
    department: str | None
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AdminActionCreate(BaseModel):
    action: str = Field(
        min_length=2,
        max_length=100,
    )

    entity_type: str | None = Field(
        default=None,
        max_length=100,
    )

    entity_id: int | None = None

    description: str | None = None


class AdminActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    admin_id: int
    action: str
    entity_type: str | None
    entity_id: int | None
    description: str | None
    ip_address: str | None
    created_at: datetime


class PropertyRejectRequest(BaseModel):
    reason: str | None = Field(
        default=None,
        description="Reason for rejecting the property listing",
    )


class ReportResolveRequest(BaseModel):
    admin_notes: str | None = Field(
        default=None,
        description="Notes explaining resolution of report",
    )


class InquiryAdminActionRequest(BaseModel):
    admin_notes: str | None = Field(
        default=None,
        description="Notes regarding payment discussion or confirmation",
    )


class VerificationUpdateRequest(BaseModel):
    verification_status: str = Field(
        default="VERIFIED",
        pattern="^(VERIFIED|REJECTED|PENDING|SUSPENDED)$",
        description="Status to set for agent or builder",
    )


class PlatformSettingsResponse(BaseModel):
    official_inquiry_phone: str | None = None
    updated_at: datetime | None = None


class PlatformSettingsUpdateRequest(BaseModel):
    official_inquiry_phone: str | None = Field(
        default=None,
        max_length=40,
        description="Official 99 Hectares helpline & WhatsApp phone number",
    )


class AdminMeResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: EmailStr
    phone: str | None = None
    admin_level: str
    department: str | None = None
    is_active: bool
    is_super_admin: bool
    last_login_at: datetime | None = None
    created_at: datetime


class SubadminCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    phone: str | None = Field(default=None, max_length=20)
    department: str | None = Field(default=None, max_length=100)
    admin_level: str = Field(
        default="SUB_ADMIN",
        pattern="^(SUB_ADMIN|MODERATOR)$",
    )


class SubadminUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    department: str | None = Field(default=None, max_length=100)
    admin_level: str | None = Field(
        default=None,
        pattern="^(SUB_ADMIN|MODERATOR)$",
    )
    is_active: bool | None = None


class SubadminResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    phone: str | None = None
    admin_level: str
    department: str | None = None
    is_active: bool
    is_super_admin: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
