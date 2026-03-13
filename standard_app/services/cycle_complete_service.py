from django.db import connection
from standard_app.views.db_download import export_DB
from standard_app.services.excel_report_service import generate_excel_report
from standard_app.services.livepage_service import truncate_currentstatus_service

def save_station_service(station_id, extra_fields):
    """
    Saves extra fields into specifically assigned COL{i}_NAME and COL{i}_VALUE 
    for the given station in the master_temp_data table.
    """
    with connection.cursor() as cursor:
        mapping = {
            "Valve_Torque_1": 20,
            "Valve_Torque_2": 21,
            "Eye_Bolt_Torque": 22,
            "Water_Drying_Comp_Air": 23,
            "Water_Drying_Comp_Hot_Air": 24,
            "Water_Drying_Heating_In_Oven": 25,
            "Water_Drying_Vacuum": 26,
            "Result_of_Drying": 27,
            "Water_Travel_Initial_Testing": 28,
            "Testing_Water_Temp": 29,
            "Actuator_SR_No": 30,
            "Torque_Setting": 31,
            "Actuator_Details_Main": 32,
            "Actuator_Details_Bypass_1": 33,
            "Actuator_Details_Bypass_2": 34,
            "Wiring_Diagram_Main": 35,
            "Wiring_Diagram_Bypass_1": 36,
            "Wiring_Diagram_Bypass_2": 37,
            "RPM_Value_Main": 38,
            "RPM_Value__Bypass_1": 39,
            "RPM_Value__Bypass_2": 40,
            "Open_time_O_to_C_Main": 41,
            "Open_time_O_to_C_Bypass_1": 42,
            "Open_time_O_to_C_Bypass_2": 43,
            "Open_time_C_to_O_Main": 44,
            "Open_time_C_to_O_Bypass_1": 45,
            "Open_time_C_to_O_Bypass_2": 46,
            "Remarks": 47
        }
        
        updates = []
        params = []
        
        for key, col_num in mapping.items():
            if key in extra_fields:
                updates.append(f"COL{col_num}_NAME = %s")
                updates.append(f"COL{col_num}_VALUE = %s")
                params.extend([key, extra_fields[key]])
        
        if updates:
            query = f"UPDATE master_temp_data SET {', '.join(updates)} WHERE ID = %s"
            params.append(station_id)
            cursor.execute(query, params)
            
            # Also push the mapped metadata directly to temp_pressure_analysis 
            # so the final global save can carry it properly.
            cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE ID = %s", [station_id])
            valve_ser_no_row = cursor.fetchone()
            if valve_ser_no_row:
                valve_ser_no = valve_ser_no_row[0]
                t_params = params[:-1] + [valve_ser_no]
                t_query = f"UPDATE temp_pressure_analysis SET {', '.join(updates)} WHERE VALVE_SER_NO = %s"
                cursor.execute(t_query, t_params)
            
            connection.commit()
            
    return True

def global_save_service():
    """
    Finalizes the cycle complete:
    1. Transfers temp_pressure_analysis to pressure_analysis.
    2. Increments serial_tbl count.
    3. Exports DB/PDF.
    4. Truncates temp_pressure_analysis.
    5. Disables active stations.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT VALVE_SER_NO, TEST_ID, COUNT_ID FROM temp_pressure_analysis")
        result = cursor.fetchall()
        
        cursor.execute("SELECT ID, VALVE_SER_NO FROM master_temp_data WHERE STATION_STATUS = 'Enabled'")
        active_stations = cursor.fetchall()
        
        if not result:
            return False # Nothing to save
            
        processed_serials = set()
        ser_to_count = {row[0]: row[2] for row in result}
        
        # Build column map spanning 1 to 50
        cols = []
        for i in range(1, 51):
            cols.append(f"COL{i}_NAME")
            cols.append(f"COL{i}_VALUE")
        col_str = ", ".join(cols)

        # 1. Transfer to pressure_analysis
        cursor.execute(f"""
            INSERT INTO pressure_analysis (
                TEST_ID, TEST_NAME, SET_PRESSURE, SET_TIME, VALVE_SER_NO, PRESSURE_UNIT, STANDARD_NAME,
                VALVESIZE_NAME, VALVECLASS_NAME, VALVETYPE_NAME, SHELLMATERIAL_NAME,
                {col_str}, COUNT_ID,
                START_PRESSURE, START, RESULT_PRESSURE, END, ACTUAL_PRESSURE, VALVE_STATUS, CYCLE_COMPLETE
            )
            SELECT 
                TEST_ID, TEST_NAME, SET_PRESSURE, SET_TIME, VALVE_SER_NO, PRESSURE_UNIT, STANDARD_NAME,
                VALVESIZE_NAME, VALVECLASS_NAME, VALVETYPE_NAME, SHELLMATERIAL_NAME,
                {col_str}, COUNT_ID,
                START_PRESSURE, START, RESULT_PRESSURE, END, ACTUAL_PRESSURE, VALVE_STATUS, 'Yes'
            FROM temp_pressure_analysis
        """)
        
        # 2. Increment Serial count
        for row in result:
            serial_v = row[0]
            if serial_v not in processed_serials:
                cursor.execute("SELECT Serial_No FROM serial_tbl WHERE Serial_No = %s", [serial_v])
                serial_no = cursor.fetchone()
                if serial_no:
                    cursor.execute("UPDATE serial_tbl set Count_No = Count_No + 1 WHERE Serial_No = %s", [serial_v])
                else:
                    cursor.execute("INSERT INTO serial_tbl (Serial_No, Count_No) VALUES (%s, %s)", [serial_v, 1])
                processed_serials.add(serial_v)

        # 3. Export DB to PDF & Excel
        excel_urls = []
        for station_id, valve_ser_no in active_stations:
            count_id = ser_to_count.get(valve_ser_no)
            if count_id is not None:
                try:
                    export_DB(valve_ser_no, count_id, station_id)
                except Exception as e:
                    print(f"Error exporting DB for station {station_id}: {e}")
                
                try:
                    excel_url = generate_excel_report(valve_ser_no, count_id, station_id)
                    if excel_url:
                        excel_urls.append(excel_url)
                except Exception as e:
                    print(f"Error generating Excel for station {station_id}: {e}")

        # 4. Truncate temp table
        cursor.execute("TRUNCATE TABLE temp_pressure_analysis")
        truncate_currentstatus_service()
        
        # 5. Disable stations and clear extra data fields
        if active_stations:
            valve_ser_nos = [row[1] for row in active_stations]
            placeholders = ','.join(['%s'] * len(valve_ser_nos))
            
            # Build SET clause to clear COL1_NAME through COL50_VALUE
            cols_to_clear = []
            for i in range(1, 51):
                cols_to_clear.append(f"COL{i}_NAME=''")
                cols_to_clear.append(f"COL{i}_VALUE=''")
            clear_clause = ", ".join(cols_to_clear)
            
            cursor.execute(f"UPDATE master_temp_data SET STATION_STATUS = 'Disabled', CYCLE_COMPLETE = 'Yes', {clear_clause} WHERE VALVE_SER_NO IN ({placeholders})", valve_ser_nos)
        
        connection.commit()
    return {"success": True, "excel_urls": excel_urls}
