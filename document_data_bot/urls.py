from django.urls import path, include
from rest_framework.routers import DefaultRouter
from document_data_bot import views

app_name = "document_data_bot"

# Router for ViewSet - uses tender_id as lookup field
router = DefaultRouter()
router.register(r'tenders', views.TenderSchemaViewSet, basename='tenderschema')

urlpatterns = [
    path('', include(router.urls)),
]
