"""Synthetic test data only. Phase 4: canonical material catalog."""

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.catalog.models import AttributeDataType, MaterialCategory
from apps.catalog.services import set_specification

from .factories import MaterialAttributeFactory, MaterialCategoryFactory, MaterialGradeFactory

pytestmark = pytest.mark.django_db

CATEGORIES_URL = "/api/v1/catalog/categories/"
ATTRIBUTES_URL = "/api/v1/catalog/attributes/"
GRADES_URL = "/api/v1/catalog/grades/"


def test_anonymous_cannot_read_catalog(client):
    assert client.get(CATEGORIES_URL).status_code == 401


def test_any_authenticated_role_can_read_categories(client, do_login, customer, seller, admin_user):
    MaterialCategoryFactory()
    for user in (customer, seller, admin_user):
        do_login(client, user)
        r = client.get(CATEGORIES_URL)
        assert r.status_code == 200, r.json()
        assert r.json()["count"] >= 1


def test_only_super_admin_can_create_category(client, do_login, csrf, customer, admin_user):
    do_login(client, customer)
    r = client.post(CATEGORIES_URL, {"name": "Polyethylene"}, format="json", **csrf(client))
    assert r.status_code == 403

    do_login(client, admin_user)
    r = client.post(CATEGORIES_URL, {"name": "Polyethylene"}, format="json", **csrf(client))
    assert r.status_code == 201
    assert r.json()["slug"] == "polyethylene"


def test_inactive_category_hidden_from_non_admin(client, do_login, customer, admin_user):
    MaterialCategoryFactory(name="Hidden", is_active=False)
    do_login(client, customer)
    r = client.get(CATEGORIES_URL)
    assert "Hidden" not in [c["name"] for c in r.json()["results"]]

    do_login(client, admin_user)
    r = client.get(CATEGORIES_URL)
    assert "Hidden" in [c["name"] for c in r.json()["results"]]


def test_grade_requires_unique_name_per_category():
    category = MaterialCategoryFactory()
    MaterialGradeFactory(category=category, name="H030SG")
    with pytest.raises(IntegrityError):
        MaterialGradeFactory(category=category, name="H030SG")


def test_set_specification_numeric():
    grade = MaterialGradeFactory()
    attribute = MaterialAttributeFactory(
        category=grade.category, data_type=AttributeDataType.NUMBER
    )
    spec = set_specification(grade, attribute, "3.5")
    assert spec.value_number == pytest.approx(3.5)


def test_set_specification_rejects_attribute_from_a_different_category():
    other_category = MaterialCategoryFactory()
    grade = MaterialGradeFactory()
    attribute = MaterialAttributeFactory(
        category=other_category, data_type=AttributeDataType.NUMBER
    )
    with pytest.raises(ValidationError):
        set_specification(grade, attribute, "1")


def test_grade_list_includes_specifications(client, do_login, customer):
    grade = MaterialGradeFactory()
    attribute = MaterialAttributeFactory(
        category=grade.category, data_type=AttributeDataType.NUMBER
    )
    set_specification(grade, attribute, "2.1")
    do_login(client, customer)
    r = client.get(f"{GRADES_URL}{grade.id}/")
    assert r.status_code == 200
    assert r.json()["specifications"][0]["value_number"] == "2.1000"


def test_set_specification_endpoint_returns_the_new_value_immediately(
    client, do_login, csrf, admin_user
):
    grade = MaterialGradeFactory()
    attribute = MaterialAttributeFactory(
        category=grade.category, data_type=AttributeDataType.NUMBER
    )
    do_login(client, admin_user)
    r = client.post(
        f"{GRADES_URL}{grade.id}/specifications/",
        {"attribute": str(attribute.id), "value": "4.2"},
        format="json",
        **csrf(client),
    )
    assert r.status_code == 201, r.json()
    assert r.json()["specifications"][0]["value_number"] == "4.2000"


def test_grade_tds_download_requires_authentication(client, admin_user, do_login, csrf):
    from django.core.files.uploadedfile import SimpleUploadedFile

    grade = MaterialGradeFactory()
    do_login(client, admin_user)
    pdf = SimpleUploadedFile("tds.pdf", b"%PDF-1.4 tds", content_type="application/pdf")
    r = client.post(
        f"{GRADES_URL}{grade.id}/documents/",
        {"tds_file": pdf},
        format="multipart",
        **csrf(client),
    )
    assert r.status_code == 200, r.json()
    tds_url = r.json()["tds_url"]
    assert tds_url

    anon = client.__class__()
    assert anon.get(tds_url).status_code == 401

    r = client.get(tds_url)
    assert r.status_code == 200
    assert b"".join(r.streaming_content) == b"%PDF-1.4 tds"


def test_category_count(db):
    assert MaterialCategory.objects.count() == 0
    MaterialCategoryFactory()
    assert MaterialCategory.objects.count() == 1
