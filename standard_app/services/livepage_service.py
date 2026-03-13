from django.db import connection
from standard_app import tasks
from datetime import datetime, date
from standard_app.src import HmiAddress

def get_active_testbtn():
    with connection.cursor() as cursor:
        cursor.execute("SELECT TEST_ID,TEST_NAME FROM temp_testing_data")
        results = cursor.fetchall()

        cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE STATION_STATUS='Enabled'")
        valve_ser_no = cursor.fetchall()
        valve_ser_no = [row[0] for row in valve_ser_no]
        
        if results:
            return [{'test_id': row[0], 'test_btn': row[1], 'valve_ser_no': valve_ser_no} for row in results]
        else:
            return []  # Return empty list if no active buttons found

def get_size_class():
    with connection.cursor() as cursor:
        cursor.execute("SELECT ID,VALVE_SER_NO,PRESSURE_UNIT,SIZE_NAME,CLASS_NAME,TYPE_NAME,SHELL_MATERIAL_NAME,COL8_VALUE FROM master_temp_data where STATION_STATUS='Enabled'")
        results = cursor.fetchall()
        if results:
            return [{'id': row[0],'valve_ser_no': row[1], 'pressure_unit': row[2], 'size_name': row[3], 'class_name': row[4], 'type_name': row[5], 'shell_material_name': row[6], 'tested_by': row[7]} for row in results]
        else:
            return []  # Return empty list if no active buttons found
       

def get_pressure_duration(test_id,valve_ser_no):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT PRESSURE_UNIT,CLASS_NAME FROM master_temp_data WHERE STATION_STATUS = %s",['Enabled']
        )
        row = cursor.fetchone()

        if not row:
            return []

        pressure_unit = row[0]
        class_name = row[1]
        column_map = {
            "BAR": "TESTING_PR_BAR",
            "PSI": "TESTING_PR_PSI",
            "KG/CM2G": "TESTING_PR_KGCM2"
        }

        # Handle case-insensitivity or extra spaces
        if pressure_unit:
            pressure_unit = pressure_unit.strip().upper()

        column = column_map.get(pressure_unit)
        if not column:
            return []

        query = f"""
            SELECT {column}, TESTING_DUR_SEC,TEST_NAME
            FROM temp_testing_data
            WHERE TEST_ID = %s
        """

        cursor.execute(query, [test_id])
        results = cursor.fetchall()
        insert_pressureanalysis(test_id,results,valve_ser_no)
        return [
            {"set_pressure": r[0], "set_time": r[1], "class_name": class_name}
            for r in results
        ]

def insert_pressureanalysis(test_id, results, valve_ser_no):

    if not results:
        return
    

    set_pressure = results[0][0]
    set_time = results[0][1]
    test_name = results[0][2]

    tables = ['temp_pressure_analysis']

    with connection.cursor() as cursor:
        # Get active station data
        cursor.execute("""
            SELECT VALVE_SER_NO, PRESSURE_UNIT, STANDARD_NAME,
                   SIZE_NAME, CLASS_NAME, TYPE_NAME, SHELL_MATERIAL_NAME,
                   COL1_NAME,COL1_VALUE,COL2_NAME,COL2_VALUE,
                   COL3_NAME,COL3_VALUE,COL4_NAME,COL4_VALUE,
                   COL5_NAME,COL5_VALUE,COL6_NAME,COL6_VALUE,
                   COL7_NAME,COL7_VALUE,COL8_NAME,COL8_VALUE,
                   COL9_NAME,COL9_VALUE,COL10_NAME,COL10_VALUE,
                   COL11_NAME,COL11_VALUE,COL12_NAME,COL12_VALUE,
                   COL13_NAME,COL13_VALUE,COL14_NAME,COL14_VALUE,
                   COL15_NAME,COL15_VALUE,COL16_NAME,COL16_VALUE,
                   COL17_NAME,COL17_VALUE,COL18_NAME,COL18_VALUE,
                   COL19_NAME,COL19_VALUE,COL20_NAME,COL20_VALUE,
                   COL21_NAME,COL21_VALUE,COL22_NAME,COL22_VALUE,
                   COL23_NAME,COL23_VALUE,COL24_NAME,COL24_VALUE
            FROM master_temp_data
            WHERE STATION_STATUS = 'Enabled'
        """)

        result = cursor.fetchone()
        for valve_ser_nos in valve_ser_no:

            cursor.execute("SELECT Count_No FROM serial_tbl WHERE Serial_No = %s",[valve_ser_nos])
            count_no = cursor.fetchone()
            if count_no:
                count_no = count_no[0] + 1
            else:
                count_no = 1
            #  Loop for both tables
            for table in tables:

                # Check existence
                cursor.execute(
                    f"SELECT 1 FROM {table} WHERE VALVE_SER_NO = %s and TEST_ID = %s and COUNT_ID = %s",
                    [valve_ser_nos,test_id,count_no]
                )

                exists = cursor.fetchone()

                if exists:
                    # UPDATE
                    cursor.execute(f"""
                        UPDATE {table}
                        SET TEST_ID = %s,
                            TEST_NAME = %s,
                            SET_PRESSURE = %s,
                            SET_TIME = %s,
                            PRESSURE_UNIT = %s,
                            STANDARD_NAME = %s,
                            VALVESIZE_NAME = %s,
                            VALVECLASS_NAME = %s,
                            VALVETYPE_NAME = %s,
                            SHELLMATERIAL_NAME = %s,
                            COL1_NAME = %s, COL1_VALUE = %s,
                            COL2_NAME = %s, COL2_VALUE = %s,
                            COL3_NAME = %s, COL3_VALUE = %s,
                            COL4_NAME = %s, COL4_VALUE = %s,
                            COL5_NAME = %s, COL5_VALUE = %s,
                            COL6_NAME = %s, COL6_VALUE = %s,
                            COL7_NAME = %s, COL7_VALUE = %s,
                            COL8_NAME = %s, COL8_VALUE = %s,
                            COL9_NAME = %s, COL9_VALUE = %s,
                            COL10_NAME = %s, COL10_VALUE = %s,
                            COL11_NAME = %s, COL11_VALUE = %s,
                            COL12_NAME = %s, COL12_VALUE = %s,
                            COL13_NAME = %s, COL13_VALUE = %s,
                            COL14_NAME = %s, COL14_VALUE = %s,
                            COL15_NAME = %s, COL15_VALUE = %s,
                            COL16_NAME = %s, COL16_VALUE = %s,
                            COL17_NAME = %s, COL17_VALUE = %s,
                            COL18_NAME = %s, COL18_VALUE = %s,
                            COL19_NAME = %s, COL19_VALUE = %s,
                            COL20_NAME = %s, COL20_VALUE = %s,
                            COL21_NAME = %s, COL21_VALUE = %s,
                            COL22_NAME = %s, COL22_VALUE = %s,
                            COL23_NAME = %s, COL23_VALUE = %s,
                            COL24_NAME = %s, COL24_VALUE = %s
                        WHERE VALVE_SER_NO = %s AND TEST_ID = %s AND COUNT_ID = %s
                    """, (
                        test_id,
                        test_name,
                        set_pressure,
                        set_time,
                        result[1],
                        result[2],
                        result[3],
                        result[4],
                        result[5],
                        result[6],
                        result[7], result[8], result[9], result[10],
                        result[11], result[12], result[13], result[14],
                        result[15], result[16], result[17], result[18],
                        result[19], result[20], result[21], result[22],
                        result[23], result[24], result[25], result[26],
                        result[27], result[28], result[29], result[30],
                        result[31], result[32], result[33], result[34],
                        result[35], result[36], result[37], result[38],
                        result[39], result[40], result[41], result[42],
                        result[43], result[44], result[45], result[46],
                        result[47], result[48], result[49], result[50],
                        result[51], result[52], result[53], result[54],
                        valve_ser_nos,
                        test_id,
                        count_no
                    ))

                else:
                    cursor.execute(f"""
                        INSERT INTO {table}
                        (TEST_ID,TEST_NAME, SET_PRESSURE, SET_TIME,
                        VALVE_SER_NO, PRESSURE_UNIT, STANDARD_NAME,
                        VALVESIZE_NAME, VALVECLASS_NAME,
                        VALVETYPE_NAME, SHELLMATERIAL_NAME,COL1_NAME,COL1_VALUE,
                        COL2_NAME,COL2_VALUE,COL3_NAME,COL3_VALUE,COL4_NAME,COL4_VALUE,
                        COL5_NAME,COL5_VALUE,COL6_NAME,COL6_VALUE,COL7_NAME,COL7_VALUE,
                        COL8_NAME,COL8_VALUE,COL9_NAME,COL9_VALUE,COL10_NAME,COL10_VALUE,
                        COL11_NAME,COL11_VALUE,COL12_NAME,COL12_VALUE,COL13_NAME,COL13_VALUE,
                        COL14_NAME,COL14_VALUE,COL15_NAME,COL15_VALUE,COL16_NAME,COL16_VALUE,
                        COL17_NAME,COL17_VALUE,COL18_NAME,COL18_VALUE,COL19_NAME,COL19_VALUE,
                        COL20_NAME,COL20_VALUE,COL21_NAME,COL21_VALUE,COL22_NAME,COL22_VALUE,
                        COL23_NAME,COL23_VALUE,COL24_NAME,COL24_VALUE,COUNT_ID)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, (
                        test_id,
                        test_name,
                        set_pressure,
                        set_time,
                        valve_ser_nos,      # ✅ use loop value
                        result[1],          # pressure_unit
                        result[2],          # standard
                        result[3],          # size
                        result[4],          # class
                        result[5],          # type
                        result[6],          # material
                        result[7], result[8], result[9], result[10],
                        result[11], result[12], result[13], result[14],
                        result[15], result[16], result[17], result[18],
                        result[19], result[20], result[21], result[22],
                        result[23], result[24], result[25], result[26],
                        result[27], result[28], result[29], result[30],
                        result[31], result[32], result[33], result[34],
                        result[35], result[36], result[37], result[38],
                        result[39], result[40], result[41], result[42],
                        result[43], result[44], result[45], result[46],
                        result[47], result[48], result[49], result[50],
                        result[51], result[52], result[53], result[54],
                        count_no            # count_no
                        ))

            connection.commit()


def update_pressure_analysis_service(testId, pressure_data, time_data, chart, status):
    """
    Update pressure_analysis table for the specific station (chart number).
    
    'chart' corresponds to the station ID (1=S1, 2=S2, 3=S3, 4=S4).
    Each call updates ONLY that station's row with the correct pressure_data.
    
    For 'on' status: sets START_PRESSURE and START time.
    For 'off' status: reads that station's HMI result register, updates RESULT_PRESSURE, 
                       END time, ACTUAL_PRESSURE, and VALVE_STATUS.
    
    Returns (results_by_station dict, valve_ser_no_list).
    """

    time_obj = datetime.strptime(time_data, "%H:%M:%S").time()
    current_time = datetime.combine(date.today(), time_obj)

    results_by_station = {}

    with connection.cursor() as cursor:
        # Get all active stations and their serial numbers
        cursor.execute("""
            SELECT ID, VALVE_SER_NO 
            FROM master_temp_data 
            WHERE STATION_STATUS = 'Enabled'
        """)
        active_stations = cursor.fetchall()  # [(id, valve_ser_no), ...]

        # Collect all active valve serial numbers
        valve_ser_no_list = [row[1] for row in active_stations]

        if not active_stations:
            return results_by_station, valve_ser_no_list

        # Find the valve_ser_no for the specific station (chart number)
        station_valve_ser_no = None
        for station_id, vsn in active_stations:
            if station_id == chart:
                station_valve_ser_no = vsn
                break

        if station_valve_ser_no is None:
            # Station not active, nothing to update
            return results_by_station, valve_ser_no_list

        cursor.execute("SELECT COUNT_ID FROM temp_pressure_analysis WHERE TEST_ID = %s AND VALVE_SER_NO = %s", [testId, station_valve_ser_no])
        count_no = cursor.fetchone()

        if status == 'on':
            # Update START_PRESSURE and START for this specific station only
            cursor.execute("""
                UPDATE temp_pressure_analysis
                SET START_PRESSURE = %s,
                    START = %s
                WHERE TEST_ID = %s AND VALVE_SER_NO = %s AND COUNT_ID = %s
            """, [pressure_data, current_time, testId, station_valve_ser_no, count_no])
            connection.commit()
            return results_by_station, valve_ser_no_list

        if status == 'off':
            # Read HMI result register for this specific station
            result_value = None
            try:
                reg = tasks.TesleadSmartsyncx.read_holding_registers(2009 + chart, 1)
                result_value = reg.registers[0]
            except Exception as e:
                print(f"Could not read HMI register for station {chart}: {e}")

            if result_value is not None:
                result_status = 'PASS' if result_value == 1 else 'FAIL'

                cursor.execute("""
                    UPDATE temp_pressure_analysis
                    SET RESULT_PRESSURE = %s,
                        END = %s,
                        ACTUAL_PRESSURE = %s,
                        VALVE_STATUS = CASE 
                            WHEN VALVE_STATUS IS NULL THEN %s 
                            ELSE VALVE_STATUS 
                        END,
                        CYCLE_COMPLETE = %s
                    WHERE TEST_ID = %s 
                    AND VALVE_SER_NO = %s AND COUNT_ID = %s
                """, [
                    pressure_data,
                    current_time,
                    pressure_data,
                    result_status,
                    'No',
                    testId,
                    station_valve_ser_no, 
                    count_no  
                ])

                results_by_station[chart] = {
                    'result_status': result_status,
                    'result_pressure': pressure_data
                }

            connection.commit()

    return results_by_station, valve_ser_no_list

def get_result_status_service():
    """
    Get VALVE_STATUS from pressure_analysis for each active station (1-4).
    Returns a tuple of 4 values: (s1_status, s2_status, s3_status, s4_status).
    Each is the VALVE_STATUS string or None if not found/not active.
    """
    if not tasks.current_test_id:
        return None, None, None, None, None

    # Initialize results for all 4 stations
    station_statuses = {1: None, 2: None, 3: None, 4: None}
    Actual_time = None

    with connection.cursor() as cursor:
        # Get active stations with their IDs and serial numbers
        cursor.execute("""
            SELECT ID, VALVE_SER_NO 
            FROM master_temp_data 
            WHERE STATION_STATUS = 'Enabled'
        """)
        active_stations = cursor.fetchall()

        if not active_stations:
            return None, None, None, None, None

        # Query VALVE_STATUS for each active station individually
        for station_id, valve_ser_no in active_stations:
            if station_id not in station_statuses:
                continue
            cursor.execute("""
                SELECT VALVE_STATUS FROM temp_pressure_analysis
                WHERE TEST_ID = %s AND VALVE_SER_NO = %s
            """, [tasks.current_test_id, valve_ser_no])
            r = cursor.fetchone()
            if r:
                station_statuses[station_id] = r[0]
                
        try:
            if tasks.TesleadSmartsyncx:
                response = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.ACTUAL_TIME, 1)
                if not response.isError():
                    Actual_time = response.registers[0]
        except Exception as e:
            print(f"Error reading ACTUAL_TIME: {e}")
            Actual_time = None

    return station_statuses[1], station_statuses[2], station_statuses[3], station_statuses[4], Actual_time

def start_test1():
    with connection.cursor() as cursor:
        if tasks.current_test_id:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station1 WHERE TEST_ID = %s ORDER BY DATE_TIME ASC", [tasks.current_test_id])
        else:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station1 ORDER BY DATE_TIME ASC")
        pressure1 = cursor.fetchall()
        
        if pressure1:
            pressures = [row[0] for row in pressure1]
            durations = [row[1] for row in pressure1] # Depending on format, frontend might need conversion
            timer_status = [row[2] for row in pressure1]
            return pressures, durations, timer_status
        else:
            print("No results found")
            return [], [], []

def start_test2():
    with connection.cursor() as cursor:
        if tasks.current_test_id:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station2 WHERE TEST_ID = %s ORDER BY DATE_TIME ASC", [tasks.current_test_id])
        else:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station2 ORDER BY DATE_TIME ASC")
        pressure2 = cursor.fetchall()
        
        if pressure2:
            pressures = [row[0] for row in pressure2]
            durations = [row[1] for row in pressure2] # Depending on format, frontend might need conversion
            timer_status = [row[2] for row in pressure2]
            return pressures, durations, timer_status
        else:
            print("No results found")
            return [], [], []

def start_test3():
    with connection.cursor() as cursor:
        if tasks.current_test_id:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station3 WHERE TEST_ID = %s ORDER BY DATE_TIME ASC", [tasks.current_test_id])
        else:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station3 ORDER BY DATE_TIME ASC")
        pressure1 = cursor.fetchall()
        
        if pressure1:
            pressures = [row[0] for row in pressure1]
            durations = [row[1] for row in pressure1] # Depending on format, frontend might need conversion
            timer_status = [row[2] for row in pressure1]
            return pressures, durations, timer_status
        else:
            print("No results found")
            return [], [], []

def start_test4():
    with connection.cursor() as cursor:
        if tasks.current_test_id:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station4 WHERE TEST_ID = %s ORDER BY DATE_TIME ASC", [tasks.current_test_id])
        else:
            cursor.execute("SELECT PRESSURE, DATE_FORMAT(DATE_TIME, '%%l:%%i:%%s') AS formatted_time, TIMER_STATUS FROM current_status_station4 ORDER BY DATE_TIME ASC")
        pressure2 = cursor.fetchall()
        
        if pressure2:
            pressures = [row[0] for row in pressure2]
            durations = [row[1] for row in pressure2] # Depending on format, frontend might need conversion
            timer_status = [row[2] for row in pressure2]
            return pressures, durations, timer_status
        else:
            print("No results found")
            return [], [], []




def get_chart_data_service():
    pressure1, duration1, timer_status1 = start_test1()
    if not pressure1:
        pressure1 = []
        duration1 = []
        timer_status1 = []

    pressure2, duration2, timer_status2 = start_test2()
    if not pressure2:
        pressure2 = []
        duration2 = []
        timer_status2 = []

    pressure3, duration3, timer_status3 = start_test3()
    if not pressure3:
        pressure3 = []
        duration3 = []
        timer_status3 = []

    pressure4, duration4, timer_status4 = start_test4()
    if not pressure4:
        pressure4 = []
        duration4 = []
        timer_status4 = []
    return pressure1, duration1, timer_status1, pressure2, duration2, timer_status2, pressure3, duration3, timer_status3, pressure4, duration4, timer_status4


def get_pressure_data():

    table_map = {
        1: 'current_status_station1',
        2: 'current_status_station2',
        3: 'current_status_station3',
        4: 'current_status_station4',
    }

    final_results = {}

    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT ID 
            FROM master_temp_data 
            WHERE STATION_STATUS = 'Enabled'
        """)
        active_ids = [row[0] for row in cursor.fetchall()]

        for station_id in active_ids:
            table_name = table_map.get(station_id)

            if not table_name:
                continue

            cursor.execute(f"""
                SELECT PRESSURE, DATE_TIME
                FROM {table_name}
                ORDER BY DATE_TIME DESC
                LIMIT 1
            """)

            row = cursor.fetchone()

            if row:
                final_results[f"s{station_id}"] = {
                    "pressure": float(row[0]),
                    "time": row[1].strftime('%I:%M:%S %p') if row[1] else None
                }
            else:
                final_results[f"s{station_id}"] = {
                    "pressure": 0,
                    "time": None
                }

    return final_results 

def truncate_currentstatus_service():
    with connection.cursor() as cursor:
        cursor.execute("TRUNCATE TABLE current_status_station1")
        cursor.execute("TRUNCATE TABLE current_status_station2")
        cursor.execute("TRUNCATE TABLE current_status_station3")
        cursor.execute("TRUNCATE TABLE current_status_station4")
        cursor.execute("TRUNCATE TABLE temp_testing_data")
        
    connection.commit()
    return True


def reset_test_service(test_id,valve_ser_no):
    placeholders = ','.join(['%s'] * len(valve_ser_no))
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM current_status_station1 WHERE TEST_ID = %s", [test_id])
        cursor.execute("DELETE FROM current_status_station2 WHERE TEST_ID = %s", [test_id])
        cursor.execute("DELETE FROM current_status_station3 WHERE TEST_ID = %s", [test_id])
        cursor.execute("DELETE FROM current_status_station4 WHERE TEST_ID = %s", [test_id])
        cursor.execute("SELECT COUNT_ID FROM temp_pressure_analysis WHERE TEST_ID = %s", [test_id])
        count_id = cursor.fetchone()
        query = f"""
        UPDATE temp_pressure_analysis
        SET ACTUAL_PRESSURE = NULL,
            START_PRESSURE = NULL,
            RESULT_PRESSURE = NULL,
            START = NULL,
            END = NULL,
            VALVE_STATUS = NULL,
            CYCLE_COMPLETE = NULL
        WHERE TEST_ID = %s
        AND VALVE_SER_NO IN ({placeholders}) AND COUNT_ID = %s
        """
        cursor.execute(query, [test_id] + valve_ser_no + [count_id])

    connection.commit()

def get_serialno_automode():
    with connection.cursor() as cursor:
        cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE STATION_STATUS='Enabled'")
        valve_ser_no = cursor.fetchall()
        valve_ser_no = [row[0] for row in valve_ser_no]
    return valve_ser_no

def reset_all_service():
    cycle_start = tasks.TesleadSmartsyncx.read_holding_registers(HmiAddress.CYCLE_START_STOP,1).registers[0]
    if cycle_start == 0:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT_ID,TEST_ID FROM temp_pressure_analysis")
            result = cursor.fetchall()
            if result:
                for count_id, test_id in result:
                    cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE STATION_STATUS='Enabled'")
                    valve_ser_no = cursor.fetchall()
                    valve_ser_no = [row[0] for row in valve_ser_no]
                    placeholders = ','.join(['%s'] * len(valve_ser_no))
                    cursor.execute("TRUNCATE TABLE current_status_station1")
                    cursor.execute("TRUNCATE TABLE current_status_station2")
                    cursor.execute("TRUNCATE TABLE current_status_station3")
                    cursor.execute("TRUNCATE TABLE current_status_station4")
                    cursor.execute(
                        f"DELETE FROM pressure_analysis WHERE VALVE_SER_NO IN ({placeholders}) AND TEST_ID = %s AND COUNT_ID = %s",
                        valve_ser_no + [test_id, count_id]
                    )
                    cursor.execute("TRUNCATE TABLE temp_pressure_analysis")
            else:
                # If temp_pressure_analysis is empty, just truncate the current_status tables
                cursor.execute("TRUNCATE TABLE current_status_station1")
                cursor.execute("TRUNCATE TABLE current_status_station2")
                cursor.execute("TRUNCATE TABLE current_status_station3")
                cursor.execute("TRUNCATE TABLE current_status_station4")
                cursor.execute("TRUNCATE TABLE temp_pressure_analysis")

            tasks.TesleadSmartsyncx.write_register(HmiAddress.HMI_TEST_TYPE, 0)
        connection.commit()
        
        # Clear the current test ID
        tasks.current_test_id = None
    else:
        return "Cycle is running"