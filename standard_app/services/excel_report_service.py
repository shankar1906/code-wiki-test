import os
import openpyxl
from django.db import connection
from datetime import datetime

def generate_excel_report(valve_serial_no, count_id, station_id):
    """
    Generates an Excel Report based on the template 'gcc report format.xlsx'
    Mappping database values directly into explicit cells.
    """
    try:
        template_path = os.path.join(os.path.dirname(__file__), '..', 'excel', 'l-and-t-m10-report.xlsx')
        if not os.path.exists(template_path):
            print("[EXCEL] Template file not found")
            return None

        # Load the workbook
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active

        with connection.cursor() as cursor:
            # 1. Fetch common metadata from pressure_analysis
            cursor.execute('''
                SELECT VALVESIZE_NAME, VALVETYPE_NAME, VALVECLASS_NAME, 
                       STANDARD_NAME, SHELLMATERIAL_NAME, TEST_ID, TEST_NAME, 
                       SET_PRESSURE, SET_TIME, START_PRESSURE, ACTUAL_PRESSURE, 
                       VALVE_STATUS, CYCLE_COMPLETED_DATE
                FROM pressure_analysis
                WHERE VALVE_SER_NO = %s AND COUNT_ID = %s
            ''', [valve_serial_no, count_id])
            test_rows = cursor.fetchall()
            
            if not test_rows:
                return None
                
            master_data = test_rows[0]
            valve_size = master_data[0] or ""
            valve_type = master_data[1] or ""
            valve_class = master_data[2] or ""
            standard = master_data[3] or ""
            shell_material = master_data[4] or ""
            completed_date = master_data[12]
            
            # Format Date & Time
            date_str = ""
            time_str = ""
            if completed_date:
                # Handle string or datetime type dynamically depending on DB engine
                if isinstance(completed_date, str):
                    try:
                        dt = datetime.strptime(completed_date, '%Y-%m-%d %H:%M:%S')
                    except ValueError:
                        dt = None
                else:
                    dt = completed_date
                    
                if dt:
                    date_str = dt.strftime('%d/%m/%Y')
                    time_str = dt.strftime('%H:%M:%S')

            # 2. Fetch all extra form columns mapping from COL1 to COL50 from master_temp_data
            # Reusing the logic from cycle_complete to select everything
            cursor.execute("SELECT * FROM master_temp_data WHERE VALVE_SER_NO = %s", [valve_serial_no])
            temp_data_row = cursor.fetchone()
            
            extra_data = {}
            if temp_data_row:
                col_names = [desc[0] for desc in cursor.description]
                row_dict = dict(zip(col_names, temp_data_row))
                
                # We dynamically map COL{i}_NAME to its COL{i}_VALUE inside extra_data dictionary
                for i in range(1, 51):
                    name_key = f'COL{i}_NAME'
                    value_key = f'COL{i}_VALUE'
                    name_val = row_dict.get(name_key)
                    value_val = row_dict.get(value_key)
                    
                    if name_val and isinstance(name_val, str):
                        # Clean up formatting for consistent dict key matching
                        std_key = name_val.strip().replace(' ', '_').replace('.', '').replace('__', '_').lower()
                        extra_data[std_key] = value_val
            
            # ----------------------------------------------------
            # Map Base Values to Template
            # ----------------------------------------------------
            def assign_val(cell_id, val, sep=", "):
                if val == '' or val is None: return
                val = str(val).strip()
                if not val: return
                
                target_cell = cell_id
                for merged_range in ws.merged_cells.ranges:
                    if cell_id in merged_range:
                        target_cell = merged_range.coord.split(':')[0]
                        break
                        
                current_val = ws[target_cell].value or ""
                if current_val and str(current_val).strip():
                    if val not in str(current_val):
                        ws[target_cell] = str(current_val) + sep + val
                else:
                    ws[target_cell] = val
                    
            assign_val('B10', f"{valve_class} & {valve_size}")
            assign_val('C10', extra_data.get('cat_no', valve_type))
            assign_val('J10', extra_data.get('gad_no', ''))
            assign_val('M10', extra_data.get('valve_tag_no', ''))
            assign_val('R10', valve_serial_no)
            assign_val('F10', shell_material)
            
            # Sale Order No / Sale Item No mapped to H10
            sale_order = extra_data.get('sale_order_no', '')
            sale_item = extra_data.get('sale_item_no', '')
            assign_val('H10', f"{sale_order} / {sale_item}".strip(' /'))

            assign_val('Z10', extra_data.get('painting_shade', ''))
            assign_val('F27', extra_data.get('actuator_make', ''))
            assign_val('Q27', extra_data.get('actuator_model', ''))
            
            # Additional Fields
            assign_val('Z3', extra_data.get('so_no', ''))
            assign_val('AF3', extra_data.get('dt', ''))
            assign_val('AJ3', extra_data.get('page_no', ''))
            assign_val('AH9', extra_data.get('eye_bolt_torque', ''))

            # Drying and testing
            t_air = '✔' if extra_data.get('water_drying_comp_air') == 'True' else '  '
            t_hot = '✔' if extra_data.get('water_drying_comp_hot_air') == 'True' else '  '
            t_oven = '✔' if extra_data.get('water_drying_heating_in_oven') == 'True' else '  '
            t_vac = '✔' if extra_data.get('water_drying_vacuum') == 'True' else '  '
            
            drying_text = [
                f"1. Comp Air {t_air}",
                f"2. Comp.Hot Air {t_hot}",
                f"3. Heating in Oven {t_oven}",
                f"4. Vacuum {t_vac}"
            ]
            ws['AI9'] = '\n'.join(drying_text)

            assign_val('AI5', extra_data.get('shift', ''))
            assign_val('AK5', extra_data.get('date', ''))

            assign_val('AG42', extra_data.get('tested_by', ''))
            assign_val('AK42', extra_data.get('witnessed_by', ''))

            assign_val('AK9', extra_data.get('result_of_drying', ''))
            assign_val('AL9', extra_data.get('testing_water_temp', ''))
            
            # Actuator Details
            assign_val('AD27', extra_data.get('actuator_sr_no', ''))
            assign_val('AJ28', extra_data.get('torque_setting', ''))

            # Body Details
            assign_val('V9', extra_data.get('body_heat_no', ''), sep='\n')
            assign_val('V10', extra_data.get('body_mpi_dp_no', ''), sep='\n')
            assign_val('V11', extra_data.get('body_rt_no', ''), sep='\n')

            # Bonnet Details
            assign_val('W9', extra_data.get('bonnet_heat_no', ''), sep='\n')
            assign_val('W10', extra_data.get('bonnet_mpi_dp_no', ''), sep='\n')
            assign_val('W11', extra_data.get('bonnet_rt_no', ''), sep='\n')

            # Extension Details
            assign_val('X9', extra_data.get('extn_heat_no', ''), sep='\n')
            assign_val('X10', extra_data.get('extn_mpi_dp_no', ''), sep='\n')
            assign_val('X11', extra_data.get('extn_rt_no', ''), sep='\n')
            
            def combine_fields(main, bp1, bp2):
                parts = []
                if main: parts.append(f"Main: {main}")
                if bp1: parts.append(f"BP1: {bp1}")
                if bp2: parts.append(f"BP2: {bp2}")
                return "\n".join(parts)
                
            assign_val('Y28', combine_fields(extra_data.get('actuator_details_main'), extra_data.get('actuator_details_bypass_1'), extra_data.get('actuator_details_bypass_2')))
            assign_val('AF28', combine_fields(extra_data.get('rpm_value_main'), extra_data.get('rpm_value_bypass_1'), extra_data.get('rpm_value_bypass_2')))
            assign_val('Y32', combine_fields(extra_data.get('wiring_diagram_main'), extra_data.get('wiring_diagram_bypass_1'), extra_data.get('wiring_diagram_bypass_2')))
            assign_val('AF32', combine_fields(extra_data.get('open_time_o_to_c_main'), extra_data.get('open_time_o_to_c_bypass_1'), extra_data.get('open_time_o_to_c_bypass_2')))
            assign_val('AJ32', combine_fields(extra_data.get('open_time_c_to_o_main'), extra_data.get('open_time_c_to_o_bypass_1'), extra_data.get('open_time_c_to_o_bypass_2')))
            assign_val('J47', extra_data.get('remarks', ''))
            
            # ----------------------------------------------------
            # Map Horizontal Test Run Grids to Template Row 12
            # ----------------------------------------------------
            for test in test_rows:
                t_name = test[6]
                if not t_name: continue
                
                col = None
                t_lower = t_name.lower()
                
                if 'primary' in t_lower or 'hydro shell' in t_lower: 
                    col = 'F'
                elif 'secondary' in t_lower: 
                    col = 'J'
                elif 'back' in t_lower: 
                    col = 'M'
                elif 'hydro seat l' in t_lower or 'hydro seat p' in t_lower or 'hydro seat n' in t_lower: 
                    col = 'V'
                elif 'hydro' in t_lower:
                    if 't side' in t_lower: col = 'Y'
                    else: col = 'V'  # L side or generic
                elif 'air' in t_lower:
                    if 't side' in t_lower: col = 'AG'
                    else: col = 'AC' # L side or generic
                elif 'low' in t_lower: col = 'AJ'
                
                if col:
                    assign_val(f'{col}13', test[7])  # Set Pressure
                    assign_val(f'{col}14', test[10]) # Actual Pressure
                    assign_val(f'{col}15', test[8])  # Set Time (Duration)

            # ----------------------------------------------------
            # Map Pressure Gauge Analysis data to E42-E45, H42-H45
            # E42-E43: Hydro instruments (INSTRUMENT_SER_NO)
            # E44-E45: Air instruments (INSTRUMENT_SER_NO)
            # H42-H43: Hydro CAL_DUE_DATE
            # H44-H45: Air CAL_DUE_DATE
            # ----------------------------------------------------
            cursor.execute("""
                SELECT INSTRUMENT_SER_NO, INSTRUMENT_TYPE, CAL_DUE_DATE
                FROM pressure_gauge_analysis
                WHERE VALVE_SER_NO = %s AND STATION_ID = %s
                ORDER BY INSTRUMENT_TYPE, ID
            """, [valve_serial_no, station_id])
            gauge_rows = cursor.fetchall()

            hydro_gauges = [(r[0], r[2]) for r in gauge_rows if r[1] and r[1].lower() in ('hydro', 'hytro')]
            air_gauges   = [(r[0], r[2]) for r in gauge_rows if r[1] and r[1].lower() == 'air']

            # Cell targets: rows 42-45
            gauge_cell_map = [
                ('E42', 'H42', hydro_gauges, 0),
                ('E43', 'H43', hydro_gauges, 1),
                ('E44', 'H44', air_gauges,   0),
                ('E45', 'H45', air_gauges,   1),
            ]

            for e_cell, h_cell, gauge_list, idx in gauge_cell_map:
                if idx < len(gauge_list):
                    instr_ser, cal_due = gauge_list[idx]
                    # Format CAL_DUE_DATE nicely
                    cal_due_str = ''
                    if cal_due:
                        if isinstance(cal_due, str):
                            try:
                                cal_due_str = datetime.strptime(cal_due, '%Y-%m-%d').strftime('%d/%m/%Y')
                            except ValueError:
                                cal_due_str = cal_due
                        else:
                            cal_due_str = cal_due.strftime('%d/%m/%Y')
                    assign_val(e_cell, instr_ser or '')
                    assign_val(h_cell, cal_due_str)

        # Generate output file
        export_dir = r"C:\Users\infot\Downloads"
        os.makedirs(export_dir, exist_ok=True)
        filename = f"{valve_serial_no}_Count-{count_id}_report.xlsx"
        filepath = os.path.join(export_dir, filename)
        
        wb.save(filepath)
        print(f"[EXCEL] Generated report: {filepath}")
        
        # Return URL-ready path or direct file
        return f"/api/cycle_complete/download_excel/?file={filename}"

    except Exception as e:
        print(f"[EXCEL] Error generating excel report: {e}")
        import traceback
        traceback.print_exc()
        return None
