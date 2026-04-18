from django.urls import path

from . import views
from .views import UserNotificationsView

# app_name = 'internal_services'
urlpatterns = [
    path("config/", views.config, name="config"),
    path("config/config_versions/", views.config_versions, name="config_versions"),
    path("config/revert_config/", views.revert_config, name="revert_config"),
    path(
        "config/update_config/<str:config_type>/<str:version_name>/",
        views.update_config,
        name="update_config",
    ),
    path(
        "config/get_config_params/", views.get_config_params, name="get_config_params"
    ),
    path("notifications/", UserNotificationsView.as_view(), name="user_notifications"),
    path(
        "api/search_linked_fields/",
        views.search_linked_fields,
        name="search_linked_fields",
    ),
    path(
        "upload_documents_to_local/<str:app_name>/<str:field_name>/<str:key>/",
        views.upload_documents_to_local,
        name="upload_documents_to_local",
    ),
    path(
        "delete_documents_from_local/<str:app_name>/<str:field_name>/<str:key>/<str:document_name_uploaded>/",
        views.delete_documents_from_local,
        name="delete_documents_from_local",
    ),
    path(
        "get_documents_from_local/<str:app_name>/<str:field_name>/<str:key>/<str:document_name_uploaded>/",
        views.get_documents_from_local,
        name="get_documents_from_local",
    ),
]
