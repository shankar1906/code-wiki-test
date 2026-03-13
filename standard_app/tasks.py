import time
from django.db import connection
from pymodbus.client import ModbusTcpClient
from standard_app.src import HmiAddress

# HMI Connection
TesleadSmartsyncx = None
is_running = False
current_test_id = None

def check_hmi_connection():
    global TesleadSmartsyncx
    try:
        TesleadSmartsyncx = ModbusTcpClient('127.0.0.1')
        read_value = TesleadSmartsyncx.read_holding_registers(HmiAddress.S1_PRESSURE,1).registers[0]
        if read_value is not None:  # Accept 0 as valid
            TesleadSmartsyncx.connect()
            return True   
        else:
           print("Error reading from HMI")
        
    except Exception as e:
        print(e)



def perform_reading_loop():
    global is_running, current_test_id

    while is_running:
        try:
            if check_hmi_connection():

                pressure1 = TesleadSmartsyncx.read_holding_registers(HmiAddress.S1_PRESSURE, 1).registers[0]
                pressure2 = TesleadSmartsyncx.read_holding_registers(HmiAddress.S2_PRESSURE, 1).registers[0]
                pressure3 = TesleadSmartsyncx.read_holding_registers(HmiAddress.S3_PRESSURE, 1).registers[0]
                pressure4 = TesleadSmartsyncx.read_holding_registers(HmiAddress.S4_PRESSURE, 1).registers[0]
                Timer_status = TesleadSmartsyncx.read_holding_registers(HmiAddress.TIMER_STATUS, 1).registers[0]
                s1_result = TesleadSmartsyncx.read_holding_registers(HmiAddress.S1_RESULT, 1).registers[0]
                s2_result = TesleadSmartsyncx.read_holding_registers(HmiAddress.S2_RESULT, 1).registers[0]
                s3_result = TesleadSmartsyncx.read_holding_registers(HmiAddress.S3_RESULT, 1).registers[0]
                s4_result = TesleadSmartsyncx.read_holding_registers(HmiAddress.S4_RESULT, 1).registers[0]

                # Map pressure by station ID
                pressure_map = {
                    1: pressure1,
                    2: pressure2,
                    3: pressure3,
                    4: pressure4
                }

                result_map = {
                    1: s1_result,
                    2: s2_result,
                    3: s3_result,
                    4: s4_result
                }

                with connection.cursor() as cursor:
                    cursor.execute("""
                        SELECT ID, VALVE_SER_NO 
                        FROM master_temp_data 
                        WHERE STATION_STATUS='Enabled'
                    """)
                    active_stations = cursor.fetchall()

                for station_id, valve_ser_no in active_stations:

                    pressure_value = pressure_map.get(station_id)
                    result_value = result_map.get(station_id)

                    if pressure_value is not None:

                        table_name = f"current_status_station{station_id}"

                        with connection.cursor() as cursor:
                            cursor.execute(f"""
                                INSERT INTO {table_name}
                                (VALVE_SERIAL_NO, STATION, PRESSURE, TEST_ID, TIMER_STATUS, RESULT)
                                VALUES (%s, %s, %s, %s, %s, %s)
                            """, [
                                valve_ser_no,
                                station_id,
                                pressure_value,
                                current_test_id,
                                Timer_status,
                                result_value
                            ])

        except Exception as e:
            print(f"Error in loop: {e}")

        time.sleep(1)

# Start function
def start_pressure_collection():
    global is_running
    is_running = True
    perform_reading_loop()


# Stop function
def stop_pressure_collection():
    global is_running
    Pressure_drain = TesleadSmartsyncx.read_holding_registers(HmiAddress.PRESSURE_DRAIN,1).registers[0]
    if Pressure_drain == 0:
        is_running = False
        print("Stopping thread...")
    else:
        return JsonResponse({'status': 'failure', 'message': 'Pressure collection not stopped'})