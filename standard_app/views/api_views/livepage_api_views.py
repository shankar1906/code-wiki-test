from django.http import JsonResponse
from standard_app.services.livepage_service import get_active_testbtn,get_size_class,get_pressure_duration,truncate_currentstatus_service,get_chart_data_service,update_pressure_analysis_service,get_result_status_service,reset_test_service,get_serialno_automode, reset_all_service
from standard_app import tasks
import json
from django.db import connection
import threading
from django.views.decorators.csrf import csrf_exempt
from standard_app.src import HmiAddress


def get_active_testbtn_api(request):
    test_buttons = get_active_testbtn()
    return JsonResponse({"status":"success","test_buttons": test_buttons})

def get_size_class_api(request):
    size_class = get_size_class()
    return JsonResponse({"status":"success","data": size_class})


def get_pressure_duration_api(request, test_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)
    data = json.loads(request.body)
    serial_list = data.get("serial_numbers", [])

    tasks.current_test_id = test_id
    pressure_duration = get_pressure_duration(test_id, serial_list)
        
    if pressure_duration and len(pressure_duration) > 0:
        data = pressure_duration[0]

        # Write to HMI registers if connected
        if tasks.check_hmi_connection():
            tasks.TesleadSmartsyncx.write_register(HmiAddress.SET_PRESSURE, int(data.get('set_pressure')))
            tasks.TesleadSmartsyncx.write_register(HmiAddress.SET_TIME, int(data.get('set_time')))
            tasks.TesleadSmartsyncx.write_register(HmiAddress.TEST_TYPE, tasks.current_test_id)
            
            
        else:
            print("HMI not connected")
            
        return JsonResponse({
                'status': 'success', 
                'pressure': data.get('set_pressure'), 
                'duration': data.get('set_time'),
                'class_name': data.get('class_name'),
                'duration': data.get('set_time')
            })
        
        
            
    else:
        return JsonResponse({'status': 'failure', 'error': 'No pressure duration found'}, status=404)
   


def get_pressure_data_api(request):
    chart_data = get_chart_data_service()
    s1_valvestatus = s2_valvestatus = s3_valvestatus = s4_valvestatus = Actual_time = None
    if chart_data:
        s1_valvestatus, s2_valvestatus, s3_valvestatus, s4_valvestatus, Actual_time = get_result_status_service()
    
    return JsonResponse({
            'status': 'success',
            'test_id': tasks.current_test_id,
            'timeData1': chart_data[1], 
            'pressureData1': chart_data[0],
            'timerStatus1': chart_data[2],
            'timeData2': chart_data[4], 
            'pressureData2': chart_data[3],
            'timerStatus2': chart_data[5],
            'timeData3': chart_data[7], 
            'pressureData3': chart_data[6],
            'timerStatus3': chart_data[8],
            'timeData4': chart_data[10], 
            'pressureData4': chart_data[9],
            'timerStatus4': chart_data[11],
            's1_valvestatus': s1_valvestatus,
            's2_valvestatus': s2_valvestatus,
            's3_valvestatus': s3_valvestatus,
            's4_valvestatus': s4_valvestatus,
            'Actual_time': Actual_time
        })

@csrf_exempt
def update_pressure_analysis_api(request):
    if request.method == "POST":
        data = json.loads(request.body)

        testId = data.get("testId")
        pressure_data = data.get("pressure_data")
        time_data = data.get("time_data")
        chart = data.get("chart")
        status = data.get("status")

        results_by_station, valve_ser_no = update_pressure_analysis_service(testId, pressure_data, time_data, chart, status)

        # Build response with per-station results (T1, T2, T3, T4)
        response = {"status": "success"}
        for station_id in [1, 2, 3, 4]:
            station_data = results_by_station.get(station_id, {})
            response[f"S{station_id}_result_status"] = station_data.get("result_status")
            response[f"S{station_id}_result_pressure"] = station_data.get("result_pressure")

        return JsonResponse(response)

    return JsonResponse({"status": "error", "message": "Invalid request method"}, status=405)

def start_test_thread_api(request):
    if not tasks.is_running:
        threading.Thread(target=tasks.start_pressure_collection, daemon=True).start()
        return JsonResponse({'status': 'success', 'message': 'Pressure collection started'})
    else:
        return JsonResponse({'status': 'success', 'message': 'Pressure collection already running'})


def stop_test_thread_api(request):
    try:
        response = tasks.stop_pressure_collection()
        if response is not None:
            return response
            
        # truncate_currentstatus()
        return JsonResponse({'status': 'success', 'message': 'Pressure collection stopped'})
    except Exception as e:
        return JsonResponse({'status': 'failure', 'error': str(e)}, status=500)

def stop_pressure_collection_only_api(request):
    """Stop pressure collection without truncating tables - used for reset"""
    try:
        # Just stop the collection thread, don't truncate tables
        tasks.is_running = False
        return JsonResponse({'status': 'success', 'message': 'Pressure collection stopped for reset'})
    except Exception as e:
        return JsonResponse({'status': 'failure', 'error': str(e)}, status=500)

def truncate_currentstatus():
   result = truncate_currentstatus_service()
   if result:
       return JsonResponse({'status': 'success', 'message': 'Current status truncated'})
   else:
       return JsonResponse({'status': 'failure', 'error': 'Failed to truncate current status'}, status=500)

@csrf_exempt
def reset_test_api(request, test_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)
    data = json.loads(request.body)
    valve_ser_no = data.get("valve_ser_no")
    print('valve_ser_no',valve_ser_no)
    reset_test_service(test_id, valve_ser_no)
    return JsonResponse({'status': 'success', 'message': 'Test reset successfully'})

def get_machine_mode_api(request):
    if not tasks.TesleadSmartsyncx:
        # Try to establish HMI connection first
        if not tasks.check_hmi_connection():
            return JsonResponse({'status': 'error', 'message': 'HMI not connected', 'machine_mode': 'Unknown'})
    try:
        machine_mode = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.MACHINE_MODE,1).registers[0]
        if machine_mode == 1:
            machine_mode = "Manual"
        elif machine_mode == 0:
            machine_mode = "Auto"
        print('machine_mode',machine_mode)
        return JsonResponse({'status': 'success', 'machine_mode': machine_mode})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e), 'machine_mode': 'Unknown'})

def get_automode_response_api(request):
    if not tasks.TesleadSmartsyncx:
        return JsonResponse({'status': 'failure', 'error': 'HMI not connected'}, status=503)
    try:
        valve_ser_no = get_serialno_automode()
        cycle_start = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.CYCLE_START_STOP,1).registers[0]
        timer_status = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.TIMER_STATUS,1).registers[0]
        if cycle_start == 1:
            Hmi_testtype = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.HMI_TEST_TYPE,1).registers[0]
            if Hmi_testtype > 0 and timer_status == 0:
                tasks.TesleadSmartsyncx.write_register(HmiAddress.TEST_TYPE, Hmi_testtype)
                return JsonResponse({'status': 'success', 'Test_type': Hmi_testtype,'valve_ser_no': valve_ser_no}) 
        return JsonResponse({'status': 'waiting', 'message': 'No test type found or cycle not started'})
    except Exception as e:
        return JsonResponse({'status': 'failure', 'error': str(e)}, status=500)

def reset_all_api(request):
    cycle_status = reset_all_service()
    if cycle_status == "Cycle is running":
        return JsonResponse({'status': 'failure', 'error': 'Cycle is running'})
    return JsonResponse({'status': 'success', 'message': 'All tests reset successfully'})


