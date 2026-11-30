from datetime import datetime

from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None = None
    password: str
    role: str = "buyer"

    # Optional Agent/Dealer fields
    agency_name: str | None = None
    license_number: str | None = None
    rera_registration_number: str | None = None
    experience_years: int = 0

    # Optional Builder fields
    company_name: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str | None
    role: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    role: str
    user: UserResponse | None = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class VerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str


class RequestOTPRequest(BaseModel):
    email: EmailStr


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class MessageResponse(BaseModel):
    message: str


class BecomeAgentRequest(BaseModel):
    agency_name: str | None = None
    license_number: str | None = None
    rera_registration_number: str | None = None
    experience_years: int = 0
    phone: str | None = None
    website: str | None = None
    description: str | None = None


class SendOTPRequest(BaseModel):
    identifier: str  # Phone number or email
    purpose: str = "login"  # "login", "register", "verification"


class VerifyOTPAuthRequest(BaseModel):
    identifier: str
    otp: str
    full_name: str | None = None
    role: str = "buyer"


# ── Specific Email Auth Flow Schemas ──────────────────────────────


class EmailSignupSendOTPRequest(BaseModel):
    email: EmailStr
    full_name: str | None = None
    role: str = "buyer"


class EmailSignupVerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str
    full_name: str | None = None
    password: str | None = None
    role: str = "buyer"


class EmailLoginSendOTPRequest(BaseModel):
    email: EmailStr


class EmailLoginVerifyOTPRequest(BaseModel):
    email: EmailStr
    otp: str


# ── Specific Phone Auth Flow Schemas ──────────────────────────────


class PhoneSignupSendOTPRequest(BaseModel):
    phone: str
    full_name: str | None = None
    role: str = "buyer"


class PhoneSignupVerifyOTPRequest(BaseModel):
    phone: str
    otp: str
    full_name: str | None = None
    role: str = "buyer"


class PhoneLoginSendOTPRequest(BaseModel):
    phone: str


class PhoneLoginVerifyOTPRequest(BaseModel):
    phone: str
    otp: str


# ── Google OAuth2 Schemas ─────────────────────────────────────────


class GoogleOAuthRequest(BaseModel):
    credential: str | None = None  # Google ID token (e.g. from Google One-Tap or Google Identity Services)
    access_token: str | None = None  # Google OAuth2 Access Token (from OAuth flow)
    role: str = "buyer"


