import pytest
from pydantic import ValidationError

from backend.app.schemas.schemas_auth import LoginRequest, RegisterRequest
from backend.app.schemas.schemas_tenant import TenantCreate
from backend.app.schemas.schemas_user import UserCreate, UserProfileUpdate


INVALID_EMAILS = ["bukan-email", "user@", "@example.com", "user@example"]


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_tenant_create_rejects_invalid_email(email):
    with pytest.raises(ValidationError):
        TenantCreate(
            name_tenant="Toko Baju",
            business_type="T-Shirts",
            email=email,
        )


def test_tenant_create_accepts_valid_email():
    tenant = TenantCreate(
        name_tenant="Toko Baju",
        business_type="T-Shirts",
        email="owner@toko-baju.com",
    )
    assert tenant.email == "owner@toko-baju.com"


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_user_create_rejects_invalid_email(email):
    with pytest.raises(ValidationError):
        UserCreate(username="budi", email=email, password="rahasia123")


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_user_profile_update_rejects_invalid_email(email):
    with pytest.raises(ValidationError):
        UserProfileUpdate(email=email)


def test_user_profile_update_rejects_null_email():
    with pytest.raises(ValidationError):
        UserProfileUpdate(email=None)


@pytest.mark.parametrize("email", INVALID_EMAILS)
def test_login_request_rejects_invalid_email(email):
    with pytest.raises(ValidationError):
        LoginRequest(email=email, password="rahasia123")


def test_register_request_rejects_invalid_owner_email():
    with pytest.raises(ValidationError):
        RegisterRequest(
            tenant={
                "name_tenant": "Toko Baju",
                "business_type": "T-Shirts",
                "email": "owner@toko-baju.com",
            },
            owner={
                "username": "budi",
                "email": "bukan-email",
                "password": "rahasia123",
            },
        )
