from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
import json
from standard_app.services.form_service import get_status, get_station_data, compare_station_data
from standard_app.services.save_station1_service import save_common_test_data
from standard_app.src import HmiAddress
from standard_app.views.api.configuration_api_views import TestleadSmartsyncx
import traceback


def write_to_hmi(address, value):
    """Write value to HMI register"""
    try:
        if TestleadSmartsyncx is None:
            print(f"[HMI WRITE ERROR] HMI connection not established.")
            return False
        TestleadSmartsyncx.write_register(address, value)
        print(f"[HMI WRITE] Address {address} = {value}")
        return True
    except Exception as e:
        print(f"[HMI WRITE ERROR] Address {address}: {e}")
        return False


@csrf_exempt
def continue_station3(request):
    try:
        station_num = 3  # This is station 3
        
        # Get test data from request if POST method
        if request.method == "POST":
            data = json.loads(request.body.decode("utf-8"))
            testname = data.get("testname")
            test_pressure = data.get("test_pressure")
            test_duration = data.get("test_duration")
            active_testid = data.get("test_id")
            disabled_testid = data.get("disabled_testid")
            pressureunit = data.get("pressureunit")
            
            # Save common test data for all active stations
            if testname and test_pressure and test_duration and active_testid and pressureunit:
                save_common_test_data(testname, test_pressure, test_duration, active_testid, disabled_testid or [], pressureunit)
                print(f"[continue_station{station_num}] Test data saved successfully")
        
        # Get valve size ID and valve class ID by joining with valvesize and valveclass tables
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT vs.VALVE_SIZE_ID, vc.VALVE_CLASS_ID 
                FROM master_temp_data mtd
                LEFT JOIN valvesize vs ON mtd.SIZE_NAME = vs.VALVE_SIZE_NAME
                LEFT JOIN valveclass vc ON mtd.CLASS_NAME = vc.VALVE_CLASS_NAME
                WHERE mtd.ID = %s
            """, [station_num])
            result = cursor.fetchone()
            
            if result:
                valve_size_id = result[0] if result[0] is not None else 0
                valve_class_id = result[1] if result[1] is not None else 0
                
                print(f"[continue_station{station_num}] Writing to HMI - Valve Size ID: {valve_size_id}, Valve Class ID: {valve_class_id}")
                
                # Write valve size ID and class ID to shared HMI addresses (same for all stations)
                write_to_hmi(HmiAddress.VALVE_SIZE_ID, int(valve_size_id))
                write_to_hmi(HmiAddress.VALVE_CLASS_ID, int(valve_class_id))
            else:
                print(f"[continue_station{station_num}] No data found in master_temp_data")
        
        # Get status from service
        station1_status, station2_status, sync_status = get_status()
        print("station status and sync status", station1_status, station2_status, sync_status)
        
        # Always redirect to livepage (no sync/non-sync mode check)
        redirect_url = "/livepage"

        # Final consistent return
        return JsonResponse({
            "status": "success",
            "redirect_url": redirect_url,
            "station1_status": station1_status,
            "station2_status": station2_status
        })

    except Exception as e:
        print("Error in continue_station3:", e)
        print(traceback.format_exc())
        return JsonResponse({
            "status": "failure",
            "message": f"Error: {str(e)}"
        })
