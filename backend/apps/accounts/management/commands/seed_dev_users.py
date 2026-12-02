"""Create synthetic development accounts. Refuses to run outside development."""

import secrets

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Role, User
from apps.organizations.models import MembershipRole, Organization, OrganizationType
from apps.organizations.services import add_member

ACCOUNTS = [
    ("admin@example.test", Role.SUPER_ADMIN, "Dev Super Admin", None),
    ("customer@example.test", Role.CUSTOMER, "Dev Customer", OrganizationType.CUSTOMER),
    ("seller@example.test", Role.SELLER, "Dev Seller", OrganizationType.SELLER),
]


class Command(BaseCommand):
    help = "Create synthetic dev users (admin/customer/seller @example.test). Development only."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password to use (default: random, printed once).")

    def handle(self, *args, **options):
        if settings.ENVIRONMENT != "development" or not settings.DEBUG:
            raise CommandError("seed_dev_users runs only with APP_ENV=development and DEBUG on.")
        password = options["password"] or secrets.token_urlsafe(16) + "Aa1!"
        for email, role, name, org_type in ACCOUNTS:
            user = User.objects.filter(email__iexact=email).first()
            if user is None:
                if role == Role.SUPER_ADMIN:
                    user = User.objects.create_superuser(email, password, full_name=name)
                else:
                    user = User.objects.create_user(email, password, role=role, full_name=name)
                self.stdout.write(f"created {user.public_id} <{email}>")
            else:
                user.set_password(password)
                user.save(update_fields=["password"])
                self.stdout.write(f"updated {user.public_id} <{email}>")
            if org_type:
                org, _ = Organization.objects.get_or_create(
                    name=f"Dev {org_type.label}", org_type=org_type
                )
                add_member(org, user, MembershipRole.OWNER)
        self.stdout.write(self.style.WARNING(f"Dev password for all accounts: {password}"))
