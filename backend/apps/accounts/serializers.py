from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Role, User


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


def _validate_new_password(password: str, user: User | None = None) -> str:
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages)) from exc
    return password


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    full_name = serializers.CharField(max_length=150)
    # Same choice set as the User model's role field (keeps the generated OpenAPI
    # enum identical across serializers); self-registration as super_admin is
    # rejected explicitly below instead of narrowing the choices here.
    role = serializers.ChoiceField(choices=Role.choices)
    organization_name = serializers.CharField(max_length=200)

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value.strip()).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_password(self, value: str) -> str:
        return _validate_new_password(value)

    def validate_role(self, value: str) -> str:
        if value == Role.SUPER_ADMIN:
            raise serializers.ValidationError("Self-registration is not available for this role.")
        return value


class RequestEmailOTPSerializer(serializers.Serializer):
    pass


class ConfirmOTPSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=12, trim_whitespace=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    code = serializers.CharField(max_length=12, trim_whitespace=True)
    new_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)

    def validate_new_password(self, value: str) -> str:
        return _validate_new_password(value)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)

    def validate_new_password(self, value: str) -> str:
        return _validate_new_password(value, user=self.context.get("user"))


class UpdateMeSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["full_name"]


class AdminUserSerializer(serializers.ModelSerializer):
    """Admin-only view of customer/seller accounts. Admin is the platform mediator,
    so (unlike customer<->seller) seeing email here is not a cross-party leak."""

    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "public_id",
            "email",
            "full_name",
            "role",
            "is_active",
            "email_verified",
            "created_at",
        ]
        read_only_fields = fields

    def get_email_verified(self, obj) -> bool:
        return obj.email_verified_at is not None


class UserSerializer(serializers.ModelSerializer):
    """The caller's own identity. Phone, notes and internal fields are never included."""

    portals = serializers.ListField(child=serializers.CharField(), read_only=True)
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["public_id", "email", "full_name", "role", "portals", "email_verified"]
        read_only_fields = fields

    def get_email_verified(self, obj) -> bool:
        return obj.email_verified_at is not None


class CsrfSerializer(serializers.Serializer):
    detail = serializers.CharField()
