from django.shortcuts import render
from rest_framework.views import APIView
from django.db import transaction
from rest_framework.response import Response
from django.shortcuts import get_list_or_404, get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied, ValidationError
from .models import EmployeePerformance, EmployeePerformanceRejection, EmployeePerformanceScore
from .serializers import MonthlyPerformanceIssueSerializer, PerformanceSchemeSerializer, EmployeePerformanceSerializer, EmployeePerformanceScoreSerializer, EmployeePerformanceDetailSerializer
from accounts.services.authorization import has_permission
from departments.models import CampusDepartment

class MonthlyPerformanceIssueCreateAPIView(
    generics.CreateAPIView
):
    serializer_class = MonthlyPerformanceIssueSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):

        if not self.request.user.is_main_hr:
            raise PermissionDenied(
                "Only Main HR can issue monthly performance."
            )

        serializer.save()
class PerformanceSchemeCreateAPIView(generics.CreateAPIView):

    serializer_class = PerformanceSchemeSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):

        if not self.request.user.is_main_hr:
            raise PermissionDenied(
                "Only Main HR can create performance schemes."
            )

        serializer.save()
class EmployeePerformanceCreateAPIView(
    generics.ListCreateAPIView
):
    permission_classes = [IsAuthenticated]
    queryset = EmployeePerformance.objects.all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return EmployeePerformanceSerializer

        return EmployeePerformanceDetailSerializer

    def get_queryset(self):

        user = self.request.user

        if user.is_main_hr:
            return self.queryset.all()

        allowed_ids = []

        departments = CampusDepartment.objects.filter(
            employees__isnull=False
        ).distinct()

        for department in departments:
            if has_permission(
                user,
                "performance.view",
                campus_department=department
            ):
                allowed_ids.append(department.id)

        return self.queryset.filter(
            issue__campus_department_id__in=allowed_ids
        )

    def perform_create(self, serializer):

        employee = serializer.validated_data["employee"]

        if not has_permission(
            self.request.user,
            "performance.add",
            campus_department=employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to create "
                "employee performance evaluations."
            )

        serializer.save(created_by=self.request.user)
class EmployeePerformanceScoreCreateAPIView(generics.CreateAPIView):

    serializer_class = EmployeePerformanceScoreSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):

        evaluation = serializer.validated_data["evaluation"]

        if not has_permission(
            self.request.user,
            "performance.enter_marks",
            campus_department=evaluation.employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to enter marks."
            )

        if evaluation.status != EmployeePerformance.Status.DRAFT:
            raise ValidationError(
                "Marks can only be entered for draft evaluations."
            )

        serializer.save()
class EmployeePerformanceSubmitAPIView(generics.GenericAPIView):

    permission_classes = [IsAuthenticated]
    queryset = EmployeePerformance.objects.all()

    def post(self, request, pk):

        evaluation = self.get_object()

        if not has_permission(
            request.user,
            "performance.edit",
            campus_department=evaluation.employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to submit this evaluation."
            )

        if evaluation.status != EmployeePerformance.Status.DRAFT:
            raise ValidationError(
                "Only draft evaluations can be submitted."
            )

        if not evaluation.scores.filter(
            obtained_marks__isnull=False
        ).exists():
            raise ValidationError(
                "Enter at least one score before submitting."
            )

        evaluation.status = EmployeePerformance.Status.SUBMITTED
        evaluation.save(update_fields=["status"])

        return Response({
            "message": "Evaluation submitted for approval.",
            "evaluation_id": evaluation.id,
            "status": evaluation.status
        })

class EmployeePerformanceApproveAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        performance = get_object_or_404(
            EmployeePerformance,
            pk=pk
        )

        if not has_permission(
            request.user,
            "performance.approve",
            campus_department=performance.employee.campus_department
        ):
            return Response(
                {"error": "Permission denied."},
                status=status.HTTP_403_FORBIDDEN
            )

        if performance.status != "SUBMITTED":
            return Response(
                {"error": "Only submitted evaluations can be approved."},
                status=status.HTTP_400_BAD_REQUEST
            )

        performance.status = "APPROVED"
        performance.save()

        return Response(
            {"message": "Performance evaluation approved successfully."},
            status=status.HTTP_200_OK
        )
class EmployeePerformanceRejectAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):

        evaluation = get_object_or_404(
            EmployeePerformance.objects.select_for_update(),
            pk=pk
        )

        if not has_permission(
            request.user,
            "performance.approve",
            campus_department=evaluation.employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to reject this evaluation."
            )

        if evaluation.status != EmployeePerformance.Status.SUBMITTED:
            raise ValidationError(
                "Only submitted evaluations can be rejected."
            )

        reason = request.data.get("reason", "")

        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError(
                {"reason": "Rejection reason is required."}
            )

        EmployeePerformanceRejection.objects.create(
            evaluation=evaluation,
            reason=reason.strip(),
            rejected_by=request.user
        )

        evaluation.status = EmployeePerformance.Status.REJECTED
        evaluation.save(update_fields=["status"])

        return Response({
            "message": "Evaluation rejected successfully.",
            "evaluation_id": evaluation.id,
            "status": evaluation.status
        })
class EmployeePerformanceScoreUpdateAPIView(
    generics.UpdateAPIView
):

    serializer_class = EmployeePerformanceScoreSerializer
    permission_classes = [IsAuthenticated]
    queryset = EmployeePerformanceScore.objects.all()

    http_method_names = ["patch", "options"]

    def get_object(self):

        score = super().get_object()

        evaluation = score.evaluation

        if not has_permission(
            self.request.user,
            "performance.enter_marks",
            campus_department=evaluation.employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to update marks."
            )

        if evaluation.status != EmployeePerformance.Status.DRAFT:
            raise ValidationError(
                "Only draft evaluation marks can be updated."
            )

        return score

    def patch(self, request, *args, **kwargs):

        if set(request.data.keys()) - {"obtained_marks"}:
            raise ValidationError(
                "Only obtained_marks can be updated."
            )

        return self.partial_update(
            request, *args, **kwargs
        )
class EmployeePerformanceReopenAPIView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):

        evaluation = get_object_or_404(
            EmployeePerformance.objects.select_for_update(),
            pk=pk
        )

        if not has_permission(
            request.user,
            "performance.edit",
            campus_department=evaluation.employee.campus_department
        ):
            raise PermissionDenied(
                "You do not have permission to reopen this evaluation."
            )

        if evaluation.status != EmployeePerformance.Status.REJECTED:
            raise ValidationError(
                "Only rejected evaluations can be reopened."
            )

        evaluation.status = EmployeePerformance.Status.DRAFT

        evaluation.save(update_fields=["status"])

        return Response({
            "message": "Evaluation reopened for correction.",
            "evaluation_id": evaluation.id,
            "status": evaluation.status
        })
class EmployeePerformanceDetailAPIView(
    generics.RetrieveAPIView
):
    permission_classes = [IsAuthenticated]
    serializer_class = EmployeePerformanceDetailSerializer
    queryset = EmployeePerformance.objects.all()

    def get_object(self):

        evaluation = super().get_object()

        if not has_permission(
            self.request.user,
            "performance.view",
            campus_department=(
                evaluation.issue.campus_department
            )
        ):
            raise PermissionDenied(
                "You do not have permission to view "
                "this evaluation."
            )

        return evaluation