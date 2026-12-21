from django.shortcuts import render
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from .serializers import MonthlyPerformanceIssueSerializer, PerformanceSchemeSerializer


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
# Create your views here.
