from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase
from rest_framework import status

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

User = get_user_model()


class AuthenticationSecurityTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.main_hr = User.objects.create_user(
            email="mainhr.auth@example.com",
            password="SecureTestPass!123",
            is_main_hr=True
        )

        cls.user = User.objects.create_user(
            email="user.auth@example.com",
            password="SecureTestPass!123"
        )

        cls.other_user = User.objects.create_user(
            email="other.auth@example.com",
            password="SecureTestPass!123"
        )

    def test_unauthenticated_password_change(self):

        response = self.client.post(
            reverse("change-password"),
            {
                "current_password": "SecureTestPass!123",
                "new_password": "NewSecurePass!456"
            },
            format="json"
        )

        self.assertIn(
            response.status_code,
            [status.HTTP_401_UNAUTHORIZED,
             status.HTTP_403_FORBIDDEN]
        )

    def test_wrong_current_password_is_rejected(self):

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("change-password"),
            {
                "current_password": "WrongPassword!123",
                "new_password": "NewSecurePass!456"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("SecureTestPass!123")
        )

    def test_user_can_change_own_password(self):

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("change-password"),
            {
                "current_password": "SecureTestPass!123",
                "new_password": "NewSecurePass!456"
            },
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("NewSecurePass!456")
        )

    def test_regular_user_cannot_reset_password(self):

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse(
                "admin-reset-password",
                args=[self.other_user.pk]
            ),
            {"new_password": "NewSecurePass!456"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_main_hr_can_reset_user_password(self):

        self.client.force_authenticate(user=self.main_hr)

        response = self.client.post(
            reverse(
                "admin-reset-password",
                args=[self.user.pk]
            ),
            {"new_password": "NewSecurePass!456"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.user.refresh_from_db()

        self.assertTrue(
            self.user.check_password("NewSecurePass!456")
        )

    def test_main_hr_cannot_reset_own_password(self):

        self.client.force_authenticate(user=self.main_hr)

        response = self.client.post(
            reverse(
                "admin-reset-password",
                args=[self.main_hr.pk]
            ),
            {"new_password": "NewSecurePass!456"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    def test_logout_blacklists_refresh_token(self):

        token = RefreshToken.for_user(self.user)

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("logout"),
            {"refresh": str(token)},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        with self.assertRaises(TokenError):
            RefreshToken(str(token))

    def test_logout_rejects_another_users_token(self):

        token = RefreshToken.for_user(self.other_user)

        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("logout"),
            {"refresh": str(token)},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # The other user's token must remain valid.
        RefreshToken(str(token))

    def test_password_reset_blacklists_refresh_tokens(self):

        token = RefreshToken.for_user(self.user)

        self.client.force_authenticate(user=self.main_hr)

        response = self.client.post(
            reverse(
                "admin-reset-password",
                args=[self.user.pk]
            ),
            {"new_password": "NewSecurePass!456"},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        with self.assertRaises(TokenError):
            RefreshToken(str(token))

    def test_main_hr_cannot_be_deactivated(self):

        self.client.force_authenticate(user=self.main_hr)

        response = self.client.patch(
            reverse(
                "account-user-detail",
                args=[self.main_hr.pk]
            ),
            {"is_active": False},
            format="json"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        self.main_hr.refresh_from_db()

        self.assertTrue(self.main_hr.is_active)
    def test_main_hr_cannot_change_password_through_user_api(self):
        original_password = "OriginalPass@123"
        new_password = "NewPassword@456"

        self.user.set_password(original_password)
        self.user.save()

        self.client.force_authenticate(user=self.main_hr)

        url = reverse(
            "account-user-detail",
            kwargs={"pk": self.user.pk},
        )

        response = self.client.patch(
            url,
            {"password": new_password},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

        self.user.refresh_from_db()

        self.assertTrue(self.user.check_password(original_password))
        self.assertFalse(self.user.check_password(new_password))