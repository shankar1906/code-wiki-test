from django.urls import path
from standard_app.views.api.dashboard_api_views import check_incomplete_test_api, delete_test_api

urlpatterns = [
    path('check_incomplete_test/', check_incomplete_test_api, name='dashboard_check_incomplete_test'),
    path('delete_test/', delete_test_api, name='dashboard_delete_test'),
]