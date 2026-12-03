from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models, transaction
from django.db.models.functions import Lower

from apps.core.ids import next_public_id
from apps.core.models import TimeStampedModel


class Role(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    SELLER = "seller", "Seller"
    SUPER_ADMIN = "super_admin", "Super Admin"


# role -> (public ID prefix, zero-padded width). CUxxxxx, SLxxxx; staff admins get ADxxxx.
PUBLIC_ID_FORMAT = {
    Role.CUSTOMER: ("CU", 5),
    Role.SELLER: ("SL", 4),
    Role.SUPER_ADMIN: ("AD", 4),
}

# role -> portals that role may enter (frontend uses this for navigation only;
# the backend enforces access with permission classes).
ROLE_PORTALS = {
    Role.CUSTOMER: ["customer"],
    Role.SELLER: ["seller"],
    Role.SUPER_ADMIN: ["admin"],
}


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email: str, password: str | None, role: str, **extra):
        if not email:
            raise ValueError("Email is required.")
        if role not in Role.values:
            raise ValueError(f"Unknown role: {role}")
        prefix, width = PUBLIC_ID_FORMAT[Role(role)]
        with transaction.atomic():
            user = self.model(
                email=self.normalize_email(email).lower(),
                role=role,
                public_id=next_public_id(prefix, width),
                **extra,
            )
            user.set_password(password)  # None -> unusable password
            user.save(using=self._db)
        return user

    def create_user(self, email, password=None, role=Role.CUSTOMER, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, role, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True)
        return self._create(email, password, Role.SUPER_ADMIN, **extra)


class User(AbstractBaseUser, PermissionsMixin, TimeStampedModel):
    """Platform identity. Email is the login; public_id is the only ID shown to other parties."""

    email = models.EmailField(max_length=254, unique=True)
    public_id = models.CharField(max_length=20, unique=True, editable=False)
    full_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)  # Django Admin access only
    email_verified_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("email"), name="user_email_ci_unique"),
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values), name="user_role_valid"
            ),
            models.CheckConstraint(
                condition=models.Q(is_staff=False) | models.Q(role=Role.SUPER_ADMIN),
                name="user_staff_only_super_admin",
            ),
        ]
        indexes = [models.Index(fields=["role", "is_active"], name="user_role_active_idx")]

    def __str__(self) -> str:
        return self.public_id

    @property
    def portals(self) -> list[str]:
        return ROLE_PORTALS.get(Role(self.role), [])


class OTPPurpose(models.TextChoices):
    EMAIL_VERIFY = "email_verify", "Email verification"
    PASSWORD_RESET = "password_reset", "Password reset"


class EmailOTP(TimeStampedModel):
    """Short-lived one-time code sent by email. Only a salted hash is ever stored."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="otps"
    )
    purpose = models.CharField(max_length=20, choices=OTPPurpose.choices)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=["user", "purpose", "-created_at"], name="otp_user_purpose_idx")
        ]

    def __str__(self) -> str:
        return f"{self.purpose} OTP for {self.user_id}"
