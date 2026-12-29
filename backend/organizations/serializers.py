from rest_framework import serializers

from .models import (
    Organization,
    Trustee,
    Zone,
    ZoneHead,
    Campus,
)


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "code",
            "email",
            "phone",
            "address",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
    def validate(self, attrs):
        if self.instance and attrs.get("is_active") is False:
            if self.instance.zones.filter(is_active=True).exists():
                raise serializers.ValidationError({
                    "is_active": "Deactivate all active zones first."
                })

        return attrs

class TrusteeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trustee
        fields = [
            "id",
            "organization",
            "name",
            "designation",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = [
            "id",
            "organization",
            "name",
            "code",
            "address",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
    def validate(self, attrs):
        organization = attrs.get(
            "organization",
            self.instance.organization if self.instance else None
        )

        is_active = attrs.get(
            "is_active",
            self.instance.is_active if self.instance else True
        )

        if is_active and organization and not organization.is_active:
            raise serializers.ValidationError({
                "organization": "The trust is inactive."
            })

        if self.instance and not is_active:
            if self.instance.campuses.filter(is_active=True).exists():
                raise serializers.ValidationError({
                    "is_active": "Deactivate all active campuses first."
                })

        return attrs

class ZoneHeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ZoneHead
        fields = [
            "id",
            "zone",
            "name",
            "designation",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = [
            "id",
            "zone",
            "name",
            "code",
            "address",
            "contact_number",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
    def validate(self, attrs):
        zone = attrs.get(
            "zone",
            self.instance.zone if self.instance else None
        )

        is_active = attrs.get(
            "is_active",
            self.instance.is_active if self.instance else True
        )

        if is_active and zone:
            if not zone.is_active or not zone.organization.is_active:
                raise serializers.ValidationError({
                    "zone": "The zone or trust is inactive."
                })

        return attrs