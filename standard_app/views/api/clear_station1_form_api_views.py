from django.http import JsonResponse

from standard_app.services.form_service import clear_station1,clear_station2,clear_station3,clear_station4

def clear_station1_form(request):
    clear_station1()
    return JsonResponse({"status":"success"})


def clear_station2_form(request):
    clear_station2()
    return JsonResponse({"status":"success"})


def clear_station3_form(request):
    clear_station3()
    return JsonResponse({"status":"success"})


def clear_station4_form(request):
    clear_station4()
    return JsonResponse({"status":"success"})