import json
from unittest.mock import patch

from django.test.runner import DiscoverRunner
from rest_framework.test import APIClient


def redact_sensitive_data(data):
    sensitive_fields = {
        "password",
        "old_password",
        "new_password",
        "confirm_password",
        "access",
        "refresh",
        "token",
    }

    if isinstance(data, dict):
        return {
            key: (
                "********"
                if str(key).lower() in sensitive_fields
                else redact_sensitive_data(value)
            )
            for key, value in data.items()
        }

    if isinstance(data, (list, tuple)):
        return [
            redact_sensitive_data(item)
            for item in data
        ]

    return data


original_request = APIClient.request


def verbose_request(self, **kwargs):
    response = original_request(self, **kwargs)

    method = kwargs.get("REQUEST_METHOD", "UNKNOWN")
    path = kwargs.get("PATH_INFO", "UNKNOWN")
    query = kwargs.get("QUERY_STRING", "")

    print("\n" + "=" * 60)
    print("API TEST REPORT")
    print("=" * 60)

    print(f"Method: {method}")
    print(f"Endpoint: {path}")

    if query:
        print(f"Query: {query}")

    print(f"Status Code: {response.status_code}")

    if hasattr(response, "data"):
        data = redact_sensitive_data(response.data)

        print("\nResponse Data:")

        print(
            json.dumps(
                data,
                indent=4,
                ensure_ascii=False,
                default=str,
            )
        )
    else:
        print("\nNo structured response data.")

    print("=" * 60 + "\n")

    return response


class VerboseAPITestRunner(DiscoverRunner):

    def run_tests(self, test_labels, **kwargs):

        with patch.object(
            APIClient,
            "request",
            verbose_request,
        ):
            return super().run_tests(
                test_labels,
                **kwargs,
            )