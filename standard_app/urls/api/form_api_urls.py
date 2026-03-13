from django.urls import path
from standard_app.views.api.form_pressure_api_views import get_pressure_duration,get_syncstatus, validate_psr_unit
from standard_app.views.api.save_station1_form_api_views import save_station1_form,save_station2_form,save_station3_form,save_station4_form
from standard_app.views.api.clear_station1_form_api_views import clear_station1_form,clear_station2_form,clear_station3_form,clear_station4_form
from standard_app.views.api.cancel_station1_form_api_views import cancel_station1_form,cancel_station2_form,cancel_station3_form,cancel_station4_form
from standard_app.views.api.continue_station1_api_views import continue_station1
from standard_app.views.api.continue_station2_api_views import continue_station2
from standard_app.views.api.continue_station3_api_views import continue_station3
from standard_app.views.api.continue_station4_api_views import continue_station4
from standard_app.views.api.fetch_valve_details_api_views import fetch_valve_details


urlpatterns = [
    path("get_pressure_duration/", get_pressure_duration, name="get_pressure_duration"),
    path("save_station1/", save_station1_form, name="save_station1"),
    path("save_station2/", save_station2_form, name="save_station2"),
    path("save_station3/", save_station3_form, name="save_station3"),
    path("save_station4/", save_station4_form, name="save_station4"),
    path("clear_station1/",clear_station1_form,name='clear_station1_form'),
    path("clear_station2/",clear_station2_form,name='clear_station2_form'),
    path("clear_station3/",clear_station3_form,name='clear_station3_form'),
    path("clear_station4/",clear_station4_form,name='clear_station4_form'),
    path("cancel_station1/",cancel_station1_form,name='cancel_station1_form'),
    path("cancel_station2/",cancel_station2_form,name='cancel_station2_form'),
    path("cancel_station3/",cancel_station3_form,name='cancel_station3_form'),
    path("cancel_station4/",cancel_station4_form,name='cancel_station4_form'),
    path("get_syncstatus/",get_syncstatus,name='get_syncstatus'),
    path("continue_station1/",continue_station1,name='continue_station1'),
    path("continue_station2/",continue_station2,name='continue_station2'),
    path("continue_station3/",continue_station3,name='continue_station3'),
    path("continue_station4/",continue_station4,name='continue_station4'),
    path("validate_psr_unit/", validate_psr_unit, name="validate_psr_unit"),
    path("fetch_valve_details/", fetch_valve_details, name="fetch_valve_details"),
]