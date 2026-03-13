from django.http import JsonResponse

from standard_app.services.form_service import cancel_station1,cancel_station2,cancel_station3,cancel_station4

def cancel_station1_form(request):
    cancel_station1()
    return JsonResponse({"status":"success"})

def cancel_station2_form(request):
    cancel_station2()
    return JsonResponse({"status":"success"})

def cancel_station3_form(request):
    cancel_station3()
    return JsonResponse({"status":"success"})

def cancel_station4_form(request):
    cancel_station4()
    return JsonResponse({"status":"success"})