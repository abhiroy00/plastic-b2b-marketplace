"""Fill a development database with a synthetic, end-to-end marketplace for demos.

Development only (refuses otherwise). Every person and company is fictional, every email
is ``@example.test`` and every company name ends in "(Demo)". All records are created
through the real domain services (RFQ -> assignment -> quotation -> order -> payment ->
dispatch -> review), so every screen shows data that the real workflow could produce.

Run ``seed_dev_users`` first; this command reuses its three accounts and adds more.
"""

import random
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.assignments.services import accept_assignment, assign_sellers
from apps.catalog.models import (
    AttributeDataType,
    MaterialAttribute,
    MaterialCategory,
    MaterialGrade,
)
from apps.catalog.services import set_specification
from apps.communications.models import MessageAudience
from apps.communications.services import post_admin_message, post_customer_message
from apps.inventory.models import InventoryTransactionType, SellerListing
from apps.inventory.services import adjust_inventory, approve_listing, create_listing
from apps.logistics.services import (
    complete_order,
    dispatch_order,
    mark_shipment_delivered,
    mark_shipment_in_transit,
)
from apps.orders.models import Order
from apps.organizations.models import MembershipRole, Organization, OrganizationType
from apps.organizations.services import add_member, upsert_profile
from apps.payments.services import confirm_payment, create_payment_order
from apps.quotations.services import approve_quotation, share_quotation, submit_quotation
from apps.requirements.models import Requirement
from apps.requirements.services import submit_requirement
from apps.reviews.services import create_review
from apps.sellers.models import SellerProfile, SellerVerificationStatus
from apps.sellers.services import get_or_create_seller_profile

MARKER_EMAIL = "seller2@example.test"

CATEGORIES = [
    (
        "Polypropylene (PP)",
        "Homopolymer, random and impact copolymer grades for injection "
        "moulding, raffia, film and fibre.",
    ),
    ("HDPE", "High-density polyethylene for blow moulding, film, pipe and injection."),
    ("LDPE / LLDPE", "Low and linear low-density polyethylene for film and lamination."),
    ("PVC Resin", "Suspension PVC resins by K-value for pipe, profile and film."),
    ("PET Chips", "Bottle, textile and sheet grade PET chips."),
    ("ABS / Styrenics", "ABS, GPPS and HIPS for appliances, toys and packaging."),
    ("Engineering Plastics", "Polycarbonate, nylon, PBT and other engineering grades."),
    ("Masterbatch", "Colour, black, white and additive masterbatches."),
    ("Recycled Granules", "Reprocessed PP, PE and other granules for non-critical parts."),
]

# (category index, grade name, code, application, type, mfi, density, base price /kg)
GRADES = [
    (0, "PP Homopolymer Injection", "PPH-I11", "Injection moulding", "Prime", "11", "0.90", 98),
    (0, "PP Homopolymer Injection HF", "PPH-I25", "Injection moulding", "Prime", "25", "0.90", 101),
    (0, "PP Raffia Grade", "PPH-R35", "Raffia / tape", "Prime", "3.5", "0.90", 96),
    (0, "PP Impact Copolymer", "PPC-I12", "Injection moulding", "Prime", "12", "0.90", 104),
    (0, "PP Random Copolymer", "PPR-10", "Injection moulding", "Prime", "10", "0.90", 108),
    (0, "PP Fibre Grade", "PPH-F35", "Fibre / non-woven", "Prime", "35", "0.90", 103),
    (0, "PP BOPP Film Grade", "PPH-B30", "BOPP / cast film", "Prime", "3.0", "0.90", 99),
    (0, "PP Thermoforming Grade", "PPH-T20", "Thermoforming", "Prime", "2.0", "0.90", 100),
    (1, "HDPE Blow Moulding", "HD-B035", "Blow moulding", "Prime", "0.35", "0.954", 106),
    (1, "HDPE Film Grade", "HD-F005", "Film", "Prime", "0.05", "0.950", 104),
    (1, "HDPE Pipe Grade PE100", "HD-P100", "Pipe", "Prime", "0.2", "0.959", 110),
    (1, "HDPE Injection Moulding", "HD-I08", "Injection moulding", "Prime", "8", "0.956", 103),
    (2, "LLDPE Film (Butene)", "LL-F10B", "Film", "Prime", "1.0", "0.918", 102),
    (2, "LLDPE Rotomoulding", "LL-R50", "Rotomoulding", "Prime", "5.0", "0.935", 107),
    (2, "LDPE Lamination Grade", "LD-L07", "Lamination", "Prime", "7.0", "0.918", 112),
    (3, "PVC Suspension Resin K67", "PVC-K67", "Pipe", "Prime", None, "1.40", 79),
    (3, "PVC Suspension Resin K57", "PVC-K57", "Bottles / film", "Prime", None, "1.40", 82),
    (4, "PET Bottle Grade", "PET-B080", "Bottles", "Prime", None, "1.40", 88),
    (4, "PET Textile Grade", "PET-T064", "Fibre / non-woven", "Prime", None, "1.38", 84),
    (5, "ABS General Purpose", "ABS-GP22", "Injection moulding", "Prime", "22", "1.04", 162),
    (5, "GPPS Crystal", "GPPS-08", "Injection moulding", "Prime", "8", "1.05", 128),
    (5, "HIPS High Impact", "HIPS-05", "Thermoforming", "Prime", "5", "1.04", 132),
    (6, "Polycarbonate Black", "PC-BK10", "Injection moulding", "Prime", "10", "1.20", 238),
    (6, "Nylon 6 Natural", "PA6-N", "Injection moulding", "Prime", None, "1.13", 214),
    (6, "PBT Glass-filled 30%", "PBT-GF30", "Injection moulding", "Prime", None, "1.53", 246),
    (7, "Black Masterbatch 40%", "MB-BK40", "Colouring", "Prime", None, None, 145),
    (7, "White Masterbatch TiO2", "MB-WH60", "Colouring", "Prime", None, None, 172),
    (7, "Colour Masterbatch (custom)", "MB-CLR", "Colouring", "Prime", None, None, 160),
    (8, "PP Recycled Granules", "RPP-08", "Injection moulding", "Recycled", "8", "0.91", 72),
    (8, "HDPE Recycled Granules", "RHD-03", "Blow moulding", "Recycled", "0.3", "0.95", 76),
    (8, "LDPE Recycled Granules", "RLD-02", "Film", "Recycled", "2.0", "0.92", 70),
]
EXTRA_SPECS = {
    "PVC-K67": ("K-value", "67"),
    "PVC-K57": ("K-value", "57"),
    "PET-B080": ("Intrinsic viscosity", "0.80"),
    "PET-T064": ("Intrinsic viscosity", "0.64"),
}

# (email, company, city, state) - the first entry reuses the seed_dev_users seller.
SELLERS = [
    ("seller@example.test", None, "Ahmedabad", "Gujarat"),
    ("seller2@example.test", "Bhiwandi Polymers (Demo)", "Bhiwandi", "Maharashtra"),
    ("seller3@example.test", "Narela Resins (Demo)", "Narela", "Delhi"),
    ("seller4@example.test", "Silvassa Plastochem (Demo)", "Silvassa", "Dadra and Nagar Haveli"),
    ("seller5@example.test", "Kanpur Polymer Traders (Demo)", "Kanpur", "Uttar Pradesh"),
    ("seller6@example.test", "Vapi Masterbatch Works (Demo)", "Vapi", "Gujarat"),
]
PENDING_SELLER = ("seller7@example.test", "Balaji Resins (Demo)", "Rajkot", "Gujarat")

CUSTOMERS = [
    ("customer@example.test", None, "New Delhi", "Delhi"),
    ("customer2@example.test", "Pune Packaging Industries (Demo)", "Pune", "Maharashtra"),
    ("customer3@example.test", "Jaipur Moulders (Demo)", "Jaipur", "Rajasthan"),
    ("customer4@example.test", "Ludhiana Woven Sacks (Demo)", "Ludhiana", "Punjab"),
]

REVIEW_TEXT = [
    (5, "Material matched the TDS exactly, consistent MFI across lots. Dispatch on time."),
    (5, "Good packaging and quick response. Will order again."),
    (4, "Good price and quality. A few bags were damaged in transit; admin resolved it."),
    (4, "Consistent quality, delivery took one extra day."),
    (5, "Excellent grade, smooth processing on our machines."),
    (3, "Quality fine, but dispatch was delayed by two days."),
]


class Command(BaseCommand):
    help = "Seed a synthetic demo marketplace (development only). Run seed_dev_users first."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password for the new demo accounts.")

    def handle(self, *args, **options):
        if settings.ENVIRONMENT != "development" or not settings.DEBUG:
            raise CommandError("seed_demo_marketplace runs only in development with DEBUG on.")
        if User.objects.filter(email__iexact=MARKER_EMAIL).exists():
            self.stdout.write("Demo marketplace already seeded - nothing to do.")
            return
        self.admin = User.objects.filter(role=Role.SUPER_ADMIN).order_by("created_at").first()
        if self.admin is None or not User.objects.filter(email="seller@example.test").exists():
            raise CommandError("Run `manage.py seed_dev_users` first.")
        self.password = options["password"] or "Dev-Only-Pass-1234!"
        # Deterministic demo data, not security-sensitive: the same demo every time.
        self.rng = random.Random(20261205)  # noqa: S311  # nosec B311
        self.now = timezone.now()

        with transaction.atomic():
            grades = self._catalog()
            sellers = self._sellers()
            listings = self._listings(sellers, grades)
            customers = self._customers()
            self._pending_seller()
            self._workflows(customers, sellers, listings, grades)
        self.stdout.write(self.style.SUCCESS("Demo marketplace seeded."))
        self.stdout.write(
            "Accounts: seller2..7@example.test, customer2..4@example.test "
            f"(password: {self.password}) plus the seed_dev_users accounts."
        )

    # --- catalog --------------------------------------------------------------------------

    def _catalog(self) -> list[MaterialGrade]:
        categories = [
            MaterialCategory.objects.get_or_create(name=name, defaults={"description": desc})[0]
            for name, desc in CATEGORIES
        ]
        attr = {
            "MFI": self._attribute("MFI", "g/10 min", AttributeDataType.NUMBER),
            "Density": self._attribute("Density", "g/cm³", AttributeDataType.NUMBER),
            "Application": self._attribute("Application", "", AttributeDataType.TEXT),
            "Type": self._attribute(
                "Type", "", AttributeDataType.CHOICE, choices=["Prime", "Recycled"]
            ),
            "K-value": self._attribute("K-value", "", AttributeDataType.NUMBER),
            "Intrinsic viscosity": self._attribute(
                "Intrinsic viscosity", "dl/g", AttributeDataType.NUMBER
            ),
        }
        grades = []
        for cat, name, code, application, kind, mfi, density, _price in GRADES:
            grade, _ = MaterialGrade.objects.get_or_create(
                category=categories[cat],
                name=name,
                defaults={
                    "code": code,
                    "description": f"{name} for {application.lower()}. "
                    f"{'Virgin (prime) material' if kind == 'Prime' else 'Recycled material'}"
                    " from KYC-verified sellers.",
                },
            )
            set_specification(grade, attr["Application"], application)
            set_specification(grade, attr["Type"], kind)
            if mfi:
                set_specification(grade, attr["MFI"], mfi)
            if density:
                set_specification(grade, attr["Density"], density)
            if code in EXTRA_SPECS:
                extra_name, value = EXTRA_SPECS[code]
                set_specification(grade, attr[extra_name], value)
            grades.append(grade)
        return grades

    def _attribute(self, name, unit, data_type, choices=None) -> MaterialAttribute:
        return MaterialAttribute.objects.get_or_create(
            name=name,
            category=None,
            defaults={"unit": unit, "data_type": data_type, "choices": choices or []},
        )[0]

    # --- parties ----------------------------------------------------------------------------

    def _party(self, email, company, city, state, role, org_type) -> tuple[User, Organization]:
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User.objects.create_user(
                email, self.password, role=role, full_name=(company or email).split(" (")[0]
            )
        membership = user.memberships.select_related("organization").first()
        if membership is None:
            org = Organization.objects.create(name=company, org_type=org_type)
            add_member(org, user, MembershipRole.OWNER)
        else:
            org = membership.organization
        if user.email_verified_at is None:
            user.email_verified_at = self.now
            user.save(update_fields=["email_verified_at"])
        upsert_profile(
            org,
            {
                "registered_city": city,
                "registered_state": state,
                "contact_email": email,
                "gst_number": f"{self.rng.randint(10, 37)}DEMO{self.rng.randint(1000, 9999)}Z1",
            },
        )
        return user, org

    def _sellers(self) -> list[tuple[User, SellerProfile]]:
        sellers = []
        for email, company, city, state in SELLERS:
            user, org = self._party(
                email, company, city, state, Role.SELLER, OrganizationType.SELLER
            )
            profile = get_or_create_seller_profile(org)
            profile.status = SellerVerificationStatus.APPROVED
            profile.submitted_at = profile.reviewed_at = self.now - timedelta(days=150)
            profile.reviewed_by = self.admin
            profile.save(update_fields=["status", "submitted_at", "reviewed_at", "reviewed_by"])
            sellers.append((user, profile))
        return sellers

    def _pending_seller(self) -> None:
        email, company, city, state = PENDING_SELLER
        _user, org = self._party(email, company, city, state, Role.SELLER, OrganizationType.SELLER)
        profile = get_or_create_seller_profile(org)
        profile.status = SellerVerificationStatus.UNDER_REVIEW
        profile.submitted_at = self.now - timedelta(hours=20)
        profile.save(update_fields=["status", "submitted_at"])

    def _customers(self) -> list[tuple[User, Organization]]:
        return [
            self._party(email, company, city, state, Role.CUSTOMER, OrganizationType.CUSTOMER)
            for email, company, city, state in CUSTOMERS
        ]

    # --- offers -----------------------------------------------------------------------------

    def _listings(self, sellers, grades) -> dict:
        """Each seller offers a deterministic subset of grades; a few stay pending admin
        approval so the moderation queue is not empty."""
        listings: dict = {}
        base_price = {grade.pk: GRADES[i][7] for i, grade in enumerate(grades)}
        for index, (_user, profile) in enumerate(sellers):
            chosen = [g for i, g in enumerate(grades) if (i + index) % 3 != 0 or index == 0]
            for position, grade in enumerate(chosen):
                factor = Decimal(str(self.rng.uniform(0.96, 1.06)))
                price = (Decimal(base_price[grade.pk]) * factor).quantize(Decimal("1"))
                listing = create_listing(
                    profile,
                    {
                        "grade": grade,
                        "price_per_kg": price,
                        "display_unit": "mt",
                        "moq_kg": Decimal(self.rng.choice([250, 500, 1000, 1000, 2000, 5000])),
                        "packaging": "25 kg bag",
                        "lead_time_days": self.rng.randint(2, 7),
                        "hsn_code": "3902" if grade.category.name.startswith("Poly") else "3901",
                    },
                )
                if index > 0 and position == len(chosen) - 1:
                    continue  # left pending approval for the admin moderation demo
                approve_listing(listing, actor=self.admin)
                stock = self.rng.choice([0, 4000, 18000, 40000, 64000, 120000, 120000])
                adjust_inventory(
                    listing,
                    change_kg=Decimal(stock or 1),
                    transaction_type=InventoryTransactionType.RESTOCK,
                    note="Opening stock (demo)",
                    actor=None,
                )
                if stock == 0:
                    adjust_inventory(
                        listing,
                        change_kg=Decimal(-1),
                        transaction_type=InventoryTransactionType.ADJUSTMENT,
                        note="Sold out (demo)",
                        actor=None,
                    )
                listings[(profile.pk, grade.pk)] = listing
        return listings

    def _top_up(self, listing: SellerListing, quantity: Decimal) -> None:
        available = listing.inventory.quantity_available_kg
        if available < quantity:
            adjust_inventory(
                listing,
                change_kg=quantity - available + Decimal("10000"),
                transaction_type=InventoryTransactionType.RESTOCK,
                note="Restock (demo)",
                actor=None,
            )
            listing.inventory.refresh_from_db()

    # --- workflows --------------------------------------------------------------------------

    def _workflows(self, customers, sellers, listings, grades) -> None:
        main_customer = customers[0]
        main_seller = sellers[0]
        stages = (
            # (customer, seller, grade index, quantity kg, final stage)
            [
                (customers[i % 4], sellers[i % 6], i * 7 % 31, 5000 * (1 + i % 5), "reviewed")
                for i in range(1, 15)
            ]
            + [
                (main_customer, main_seller, 0, 25000, "in_transit"),
                (main_customer, sellers[2], 12, 10000, "payment_pending"),
                (main_customer, sellers[3], 8, 15000, "delivered"),
                (main_customer, main_seller, 2, 20000, "reviewed"),
                (main_customer, sellers[1], 19, 2000, "reviewed"),
                (customers[1], main_seller, 8, 10000, "processing"),
                (customers[2], main_seller, 3, 8000, "processing"),
                (customers[3], main_seller, 13, 6000, "dispatched"),
                (customers[1], sellers[4], 4, 12000, "quote_pending_review"),
                (customers[2], main_seller, 9, 9000, "quote_pending_review"),
            ]
        )
        for offset, (customer, seller, grade_index, qty, stage) in enumerate(stages):
            grade = grades[grade_index]
            listing = listings.get((seller[1].pk, grade.pk))
            if listing is None:
                listing = self._any_listing(listings, seller, grade, grades)
            self._run(customer, seller, listing, Decimal(qty), stage, days_ago=120 - offset * 4)

        # Customer has three admin-reviewed quotations to compare for one RFQ: pick a grade
        # that all three sellers actually offer.
        trio = sellers[:3]
        shared_grade = next(g for g in grades if all((p.pk, g.pk) in listings for _u, p in trio))
        self._multi_quote(main_customer, trio, shared_grade, Decimal(40000), listings)
        # Open Mode A requirements waiting for admin assignment.
        for customer, grade_index, qty in [
            (main_customer, 0, 40000),
            (customers[1], 12, 15000),
            (customers[3], 2, 30000),
            (customers[2], 19, 3000),
        ]:
            self._requirement(customer, grades[grade_index], Decimal(qty))
        # Requests waiting for the main seller to accept or reject (one admin-assigned, one
        # direct Mode B).
        requirement = self._requirement(customers[2], grades[12], Decimal(8000))
        assign_sellers(requirement, [main_seller[1]], actor=self.admin)
        mode_b_listing = self._any_listing(listings, main_seller, grades[8], grades)
        user, org = customers[1]
        submit_requirement(
            org,
            created_by=user,
            data={
                "category": mode_b_listing.grade.category,
                "grade": mode_b_listing.grade,
                "quantity_kg": Decimal(10000),
                "delivery_city": "Pune",
                "delivery_state": "Maharashtra",
                "notes": "25 kg HDPE-woven bags. Unloading Mon-Sat, 9am-6pm.",
            },
            selected_seller_profile=main_seller[1],
        )

    def _any_listing(self, listings, seller, grade, grades) -> SellerListing:
        for (profile_pk, grade_pk), listing in listings.items():
            if profile_pk == seller[1].pk and grade_pk == grade.pk:
                return listing
        return next(v for (p, _g), v in listings.items() if p == seller[1].pk)

    def _requirement(self, customer, grade, quantity) -> Requirement:
        user, org = customer
        city, state = org.profile.registered_city, org.profile.registered_state
        return submit_requirement(
            org,
            created_by=user,
            data={
                "category": grade.category,
                "grade": grade,
                "quantity_kg": quantity,
                "delivery_city": city,
                "delivery_state": state,
                "notes": "Need consistent MFI across lots. 25 kg bags.",
            },
        )

    def _quote(self, assignment, seller_user, listing, quantity):
        accept_assignment(assignment, actor=seller_user)
        return submit_quotation(
            assignment,
            data={
                "listing": listing,
                "price_per_kg": listing.price_per_kg,
                "quantity_kg": quantity,
                "delivery_terms": f"Delivery in {listing.lead_time_days} days, freight included",
                "payment_terms": "100% advance",
            },
            actor=seller_user,
        )

    def _multi_quote(self, customer, sellers, grade, quantity, listings) -> None:
        requirement = self._requirement(customer, grade, quantity)
        assignments = assign_sellers(requirement, [p for _u, p in sellers], actor=self.admin)
        by_profile = {p.pk: u for u, p in sellers}
        for assignment in assignments:
            seller_user = by_profile[assignment.seller_profile_id]
            listing = listings[(assignment.seller_profile_id, grade.pk)]
            self._top_up(listing, quantity)
            quotation = self._quote(assignment, seller_user, listing, quantity)
            share_quotation(quotation, actor=self.admin)

    def _run(self, customer, seller, listing, quantity, stage, *, days_ago: int) -> None:
        customer_user, _org = customer
        seller_user, seller_profile = seller
        self._top_up(listing, quantity)
        requirement = self._requirement(customer, listing.grade, quantity)
        (assignment,) = assign_sellers(requirement, [seller_profile], actor=self.admin)
        quotation = self._quote(assignment, seller_user, listing, quantity)
        if stage == "quote_pending_review":
            self._backdate(requirement, days_ago)
            return
        share_quotation(quotation, actor=self.admin)
        approve_quotation(quotation, actor=customer_user)
        order = Order.objects.get(quotation=quotation)
        if stage != "payment_pending":
            create_payment_order(order, actor=customer_user)
            confirm_payment(
                order, razorpay_payment_id=f"pay_demo_{order.public_id}", actor=customer_user
            )
        if stage in {"dispatched", "in_transit", "delivered", "reviewed"}:
            dispatch_order(
                order,
                carrier_name="Demo Roadways",
                tracking_reference=f"LR-DEMO-{self.rng.randint(100000, 999999)}",
                actor=seller_user,
            )
        if stage in {"in_transit", "delivered", "reviewed"}:
            mark_shipment_in_transit(order, actor=seller_user)
            post_customer_message(
                assignment,
                actor=customer_user,
                body="Please ask the transporter to arrive before 4 pm.",
            )
            post_admin_message(
                assignment,
                actor=self.admin,
                audience=MessageAudience.CUSTOMER,
                body="The seller has dispatched your order; tracking reference added.",
            )
        if stage in {"delivered", "reviewed"}:
            mark_shipment_delivered(order, actor=seller_user)
        if stage == "reviewed":
            complete_order(order, actor=customer_user)
            rating, comment = self.rng.choice(REVIEW_TEXT)
            create_review(order, actor=customer_user, rating=rating, comment=comment)
        self._backdate(requirement, days_ago, order=Order.objects.get(pk=order.pk))

    def _backdate(self, requirement, days_ago: int, order=None) -> None:
        """Spread records over the last few months so trend charts are not one flat day."""
        when = self.now - timedelta(days=max(days_ago, 1), hours=self.rng.randint(0, 20))
        Requirement.objects.filter(pk=requirement.pk).update(created_at=when)
        if order is not None:
            Order.objects.filter(pk=order.pk).update(created_at=when + timedelta(days=1))
