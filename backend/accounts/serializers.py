from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from rest_framework import serializers

from django.core.exceptions import ValidationError as DjangoValidationError

from .models import (
    Permission,
    UserAccessAssignment,
    UserAccessAssignmentPermissions,
)
User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8,
        trim_whitespace=False,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "password",
            "is_active",
            "is_main_hr",
        ]

        read_only_fields = [
            "id",
            "is_main_hr",
        ]

    def validate(self, attrs):
        password = attrs.get("password")

        # Password is required when creating a user
        if self.instance is None and not password:
            raise serializers.ValidationError({
                "password": "Password is required."
            })

        # Prevent password changes through the general User API
        if self.instance and "password" in attrs:
            raise serializers.ValidationError({
                "password": "Use the dedicated password reset endpoint."
            })

        # Prevent Main HR deactivation
        if self.instance and self.instance.is_main_hr:
            if attrs.get("is_active") is False:
                raise serializers.ValidationError({
                    "is_active": "Main HR cannot be deactivated."
                })

        # Validate password strength during user creation
        if password:
            try:
                validate_password(password, self.instance)
            except DjangoValidationError as error:
                raise serializers.ValidationError({
                    "password": error.messages
                })

        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")

        user = User.objects.create_user(
            password=password,
            **validated_data,
        )

        return user

    def update(self, instance, validated_data):
        return super().update(instance, validated_data)
class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission

        fields = [
            "id",
            "code",
            "name",
            "module",
            "description",
        ]

        read_only_fields = fields
class UserAccessAssignmentSerializer(
    serializers.ModelSerializer
):
    class Meta:
        model = UserAccessAssignment

        fields = [
            "id",
            "user",
            "scope_type",
            "organization",
            "zone",
            "campus",
            "campus_department",
            "is_active",
            "created_by",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_by",
            "created_at",
        ]
    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)

        instance.save()

        return instance
    def validate(self, attrs):
        if self.instance:
            assignment = UserAccessAssignment(
                **{
                    field.name: getattr(
                        self.instance,
                        field.name
                    )
                    for field in self.instance._meta.fields
                }
            )

            assignment._state.adding = False
            assignment._state.db = self.instance._state.db

            for field, value in attrs.items():
                setattr(assignment, field, value)

        else:
            assignment = UserAccessAssignment(**attrs)

        try:
            assignment.full_clean()

        except DjangoValidationError as error:
            raise serializers.ValidationError(
                error.message_dict
                if hasattr(error, "message_dict")
                else error.messages
            )

        return attrs
    
class UserAccessAssignmentPermissionsSerializer(
    serializers.ModelSerializer
):
    class Meta:
        model = UserAccessAssignmentPermissions

        fields = [
            "id",
            "assignment",
            "permission",
            "effect",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
        ]
class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate_current_password(self, value):
        user = self.context["request"].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                "Current password is incorrect."
            )

        return value

    def validate_new_password(self, value):
        user = self.context["request"].user

        validate_password(value, user=user)

        return value
class AdminResetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate_new_password(self, value):
        from django.contrib.auth.password_validation import validate_password

        validate_password(value, self.instance)
        return value

    def save(self):
        user = self.instance
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])

        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )

        tokens = OutstandingToken.objects.filter(user=user)

        for token in tokens:
            BlacklistedToken.objects.get_or_create(token=token)

        return user