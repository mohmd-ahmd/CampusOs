from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from .models import (
    Organization,
    Trustee,
    Zone,
    ZoneHead,
    Campus,
)

User = get_user_model()


class OrganizationSecurityTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        # Main HR account
        cls.main_hr = User.objects.create_user(
            email="mainhr@test.com",
            password="TestPassword123!"
        )

        cls.main_hr.is_main_hr = True
        cls.main_hr.save()

        # Regular user without permissions
        cls.user = User.objects.create_user(
            email="employee@test.com",
            password="TestPassword123!"
        )

        # Organization
        cls.organization = Organization.objects.create(
            name="Test Trust",
            code="TEST"
        )

        # Zones
        cls.zone1 = Zone.objects.create(
            organization=cls.organization,
            name="Zone One",
            code="Z1"
        )

        cls.zone2 = Zone.objects.create(
            organization=cls.organization,
            name="Zone Two",
            code="Z2"
        )

        # Campuses
        cls.campus1 = Campus.objects.create(
            zone=cls.zone1,
            name="Campus One",
            code="C1"
        )

        cls.campus2 = Campus.objects.create(
            zone=cls.zone2,
            name="Campus Two",
            code="C2"
        )

        # Trustee
        cls.trustee = Trustee.objects.create(
            organization=cls.organization,
            name="Test Trustee",
            designation="Chairman"
        )

        # Zone Head
        cls.zone_head = ZoneHead.objects.create(
            zone=cls.zone1,
            name="Test Head",
            designation="Head"
        )

    def test_unauthenticated_access_is_blocked(self):

        routes = [
            "organization-list",
            "zone-list",
            "campus-list",
            "trustee-list",
            "zone-head-list",
        ]

        for route in routes:

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route)
                )

                self.assertIn(
                    response.status_code,
                    [
                        status.HTTP_401_UNAUTHORIZED,
                        status.HTTP_403_FORBIDDEN,
                    ]
                )

    def test_regular_user_cannot_create_records(self):

        self.client.force_authenticate(
            user=self.user
        )

        routes = [
            "organization-list",
            "zone-list",
            "campus-list",
            "trustee-list",
            "zone-head-list",
        ]

        for route in routes:

            with self.subTest(route=route):

                response = self.client.post(
                    reverse(route),
                    {},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

    def test_regular_user_cannot_update_records(self):

        self.client.force_authenticate(
            user=self.user
        )

        routes = [
            ("organization-detail", self.organization.pk),
            ("zone-detail", self.zone1.pk),
            ("campus-detail", self.campus1.pk),
            ("trustee-detail", self.trustee.pk),
            ("zone-head-detail", self.zone_head.pk),
        ]

        for route, pk in routes:

            with self.subTest(route=route):

                response = self.client.patch(
                    reverse(route, args=[pk]),
                    {"name": "Unauthorized Change"},
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_403_FORBIDDEN
                )

    def test_deletion_is_disabled_for_main_hr(self):

        self.client.force_authenticate(
            user=self.main_hr
        )

        routes = [
            ("organization-detail", self.organization.pk),
            ("zone-detail", self.zone1.pk),
            ("campus-detail", self.campus1.pk),
            ("trustee-detail", self.trustee.pk),
            ("zone-head-detail", self.zone_head.pk),
        ]

        for route, pk in routes:

            with self.subTest(route=route):

                response = self.client.delete(
                    reverse(route, args=[pk])
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_405_METHOD_NOT_ALLOWED
                )

    def test_main_hr_can_view_records(self):

        self.client.force_authenticate(
            user=self.main_hr
        )

        routes = [
            "organization-list",
            "zone-list",
            "campus-list",
            "trustee-list",
            "zone-head-list",
        ]

        for route in routes:

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

    def test_regular_user_cannot_view_trustees(self):

        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.get(
            reverse("trustee-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_regular_user_cannot_view_zone_heads(self):

        self.client.force_authenticate(
            user=self.user
        )

        response = self.client.get(
            reverse("zone-head-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_regular_user_cannot_view_unassigned_records(self):

        self.client.force_authenticate(
            user=self.user
        )

        routes = [
            "organization-list",
            "zone-list",
            "campus-list",
        ]

        for route in routes:

            with self.subTest(route=route):

                response = self.client.get(
                    reverse(route)
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_200_OK
                )

                data = response.data

                if isinstance(data, dict):
                    data = data["results"]

                self.assertEqual(len(data), 0)