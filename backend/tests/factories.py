"""Synthetic test data only. Never use real names, emails or business data."""

import factory

from apps.accounts.models import Role, User
from apps.catalog.models import (
    AttributeDataType,
    MaterialAttribute,
    MaterialCategory,
    MaterialGrade,
)
from apps.organizations.models import Organization, OrganizationType

TEST_PASSWORD = "Synthetic-Pass-4821!"


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"user{n}@example.test")
    full_name = factory.Sequence(lambda n: f"Test User {n}")
    role = Role.CUSTOMER

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop("password", TEST_PASSWORD)
        role = kwargs.pop("role")
        email = kwargs.pop("email")
        if role == Role.SUPER_ADMIN:
            return model_class.objects.create_superuser(email, password, **kwargs)
        return model_class.objects.create_user(email, password, role=role, **kwargs)


class CustomerFactory(UserFactory):
    role = Role.CUSTOMER


class SellerFactory(UserFactory):
    role = Role.SELLER


class AdminFactory(UserFactory):
    role = Role.SUPER_ADMIN


class OrganizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organization

    name = factory.Sequence(lambda n: f"Test Org {n}")
    org_type = OrganizationType.CUSTOMER


class MaterialCategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MaterialCategory

    name = factory.Sequence(lambda n: f"Test Category {n}")


class MaterialAttributeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MaterialAttribute

    name = factory.Sequence(lambda n: f"Test Attribute {n}")
    data_type = AttributeDataType.NUMBER


class MaterialGradeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MaterialGrade

    category = factory.SubFactory(MaterialCategoryFactory)
    name = factory.Sequence(lambda n: f"Test Grade {n}")
