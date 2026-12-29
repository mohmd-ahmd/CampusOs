from rest_framework.routers import DefaultRouter

from .views import (
    OrganizationViewSet,
    TrusteeViewSet,
    ZoneViewSet,
    ZoneHeadViewSet,
    CampusViewSet,
)

router = DefaultRouter()

router.register(
    "organizations",
    OrganizationViewSet,
    basename="organization",
)

router.register(
    "trustees",
    TrusteeViewSet,
    basename="trustee",
)

router.register(
    "zones",
    ZoneViewSet,
    basename="zone",
)

router.register(
    "zone-heads",
    ZoneHeadViewSet,
    basename="zone-head",
)

router.register(
    "campuses",
    CampusViewSet,
    basename="campus",
)

urlpatterns = router.urls