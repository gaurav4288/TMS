from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TenderViewSet, SharedFieldViewSet
from tender_management_system import views

router = DefaultRouter()
router.register("tenders", TenderViewSet)
router.register("shared-fields", SharedFieldViewSet, basename="shared-field")

urlpatterns = [
    path("", include(router.urls)),
]
