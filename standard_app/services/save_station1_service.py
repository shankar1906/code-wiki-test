from django.db import connection, transaction

def check_hmi_connection():
    """
    Check if HMI is connected by querying configuration_table
    Returns: bool (True if connected, False otherwise)
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT HMI_CONNECTION FROM configuration_table WHERE id=1")
            result = cursor.fetchone()
            hmi_status = result[0] if result else 'Disabled'
            return hmi_status == 'Enabled'
    except Exception as e:
        print(f"Error checking HMI connection: {e}")
        return False

def check_duplicate_serial_across_stations(serial_number, current_station_id):
    """
    Check if serial number exists in any other active station
    Args:
        serial_number: The serial number to check
        current_station_id: The current station ID (1, 2, 3, or 4)
    Returns: tuple (is_duplicate: bool, duplicate_station_id: int or None)
    """
    if not serial_number:
        return False, None
    
    serial_number = str(serial_number).strip()
    
    with connection.cursor() as cursor:
        # Check all other active stations
        cursor.execute("""
            SELECT ID, VALVE_SER_NO 
            FROM master_temp_data 
            WHERE ID != %s 
            AND STATION_STATUS = 'Enabled'
            AND VALVE_SER_NO IS NOT NULL
            AND VALVE_SER_NO != ''
        """, [current_station_id])
        
        results = cursor.fetchall()
        
        for row in results:
            station_id = row[0]
            other_serial = str(row[1]).strip() if row[1] else None
            
            if other_serial and serial_number == other_serial:
                return True, station_id
        
        return False, None

def check_duplicate_serial_station1(station1_serial):
    """
    Check if station 1 serial number matches any other active station
    Returns: tuple (is_duplicate: bool, duplicate_station_id: int or None)
    """
    return check_duplicate_serial_across_stations(station1_serial, 1)

def check_duplicate_serial_station2(station2_serial):
    """
    Check if station 2 serial number matches any other active station
    Returns: tuple (is_duplicate: bool, duplicate_station_id: int or None)
    """
    return check_duplicate_serial_across_stations(station2_serial, 2)

def check_duplicate_serial_station3(station3_serial):
    """
    Check if station 3 serial number matches any other active station
    Returns: tuple (is_duplicate: bool, duplicate_station_id: int or None)
    """
    return check_duplicate_serial_across_stations(station3_serial, 3)

def check_duplicate_serial_station4(station4_serial):
    """
    Check if station 4 serial number matches any other active station
    Returns: tuple (is_duplicate: bool, duplicate_station_id: int or None)
    """
    return check_duplicate_serial_across_stations(station4_serial, 4)


def save_station1(query, update_values):
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, update_values)
            connection.commit()

            cursor.execute(
                """SELECT GD_SERIAL_NUMBER, GD_PRESSURE_RANGE_PSI, GD_MEDIUM,
                          GD_DONE_DATE, GD_DUE_DATE
                   FROM gauge_details
                   WHERE GD_STATUS=%s AND GD_STATION_ID=%s""",
                [1, 1]
            )
            values = cursor.fetchall()

            cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE ID = 1")
            result = cursor.fetchone()
            station1_serial = str(result[0]).strip() if result and result[0] else None

            if values and station1_serial:
                for value in values:
                    cursor.execute(
                        """INSERT INTO pressure_gauge_analysis
                           (VALVE_SER_NO, INSTRUMENT_SER_NO, `RANGE`,
                            INSTRUMENT_TYPE, CAL_DUE_DATE, CAL_DONE_DATE, STATION_ID)
                           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                        [
                            station1_serial,
                            value[0],  # INSTRUMENT_SER_NO
                            value[1],  # RANGE
                            value[2],  # INSTRUMENT_TYPE
                            value[4],  # CAL_DUE_DATE
                            value[3],  # CAL_DONE_DATE
                            1
                        ]
                    )
                connection.commit()

            return True

    except Exception as e:
        print(f"Error in save_station1: {str(e)}")
        return False

           

def save_station2(query,update_values):        
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, update_values)
            connection.commit()

            cursor.execute(
                """SELECT GD_SERIAL_NUMBER, GD_PRESSURE_RANGE_PSI, GD_MEDIUM,
                          GD_DONE_DATE, GD_DUE_DATE
                   FROM gauge_details
                   WHERE GD_STATUS=%s AND GD_STATION_ID=%s""",
                [1, 2]
            )
            values = cursor.fetchall()

            cursor.execute("SELECT VALVE_SER_NO FROM master_temp_data WHERE ID = 2")
            result = cursor.fetchone()
            station1_serial = str(result[0]).strip() if result and result[0] else None

            if values and station1_serial:
                for value in values:
                    cursor.execute(
                        """INSERT INTO pressure_gauge_analysis
                           (VALVE_SER_NO, INSTRUMENT_SER_NO, `RANGE`,
                            INSTRUMENT_TYPE, CAL_DUE_DATE, CAL_DONE_DATE, STATION_ID)
                           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                        [
                            station1_serial,
                            value[0],  # INSTRUMENT_SER_NO
                            value[1],  # RANGE
                            value[2],  # INSTRUMENT_TYPE
                            value[4],  # CAL_DUE_DATE
                            value[3],  # CAL_DONE_DATE
                            2
                        ]
                    )
                connection.commit()

            return True

    except Exception as e:
        print("Error while update", str(e))
        return False
            
def insert_pressure_duration(testname, test_pressure, test_duration, active_testid, diabled_testid, pressureunit, valve_serial_no=None, station_number=1):
    try:        
        # STEP 1: flatten active list
        active = [item[0] for item in active_testid]

        # STEP 2: convert disabled list to int
        disabled = [int(x) for x in diabled_testid if str(x).isdigit()]

        # STEP 3: Find remaining active IDs
        remaining = [tid for tid in active if tid not in disabled]
    except Exception as e:
        print(f"ERROR in insert_pressure_duration: {str(e)}")
        raise
    
    if disabled:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM temp_testing_data 
                WHERE TEST_ID IN %s AND STATION_ID = %s AND VALVE_SERIAL_NO = %s
                """,
                [tuple(disabled), station_number, valve_serial_no]
            )

    # --- FILTER matched values by remaining list ---
    filtered_testname = []
    filtered_duration = []
    filtered_pressure = []

    for i, tid in enumerate(active):
        if tid not in disabled:
            filtered_testname.append(testname[i])
            filtered_duration.append(test_duration[i])
            filtered_pressure.append(test_pressure[i])

    # Now loop through filtered values
    for i in range(len(remaining)):
        tid = remaining[i]
        tn = filtered_testname[i]
        td = filtered_duration[i]
        tp = filtered_pressure[i]

        # pressure conversion
        if pressureunit.lower() == "psi":
            testing_pressure_psi = tp
            testing_pressure_bar = tp / 14.5
        else:
            testing_pressure_bar = tp
            testing_pressure_psi = tp * 14.5

        testing_duration_unit = "Sec"
        testing_duration_minutes = td / 60
        testing_pressure_kgcm2 = testing_pressure_bar

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT c.TEST_CATEGORY_MEDIUM, tt.TEST_CATEGORY_ID, c.PRESSURE_COLUMN_NAME, c.DURATION_COLUMN_NAME
                FROM test_type tt
                JOIN category c ON tt.TEST_CATEGORY_ID = c.TEST_CATEGORY_ID
                WHERE tt.TEST_TYPE_ID = %s
            """, [tid])
            rows = cursor.fetchall()
            if not rows:
                continue

            for row in rows:

                # -----------------------------
                # CHECK IF TEST_ID EXISTS FOR THIS STATION AND VALVE_SERIAL_NO
                # -----------------------------
                cursor.execute(
                    "SELECT COUNT(*) FROM temp_testing_data WHERE TEST_ID = %s AND STATION_ID = %s AND VALVE_SERIAL_NO = %s",
                    [tid, station_number, valve_serial_no]
                )
                exists = cursor.fetchone()[0]

                if exists:
                    # UPDATE EXISTING ROW FOR THIS STATION
                    cursor.execute("""
                        UPDATE temp_testing_data SET
                            TEST_NAME = %s,
                            TEST_MEDIUM = %s,
                            TEST_CATEGORY = %s,
                            COL_PRE = %s,
                            COL_DUR = %s,
                            TESTING_PR_UNIT = %s,
                            TESTING_PR_BAR = %s,
                            TESTING_PR_PSI = %s,
                            TESTING_PR_KGCM2 = %s,
                            TESTING_DUR_UNIT = %s,
                            TESTING_DUR_SEC = %s,
                            TESTING_DUR_MIN = %s
                        WHERE TEST_ID = %s AND STATION_ID = %s AND VALVE_SERIAL_NO = %s
                    """, [
                        tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes,
                        tid, station_number, valve_serial_no
                    ])
                else:
                    # INSERT NEW ROW FOR THIS STATION ONLY
                    cursor.execute("""
                        INSERT INTO temp_testing_data 
                        (STATION_ID,VALVE_SERIAL_NO,TEST_ID,TEST_NAME,TEST_MEDIUM,TEST_CATEGORY,COL_PRE,COL_DUR,
                        TESTING_PR_UNIT,TESTING_PR_BAR,TESTING_PR_PSI,TESTING_PR_KGCM2,
                        TESTING_DUR_UNIT,TESTING_DUR_SEC,TESTING_DUR_MIN)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, [
                        station_number, valve_serial_no, tid, tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes
                    ])
                

def insert_pressure_duration_s2(testname, test_pressure, test_duration, active_testid, diabled_testid, pressureunit, valve_serial_no_s2=None):
    try:        
        # STEP 1: flatten active list
        active = [item[0] for item in active_testid]

        # STEP 2: convert disabled list to int
        disabled = [int(x) for x in diabled_testid if str(x).isdigit()]

        # STEP 3: Find remaining active IDs
        remaining = [tid for tid in active if tid not in disabled]
    except Exception as e:
        print(f"ERROR in insert_pressure_duration_s2: {str(e)}")
        raise
    
    if disabled:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM temp_testing_data_s2 
                WHERE test_id IN %s
                """,
                [tuple(disabled)]
            )

    # --- FILTER matched values by remaining list ---
    filtered_testname = []
    filtered_duration = []
    filtered_pressure = []

    for i, tid in enumerate(active):
        if tid not in disabled:
            filtered_testname.append(testname[i])
            filtered_duration.append(test_duration[i])
            filtered_pressure.append(test_pressure[i])

    # Now loop through filtered values
    for i in range(len(remaining)):
        tid = remaining[i]
        tn = filtered_testname[i]
        td = filtered_duration[i]
        tp = filtered_pressure[i]

        # pressure conversion
        if pressureunit.lower() == "psi":
            testing_pressure_psi = tp
            testing_pressure_bar = tp / 14.5
        else:
            testing_pressure_bar = tp
            testing_pressure_psi = tp * 14.5

        testing_duration_unit = "Sec"
        testing_duration_minutes = td / 60
        testing_pressure_kgcm2 = testing_pressure_bar

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT c.TEST_CATEGORY_MEDIUM, tt.TEST_CATEGORY_ID, c.PRESSURE_COLUMN_NAME, c.DURATION_COLUMN_NAME
                FROM test_type tt
                JOIN category c ON tt.TEST_CATEGORY_ID = c.TEST_CATEGORY_ID
                WHERE tt.TEST_TYPE_ID = %s
            """, [tid])
            rows = cursor.fetchall()
            if not rows:
                continue

            for row in rows:

                # -----------------------------
                # CHECK IF TEST_ID EXISTS
                # -----------------------------
                cursor.execute(
                    "SELECT COUNT(*) FROM temp_testing_data_s2 WHERE TEST_ID = %s",
                    [tid]
                )
                exists = cursor.fetchone()[0]

                if exists:
                    # -----------------------------
                    # UPDATE EXISTING ROW
                    # -----------------------------
                    cursor.execute("""
                        UPDATE temp_testing_data_s2 SET
                            TEST_NAME = %s,
                            TEST_MEDIUM = %s,
                            TEST_CATEGORY = %s,
                            COL_PRE = %s,
                            COL_DUR = %s,
                            TESTING_PR_UNIT = %s,
                            TESTING_PR_BAR = %s,
                            TESTING_PR_PSI = %s,
                            TESTING_PR_KGCM2 = %s,
                            TESTING_DUR_UNIT = %s,
                            TESTING_DUR_SEC = %s,
                            TESTING_DUR_MIN = %s,
                            VALVE_SERIAL_NO = %s
                        WHERE TEST_ID = %s
                    """, [
                        tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes,
                        valve_serial_no_s2,
                        tid
                    ])
                else:
                    # -----------------------------
                    # INSERT NEW ROW
                    # -----------------------------
                    cursor.execute("""
                        INSERT INTO temp_testing_data_s2 
                        (TEST_ID,TEST_NAME,TEST_MEDIUM,TEST_CATEGORY,COL_PRE,COL_DUR,
                        TESTING_PR_UNIT,TESTING_PR_BAR,TESTING_PR_PSI,TESTING_PR_KGCM2,
                        TESTING_DUR_UNIT,TESTING_DUR_SEC,TESTING_DUR_MIN,VALVE_SERIAL_NO)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, [
                        tid, tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes, valve_serial_no_s2
                    ])
                    
        
       
 


def save_common_test_data(testname, test_pressure, test_duration, active_testid, disabled_testid, pressureunit):
    """
    Save test data for all active stations without serial number.
    This stores one set of values common to all active stations.
    VALVE_SERIAL_NO will be NULL to indicate this is common test data.
    """
    try:        
        # STEP 1: flatten active list - handle both list and list of tuples
        if active_testid and isinstance(active_testid[0], (list, tuple)):
            active = [item[0] for item in active_testid]
        else:
            active = active_testid  # Already a flat list

        # STEP 2: convert disabled list to int
        disabled = [int(x) for x in disabled_testid if str(x).isdigit()]

        # STEP 3: Find remaining active IDs
        remaining = [tid for tid in active if tid not in disabled]
    except Exception as e:
        print(f"ERROR in save_common_test_data: {str(e)}")
        raise
    
    # Delete disabled tests from common test data table (where VALVE_SERIAL_NO IS NULL)
    if disabled:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM temp_testing_data 
                WHERE TEST_ID IN %s AND VALVE_SERIAL_NO IS NULL
                """,
                [tuple(disabled)]
            )

    # Filter matched values by remaining list
    filtered_testname = []
    filtered_duration = []
    filtered_pressure = []

    for i, tid in enumerate(active):
        if tid not in disabled:
            filtered_testname.append(testname[i])
            filtered_duration.append(test_duration[i])
            filtered_pressure.append(test_pressure[i])

    # Loop through filtered values and save
    for i in range(len(remaining)):
        tid = remaining[i]
        tn = filtered_testname[i]
        td = filtered_duration[i]
        tp = filtered_pressure[i]

        # Pressure conversion
        if pressureunit.lower() == "psi":
            testing_pressure_psi = tp
            testing_pressure_bar = tp / 14.5
        else:
            testing_pressure_bar = tp
            testing_pressure_psi = tp * 14.5

        testing_duration_unit = "Sec"
        testing_duration_minutes = td / 60
        testing_pressure_kgcm2 = testing_pressure_bar

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT c.TEST_CATEGORY_MEDIUM, tt.TEST_CATEGORY_ID, c.PRESSURE_COLUMN_NAME, c.DURATION_COLUMN_NAME
                FROM test_type tt
                JOIN category c ON tt.TEST_CATEGORY_ID = c.TEST_CATEGORY_ID
                WHERE tt.TEST_TYPE_ID = %s
            """, [tid])
            rows = cursor.fetchall()
            if not rows:
                continue

            for row in rows:
                # Check if TEST_ID exists (where VALVE_SERIAL_NO IS NULL - common test data)
                cursor.execute(
                    "SELECT COUNT(*) FROM temp_testing_data WHERE TEST_ID = %s AND VALVE_SERIAL_NO IS NULL",
                    [tid]
                )
                exists = cursor.fetchone()[0]

                if exists:
                    # Update existing row
                    cursor.execute("""
                        UPDATE temp_testing_data SET
                            TEST_NAME = %s,
                            TEST_MEDIUM = %s,
                            TEST_CATEGORY = %s,
                            COL_PRE = %s,
                            COL_DUR = %s,
                            TESTING_PR_UNIT = %s,
                            TESTING_PR_BAR = %s,
                            TESTING_PR_PSI = %s,
                            TESTING_PR_KGCM2 = %s,
                            TESTING_DUR_UNIT = %s,
                            TESTING_DUR_SEC = %s,
                            TESTING_DUR_MIN = %s
                        WHERE TEST_ID = %s AND VALVE_SERIAL_NO IS NULL
                    """, [
                        tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes,
                        tid
                    ])
                else:
                    # Insert new row (VALVE_SERIAL_NO will be NULL)
                    cursor.execute("""
                        INSERT INTO temp_testing_data 
                        (VALVE_SERIAL_NO,TEST_ID,TEST_NAME,TEST_MEDIUM,TEST_CATEGORY,COL_PRE,COL_DUR,
                        TESTING_PR_UNIT,TESTING_PR_BAR,TESTING_PR_PSI,TESTING_PR_KGCM2,
                        TESTING_DUR_UNIT,TESTING_DUR_SEC,TESTING_DUR_MIN)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """, [
                        None,  # VALVE_SERIAL_NO = NULL for common test data
                        tid, tn, row[0], row[1], row[2], row[3],
                        pressureunit,
                        testing_pressure_bar, testing_pressure_psi, testing_pressure_kgcm2,
                        testing_duration_unit, td, testing_duration_minutes
                    ])
