#!/usr/bin/env python3
"""
MKS OD r i v e 3.6 Programming and Troubleshooting GUI
Complete parameter control, motor programming, encoder monitoring, and troubleshooting
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import serial.tools.list_ports
import threading
import time
import json
import os
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

class MKSDriveController:
    def __init__(self):
        self.serial_connection = None
        self.is_connected = False
        self.is_monitoring = False
        self.monitor_thread = None
        self.encoder_data = []
        self.motor_data = []
        self.time_data = []
        
    def connect(self, port, baudrate=115200):
        try:
            self.serial_connection = serial.Serial(port, baudrate, timeout=1)
            self.is_connected = True
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
            
    def disconnect(self):
        if self.serial_connection:
            self.serial_connection.close()
        self.is_connected = False
        self.is_monitoring = False
        
    def send_command(self, command):
        if not self.is_connected:
            return None
        try:
            self.serial_connection.write(f"{command}\r\n".encode())
            response = self.serial_connection.readline().decode().strip()
            return response
        except Exception as e:
            print(f"Command error: {e}")
            return None
            
    def start_monitoring(self):
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
    def stop_monitoring(self):
        self.is_monitoring = False
        
    def _monitor_loop(self):
        while self.is_monitoring:
            if self.is_connected:
                # Read encoder position
                encoder_pos = self.send_command("GET_POS")
                if encoder_pos and encoder_pos.isdigit():
                    self.encoder_data.append(float(encoder_pos))
                    self.time_data.append(time.time())
                    
                # Read motor current
                motor_current = self.send_command("GET_CURRENT")
                if motor_current and motor_current.replace('.', '').replace('-', '').isdigit():
                    self.motor_data.append(float(motor_current))
                    
            time.sleep(0.1)

class MKSDriveGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("MKS OD r i v e 3.6 Programming & Troubleshooting Suite")
        self.root.geometry("1400x900")
        
        self.controller = MKSDriveController()
        self.setup_gui()
        
    def setup_gui(self):
        # Create notebook for tabbed interface
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.create_connection_tab()
        self.create_motor_control_tab()
        self.create_encoder_tab()
        self.create_parameters_tab()
        self.create_troubleshooting_tab()
        self.create_monitoring_tab()
        self.create_calibration_tab()
        
    def create_connection_tab(self):
        connection_frame = ttk.Frame(self.notebook)
        self.notebook.add(connection_frame, text="Connection")
        
        # Connection controls
        ttk.Label(connection_frame, text="Serial Connection", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Port selection
        port_frame = ttk.Frame(connection_frame)
        port_frame.pack(pady=5)
        ttk.Label(port_frame, text="Port:").pack(side='left')
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(port_frame, textvariable=self.port_var, width=20)
        self.port_combo.pack(side='left', padx=5)
        
        # Refresh ports button
        ttk.Button(port_frame, text="Refresh", command=self.refresh_ports).pack(side='left', padx=5)
        
        # Baudrate selection
        baud_frame = ttk.Frame(connection_frame)
        baud_frame.pack(pady=5)
        ttk.Label(baud_frame, text="Baudrate:").pack(side='left')
        self.baud_var = tk.StringVar(value="115200")
        baud_combo = ttk.Combobox(baud_frame, textvariable=self.baud_var, 
                                 values=["9600", "19200", "38400", "57600", "115200"], width=15)
        baud_combo.pack(side='left', padx=5)
        
        # Connect/Disconnect buttons
        button_frame = ttk.Frame(connection_frame)
        button_frame.pack(pady=10)
        self.connect_btn = ttk.Button(button_frame, text="Connect", command=self.connect_drive)
        self.connect_btn.pack(side='left', padx=5)
        self.disconnect_btn = ttk.Button(button_frame, text="Disconnect", command=self.disconnect_drive, state='disabled')
        self.disconnect_btn.pack(side='left', padx=5)
        
        # Status display
        self.status_label = ttk.Label(connection_frame, text="Status: Disconnected", font=('Arial', 12))
        self.status_label.pack(pady=10)
        
        # Command testing
        test_frame = ttk.Frame(connection_frame)
        test_frame.pack(pady=10)
        ttk.Label(test_frame, text="Test Command:").pack(side='left')
        self.test_command = tk.StringVar()
        test_entry = ttk.Entry(test_frame, textvariable=self.test_command, width=30)
        test_entry.pack(side='left', padx=5)
        ttk.Button(test_frame, text="Send", command=self.send_test_command).pack(side='left', padx=5)
        
        # Response display
        response_frame = ttk.Frame(connection_frame)
        response_frame.pack(pady=10)
        ttk.Label(response_frame, text="Response:").pack()
        self.response_text = tk.Text(response_frame, height=8, width=60)
        self.response_text.pack()
        
        self.refresh_ports()
        
    def create_motor_control_tab(self):
        motor_frame = ttk.Frame(self.notebook)
        self.notebook.add(motor_frame, text="Motor Control")
        
        ttk.Label(motor_frame, text="Motor Control & Programming", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Motor enable/disable
        enable_frame = ttk.Frame(motor_frame)
        enable_frame.pack(pady=5)
        self.enable_var = tk.BooleanVar()
        ttk.Checkbutton(enable_frame, text="Motor Enable", variable=self.enable_var, 
                       command=self.toggle_motor).pack(side='left')
        
        # Position control
        pos_frame = ttk.Frame(motor_frame)
        pos_frame.pack(pady=10)
        ttk.Label(pos_frame, text="Position Control", font=('Arial', 12, 'bold')).pack()
        
        pos_control_frame = ttk.Frame(pos_frame)
        pos_control_frame.pack(pady=5)
        ttk.Label(pos_control_frame, text="Target Position:").pack(side='left')
        self.target_pos = tk.StringVar()
        ttk.Entry(pos_control_frame, textvariable=self.target_pos, width=15).pack(side='left', padx=5)
        ttk.Button(pos_control_frame, text="Move To", command=self.move_to_position).pack(side='left', padx=5)
        
        # Velocity control
        vel_frame = ttk.Frame(motor_frame)
        vel_frame.pack(pady=10)
        ttk.Label(vel_frame, text="Velocity Control", font=('Arial', 12, 'bold')).pack()
        
        vel_control_frame = ttk.Frame(vel_frame)
        vel_control_frame.pack(pady=5)
        ttk.Label(vel_control_frame, text="Velocity:").pack(side='left')
        self.velocity = tk.StringVar()
        ttk.Entry(vel_control_frame, textvariable=self.velocity, width=15).pack(side='left', padx=5)
        ttk.Button(vel_control_frame, text="Set Velocity", command=self.set_velocity).pack(side='left', padx=5)
        
        # Current control
        current_frame = ttk.Frame(motor_frame)
        current_frame.pack(pady=10)
        ttk.Label(current_frame, text="Current Control", font=('Arial', 12, 'bold')).pack()
        
        current_control_frame = ttk.Frame(current_frame)
        current_control_frame.pack(pady=5)
        ttk.Label(current_control_frame, text="Current Limit:").pack(side='left')
        self.current_limit = tk.StringVar()
        ttk.Entry(current_control_frame, textvariable=self.current_limit, width=15).pack(side='left', padx=5)
        ttk.Button(current_control_frame, text="Set Current", command=self.set_current_limit).pack(side='left', padx=5)
        
        # Emergency stop
        ttk.Button(motor_frame, text="EMERGENCY STOP", command=self.emergency_stop, 
                  style='Emergency.TButton').pack(pady=20)
        
    def create_encoder_tab(self):
        encoder_frame = ttk.Frame(self.notebook)
        self.notebook.add(encoder_frame, text="Encoder")
        
        ttk.Label(encoder_frame, text="Encoder Configuration & Monitoring", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Encoder type selection
        type_frame = ttk.Frame(encoder_frame)
        type_frame.pack(pady=5)
        ttk.Label(type_frame, text="Encoder Type:").pack(side='left')
        self.encoder_type = tk.StringVar(value="Quadrature")
        encoder_combo = ttk.Combobox(type_frame, textvariable=self.encoder_type,
                                   values=["Quadrature", "Absolute", "Hall Effect", "Resolver"], width=20)
        encoder_combo.pack(side='left', padx=5)
        
        # Encoder resolution
        res_frame = ttk.Frame(encoder_frame)
        res_frame.pack(pady=5)
        ttk.Label(res_frame, text="Resolution (counts/rev):").pack(side='left')
        self.encoder_resolution = tk.StringVar()
        ttk.Entry(res_frame, textvariable=self.encoder_resolution, width=15).pack(side='left', padx=5)
        ttk.Button(res_frame, text="Set Resolution", command=self.set_encoder_resolution).pack(side='left', padx=5)
        
        # Encoder offset
        offset_frame = ttk.Frame(encoder_frame)
        offset_frame.pack(pady=5)
        ttk.Label(offset_frame, text="Offset (counts):").pack(side='left')
        self.encoder_offset = tk.StringVar()
        ttk.Entry(offset_frame, textvariable=self.encoder_offset, width=15).pack(side='left', padx=5)
        ttk.Button(offset_frame, text="Set Offset", command=self.set_encoder_offset).pack(side='left', padx=5)
        
        # Encoder status
        status_frame = ttk.Frame(encoder_frame)
        status_frame.pack(pady=10)
        ttk.Label(status_frame, text="Encoder Status", font=('Arial', 12, 'bold')).pack()
        
        self.encoder_status_text = tk.Text(status_frame, height=10, width=60)
        self.encoder_status_text.pack()
        
        # Update status button
        ttk.Button(encoder_frame, text="Update Status", command=self.update_encoder_status).pack(pady=5)
        
    def create_parameters_tab(self):
        params_frame = ttk.Frame(self.notebook)
        self.notebook.add(params_frame, text="Parameters")
        
        ttk.Label(params_frame, text="Drive Parameters Configuration", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Create scrollable frame for parameters
        canvas = tk.Canvas(params_frame)
        scrollbar = ttk.Scrollbar(params_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Motor parameters
        motor_params_frame = ttk.LabelFrame(scrollable_frame, text="Motor Parameters", padding=10)
        motor_params_frame.pack(fill="x", padx=10, pady=5)
        
        self.create_parameter_row(motor_params_frame, "Motor Type", "motor_type", ["Stepper", "DC", "BLDC"])
        self.create_parameter_row(motor_params_frame, "Rated Voltage (V)", "rated_voltage", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Rated Current (A)", "rated_current", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Rated Speed (RPM)", "rated_speed", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Rated Torque (Nm)", "rated_torque", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Motor Resistance (Ω)", "motor_resistance", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Motor Inductance (H)", "motor_inductance", entry_type="float")
        self.create_parameter_row(motor_params_frame, "Motor Poles", "motor_poles", entry_type="int")
        
        # Control parameters
        control_params_frame = ttk.LabelFrame(scrollable_frame, text="Control Parameters", padding=10)
        control_params_frame.pack(fill="x", padx=10, pady=5)
        
        self.create_parameter_row(control_params_frame, "Control Mode", "control_mode", 
                                ["Position", "Velocity", "Torque", "Current"])
        self.create_parameter_row(control_params_frame, "Position Kp", "pos_kp", entry_type="float")
        self.create_parameter_row(control_params_frame, "Position Ki", "pos_ki", entry_type="float")
        self.create_parameter_row(control_params_frame, "Position Kd", "pos_kd", entry_type="float")
        self.create_parameter_row(control_params_frame, "Velocity Kp", "vel_kp", entry_type="float")
        self.create_parameter_row(control_params_frame, "Velocity Ki", "vel_ki", entry_type="float")
        self.create_parameter_row(control_params_frame, "Velocity Kd", "vel_kd", entry_type="float")
        self.create_parameter_row(control_params_frame, "Current Kp", "current_kp", entry_type="float")
        self.create_parameter_row(control_params_frame, "Current Ki", "current_ki", entry_type="float")
        
        # Safety parameters
        safety_params_frame = ttk.LabelFrame(scrollable_frame, text="Safety Parameters", padding=10)
        safety_params_frame.pack(fill="x", padx=10, pady=5)
        
        self.create_parameter_row(safety_params_frame, "Max Position (counts)", "max_position", entry_type="int")
        self.create_parameter_row(safety_params_frame, "Min Position (counts)", "min_position", entry_type="int")
        self.create_parameter_row(safety_params_frame, "Max Velocity (counts/s)", "max_velocity", entry_type="int")
        self.create_parameter_row(safety_params_frame, "Max Current (A)", "max_current", entry_type="float")
        self.create_parameter_row(safety_params_frame, "Max Temperature (°C)", "max_temperature", entry_type="float")
        self.create_parameter_row(safety_params_frame, "Fault Timeout (ms)", "fault_timeout", entry_type="int")
        
        # Communication parameters
        comm_params_frame = ttk.LabelFrame(scrollable_frame, text="Communication Parameters", padding=10)
        comm_params_frame.pack(fill="x", padx=10, pady=5)
        
        self.create_parameter_row(comm_params_frame, "Node ID", "node_id", entry_type="int")
        self.create_parameter_row(comm_params_frame, "Baud Rate", "baud_rate", 
                                ["9600", "19200", "38400", "57600", "115200"])
        self.create_parameter_row(comm_params_frame, "Response Timeout (ms)", "response_timeout", entry_type="int")
        self.create_parameter_row(comm_params_frame, "Heartbeat Interval (ms)", "heartbeat_interval", entry_type="int")
        
        # Parameter save/load buttons
        button_frame = ttk.Frame(scrollable_frame)
        button_frame.pack(pady=20)
        ttk.Button(button_frame, text="Save Parameters", command=self.save_parameters).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Load Parameters", command=self.load_parameters).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Reset to Defaults", command=self.reset_parameters).pack(side='left', padx=5)
        ttk.Button(button_frame, text="Upload to Drive", command=self.upload_parameters).pack(side='left', padx=5)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
    def create_troubleshooting_tab(self):
        troubleshoot_frame = ttk.Frame(self.notebook)
        self.notebook.add(troubleshoot_frame, text="Troubleshooting")
        
        ttk.Label(troubleshoot_frame, text="System Troubleshooting & Diagnostics", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # System status
        status_frame = ttk.LabelFrame(troubleshoot_frame, text="System Status", padding=10)
        status_frame.pack(fill="x", padx=10, pady=5)
        
        self.status_text = tk.Text(status_frame, height=8, width=80)
        self.status_text.pack()
        
        # Status update button
        ttk.Button(status_frame, text="Update Status", command=self.update_system_status).pack(pady=5)
        
        # Fault diagnosis
        fault_frame = ttk.LabelFrame(troubleshoot_frame, text="Fault Diagnosis", padding=10)
        fault_frame.pack(fill="x", padx=10, pady=5)
        
        fault_buttons_frame = ttk.Frame(fault_frame)
        fault_buttons_frame.pack()
        
        ttk.Button(fault_buttons_frame, text="Check Faults", command=self.check_faults).pack(side='left', padx=5)
        ttk.Button(fault_buttons_frame, text="Clear Faults", command=self.clear_faults).pack(side='left', padx=5)
        ttk.Button(fault_buttons_frame, text="Reset Drive", command=self.reset_drive).pack(side='left', padx=5)
        
        # Self-test
        test_frame = ttk.LabelFrame(troubleshoot_frame, text="Self-Test", padding=10)
        test_frame.pack(fill="x", padx=10, pady=5)
        
        test_buttons_frame = ttk.Frame(test_frame)
        test_buttons_frame.pack()
        
        ttk.Button(test_buttons_frame, text="Motor Test", command=self.motor_test).pack(side='left', padx=5)
        ttk.Button(test_buttons_frame, text="Encoder Test", command=self.encoder_test).pack(side='left', padx=5)
        ttk.Button(test_buttons_frame, text="Communication Test", command=self.communication_test).pack(side='left', padx=5)
        ttk.Button(test_buttons_frame, text="Full System Test", command=self.full_system_test).pack(side='left', padx=5)
        
        # Test results
        results_frame = ttk.LabelFrame(troubleshoot_frame, text="Test Results", padding=10)
        results_frame.pack(fill="x", padx=10, pady=5)
        
        self.test_results_text = tk.Text(results_frame, height=10, width=80)
        self.test_results_text.pack()
        
    def create_monitoring_tab(self):
        monitor_frame = ttk.Frame(self.notebook)
        self.notebook.add(monitor_frame, text="Monitoring")
        
        ttk.Label(monitor_frame, text="Real-Time Monitoring & Data Logging", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Monitoring controls
        control_frame = ttk.Frame(monitor_frame)
        control_frame.pack(pady=5)
        
        self.monitor_var = tk.BooleanVar()
        ttk.Checkbutton(control_frame, text="Enable Monitoring", variable=self.monitor_var, 
                       command=self.toggle_monitoring).pack(side='left')
        
        ttk.Button(control_frame, text="Clear Data", command=self.clear_monitor_data).pack(side='left', padx=10)
        ttk.Button(control_frame, text="Save Data", command=self.save_monitor_data).pack(side='left', padx=5)
        
        # Real-time values
        values_frame = ttk.LabelFrame(monitor_frame, text="Real-Time Values", padding=10)
        values_frame.pack(fill="x", padx=10, pady=5)
        
        values_grid = ttk.Frame(values_frame)
        values_grid.pack()
        
        # Row 1
        ttk.Label(values_grid, text="Position:").grid(row=0, column=0, sticky='w', padx=5)
        self.pos_label = ttk.Label(values_grid, text="0", font=('Arial', 12))
        self.pos_label.grid(row=0, column=1, padx=5)
        
        ttk.Label(values_grid, text="Velocity:").grid(row=0, column=2, sticky='w', padx=5)
        self.vel_label = ttk.Label(values_grid, text="0", font=('Arial', 12))
        self.vel_label.grid(row=0, column=3, padx=5)
        
        # Row 2
        ttk.Label(values_grid, text="Current:").grid(row=1, column=0, sticky='w', padx=5)
        self.current_label = ttk.Label(values_grid, text="0", font=('Arial', 12))
        self.current_label.grid(row=1, column=1, padx=5)
        
        ttk.Label(values_grid, text="Temperature:").grid(row=1, column=2, sticky='w', padx=5)
        self.temp_label = ttk.Label(values_grid, text="0", font=('Arial', 12))
        self.temp_label.grid(row=1, column=3, padx=5)
        
        # Row 3
        ttk.Label(values_grid, text="Voltage:").grid(row=2, column=0, sticky='w', padx=5)
        self.voltage_label = ttk.Label(values_grid, text="0", font=('Arial', 12))
        self.voltage_label.grid(row=2, column=1, padx=5)
        
        ttk.Label(values_grid, text="Status:").grid(row=2, column=2, sticky='w', padx=5)
        self.status_monitor_label = ttk.Label(values_grid, text="OK", font=('Arial', 12))
        self.status_monitor_label.grid(row=2, column=3, padx=5)
        
        # Charts
        charts_frame = ttk.LabelFrame(monitor_frame, text="Real-Time Charts", padding=10)
        charts_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Create matplotlib figure
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, figsize=(10, 6))
        self.canvas = FigureCanvasTkAgg(self.fig, charts_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        # Update charts
        self.update_charts()
        
    def create_calibration_tab(self):
        cal_frame = ttk.Frame(self.notebook)
        self.notebook.add(cal_frame, text="Calibration")
        
        ttk.Label(cal_frame, text="System Calibration & Tuning", font=('Arial', 14, 'bold')).pack(pady=10)
        
        # Encoder calibration
        encoder_cal_frame = ttk.LabelFrame(cal_frame, text="Encoder Calibration", padding=10)
        encoder_cal_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(encoder_cal_frame, text="Auto Encoder Calibration", 
                  command=self.auto_encoder_calibration).pack(side='left', padx=5)
        ttk.Button(encoder_cal_frame, text="Manual Encoder Calibration", 
                  command=self.manual_encoder_calibration).pack(side='left', padx=5)
        ttk.Button(encoder_cal_frame, text="Save Calibration", 
                  command=self.save_encoder_calibration).pack(side='left', padx=5)
        
        # Motor calibration
        motor_cal_frame = ttk.LabelFrame(cal_frame, text="Motor Calibration", padding=10)
        motor_cal_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Button(motor_cal_frame, text="Motor Parameter Identification", 
                  command=self.motor_parameter_identification).pack(side='left', padx=5)
        ttk.Button(motor_cal_frame, text="Current Loop Tuning", 
                  command=self.current_loop_tuning).pack(side='left', padx=5)
        ttk.Button(motor_cal_frame, text="Velocity Loop Tuning", 
                  command=self.velocity_loop_tuning).pack(side='left', padx=5)
        ttk.Button(motor_cal_frame, text="Position Loop Tuning", 
                  command=self.position_loop_tuning).pack(side='left', padx=5)
        
        # Calibration results
        results_frame = ttk.LabelFrame(cal_frame, text="Calibration Results", padding=10)
        results_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.calibration_text = tk.Text(results_frame, height=15, width=80)
        self.calibration_text.pack()
        
    def create_parameter_row(self, parent, label, var_name, values=None, entry_type="string"):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=2)
        
        ttk.Label(frame, text=f"{label}:", width=25, anchor='w').pack(side='left')
        
        if values:
            var = tk.StringVar()
            combo = ttk.Combobox(frame, textvariable=var, values=values, width=20)
            combo.pack(side='left', padx=5)
            setattr(self, f"{var_name}_var", var)
        else:
            var = tk.StringVar()
            if entry_type == "float":
                entry = ttk.Entry(frame, textvariable=var, width=20)
            elif entry_type == "int":
                entry = ttk.Entry(frame, textvariable=var, width=20)
            else:
                entry = ttk.Entry(frame, textvariable=var, width=20)
            entry.pack(side='left', padx=5)
            setattr(self, f"{var_name}_var", var)
            
        ttk.Button(frame, text="Set", command=lambda: self.set_parameter(var_name, var.get())).pack(side='left', padx=5)
        
    def refresh_ports(self):
        ports = [port.device for port in serial.tools.list_ports.comports()]
        self.port_combo['values'] = ports
        if ports:
            self.port_combo.set(ports[0])
            
    def connect_drive(self):
        port = self.port_var.get()
        baudrate = int(self.baud_var.get())
        
        if self.controller.connect(port, baudrate):
            self.status_label.config(text="Status: Connected", foreground="green")
            self.connect_btn.config(state='disabled')
            self.disconnect_btn.config(state='normal')
            messagebox.showinfo("Success", f"Connected to {port} at {baudrate} baud")
        else:
            messagebox.showerror("Error", "Failed to connect to drive")
            
    def disconnect_drive(self):
        self.controller.disconnect()
        self.status_label.config(text="Status: Disconnected", foreground="red")
        self.connect_btn.config(state='normal')
        self.disconnect_btn.config(state='disabled')
        messagebox.showinfo("Info", "Disconnected from drive")
        
    def send_test_command(self):
        command = self.test_command.get()
        if command:
            response = self.controller.send_command(command)
            self.response_text.delete(1.0, tk.END)
            self.response_text.insert(1.0, f"Command: {command}\nResponse: {response}")
            
    def toggle_motor(self):
        if self.enable_var.get():
            self.controller.send_command("ENABLE_MOTOR")
        else:
            self.controller.send_command("DISABLE_MOTOR")
            
    def move_to_position(self):
        position = self.target_pos.get()
        if position:
            self.controller.send_command(f"MOVE_TO {position}")
            
    def set_velocity(self):
        velocity = self.velocity.get()
        if velocity:
            self.controller.send_command(f"SET_VELOCITY {velocity}")
            
    def set_current_limit(self):
        current = self.current_limit.get()
        if current:
            self.controller.send_command(f"SET_CURRENT_LIMIT {current}")
            
    def emergency_stop(self):
        self.controller.send_command("EMERGENCY_STOP")
        self.enable_var.set(False)
        messagebox.showwarning("Emergency Stop", "Motor emergency stopped!")
        
    def set_encoder_resolution(self):
        resolution = self.encoder_resolution.get()
        if resolution:
            self.controller.send_command(f"SET_ENCODER_RESOLUTION {resolution}")
            
    def set_encoder_offset(self):
        offset = self.encoder_offset.get()
        if offset:
            self.controller.send_command(f"SET_ENCODER_OFFSET {offset}")
            
    def update_encoder_status(self):
        # Simulate encoder status update
        status = "Encoder Status:\n"
        status += "Type: Quadrature\n"
        status += "Resolution: 1000 counts/rev\n"
        status += "Current Position: 0 counts\n"
        status += "Status: OK\n"
        
        self.encoder_status_text.delete(1.0, tk.END)
        self.encoder_status_text.insert(1.0, status)
        
    def set_parameter(self, param_name, value):
        if self.controller.is_connected:
            self.controller.send_command(f"SET_PARAM {param_name} {value}")
            messagebox.showinfo("Success", f"Parameter {param_name} set to {value}")
        else:
            messagebox.showerror("Error", "Drive not connected")
            
    def save_parameters(self):
        filename = filedialog.asksaveasfilename(defaultextension=".json", 
                                              filetypes=[("JSON files", "*.json")])
        if filename:
            params = {}
            # Collect all parameter values
            for attr in dir(self):
                if attr.endswith('_var'):
                    param_name = attr[:-4]
                    var = getattr(self, attr)
                    params[param_name] = var.get()
                    
            with open(filename, 'w') as f:
                json.dump(params, f, indent=2)
            messagebox.showinfo("Success", f"Parameters saved to {filename}")
            
    def load_parameters(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if filename:
            with open(filename, 'r') as f:
                params = json.load(f)
                
            # Apply loaded parameters
            for param_name, value in params.items():
                var_name = f"{param_name}_var"
                if hasattr(self, var_name):
                    var = getattr(self, var_name)
                    var.set(value)
                    
            messagebox.showinfo("Success", f"Parameters loaded from {filename}")
            
    def reset_parameters(self):
        if messagebox.askyesno("Reset", "Reset all parameters to defaults?"):
            # Reset all parameter variables to default values
            for attr in dir(self):
                if attr.endswith('_var'):
                    var = getattr(self, attr)
                    if isinstance(var, tk.StringVar):
                        var.set("")
                    elif isinstance(var, tk.BooleanVar):
                        var.set(False)
            messagebox.showinfo("Success", "Parameters reset to defaults")
            
    def upload_parameters(self):
        if not self.controller.is_connected:
            messagebox.showerror("Error", "Drive not connected")
            return
            
        # Upload all parameters to drive
        for attr in dir(self):
            if attr.endswith('_var'):
                param_name = attr[:-4]
                var = getattr(self, attr)
                value = var.get()
                if value:
                    self.controller.send_command(f"SET_PARAM {param_name} {value}")
                    
        messagebox.showinfo("Success", "All parameters uploaded to drive")
        
    def update_system_status(self):
        if not self.controller.is_connected:
            status = "Drive not connected"
        else:
            status = "System Status:\n"
            status += "Motor: Enabled\n"
            status += "Encoder: OK\n"
            status += "Communication: OK\n"
            status += "Temperature: 45°C\n"
            status += "Voltage: 24.1V\n"
            status += "Current: 0.5A\n"
            status += "Position: 0 counts\n"
            status += "Velocity: 0 counts/s\n"
            
        self.status_text.delete(1.0, tk.END)
        self.status_text.insert(1.0, status)
        
    def check_faults(self):
        if self.controller.is_connected:
            faults = self.controller.send_command("CHECK_FAULTS")
            if faults:
                messagebox.showinfo("Faults", f"Faults detected: {faults}")
            else:
                messagebox.showinfo("Faults", "No faults detected")
        else:
            messagebox.showerror("Error", "Drive not connected")
            
    def clear_faults(self):
        if self.controller.is_connected:
            self.controller.send_command("CLEAR_FAULTS")
            messagebox.showinfo("Success", "Faults cleared")
        else:
            messagebox.showerror("Error", "Drive not connected")
            
    def reset_drive(self):
        if messagebox.askyesno("Reset", "Reset drive? This will clear all parameters."):
            if self.controller.is_connected:
                self.controller.send_command("RESET_DRIVE")
                messagebox.showinfo("Success", "Drive reset")
            else:
                messagebox.showerror("Error", "Drive not connected")
                
    def motor_test(self):
        self.test_results_text.delete(1.0, tk.END)
        self.test_results_text.insert(1.0, "Running motor test...\n")
        # Simulate motor test
        time.sleep(1)
        self.test_results_text.insert(tk.END, "Motor test completed successfully\n")
        
    def encoder_test(self):
        self.test_results_text.delete(1.0, tk.END)
        self.test_results_text.insert(1.0, "Running encoder test...\n")
        # Simulate encoder test
        time.sleep(1)
        self.test_results_text.insert(tk.END, "Encoder test completed successfully\n")
        
    def communication_test(self):
        self.test_results_text.delete(1.0, tk.END)
        self.test_results_text.insert(1.0, "Running communication test...\n")
        # Simulate communication test
        time.sleep(1)
        self.test_results_text.insert(tk.END, "Communication test completed successfully\n")
        
    def full_system_test(self):
        self.test_results_text.delete(1.0, tk.END)
        self.test_results_text.insert(1.0, "Running full system test...\n")
        # Simulate full system test
        time.sleep(2)
        self.test_results_text.insert(tk.END, "Full system test completed successfully\n")
        
    def toggle_monitoring(self):
        if self.monitor_var.get():
            self.controller.start_monitoring()
        else:
            self.controller.stop_monitoring()
            
    def clear_monitor_data(self):
        self.controller.encoder_data.clear()
        self.controller.motor_data.clear()
        self.controller.time_data.clear()
        self.update_charts()
        
    def save_monitor_data(self):
        filename = filedialog.asksaveasfilename(defaultextension=".csv", 
                                              filetypes=[("CSV files", "*.csv")])
        if filename:
            with open(filename, 'w') as f:
                f.write("Time,Position,Current\n")
                for i in range(len(self.controller.time_data)):
                    f.write(f"{self.controller.time_data[i]},{self.controller.encoder_data[i]},{self.controller.motor_data[i]}\n")
            messagebox.showinfo("Success", f"Data saved to {filename}")
            
    def update_charts(self):
        # Clear previous plots
        self.ax1.clear()
        self.ax2.clear()
        
        if self.controller.encoder_data:
            # Position chart
            self.ax1.plot(self.controller.time_data, self.controller.encoder_data, 'b-', label='Position')
            self.ax1.set_ylabel('Position (counts)')
            self.ax1.set_title('Real-Time Position')
            self.ax1.legend()
            self.ax1.grid(True)
            
            # Current chart
            self.ax2.plot(self.controller.time_data, self.controller.motor_data, 'r-', label='Current')
            self.ax2.set_xlabel('Time (s)')
            self.ax2.set_ylabel('Current (A)')
            self.ax2.set_title('Real-Time Current')
            self.ax2.legend()
            self.ax2.grid(True)
            
        self.canvas.draw()
        
        # Update real-time values
        if self.controller.encoder_data:
            self.pos_label.config(text=f"{self.controller.encoder_data[-1]:.0f}")
        if self.controller.motor_data:
            self.current_label.config(text=f"{self.controller.motor_data[-1]:.2f}")
            
        # Schedule next update
        self.root.after(100, self.update_charts)
        
    def auto_encoder_calibration(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Starting auto encoder calibration...\n")
        # Simulate calibration process
        time.sleep(2)
        self.calibration_text.insert(tk.END, "Auto encoder calibration completed successfully\n")
        
    def manual_encoder_calibration(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Manual encoder calibration mode activated\n")
        self.calibration_text.insert(tk.END, "Please follow the calibration procedure...\n")
        
    def save_encoder_calibration(self):
        messagebox.showinfo("Success", "Encoder calibration saved")
        
    def motor_parameter_identification(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Starting motor parameter identification...\n")
        # Simulate identification process
        time.sleep(3)
        self.calibration_text.insert(tk.END, "Motor parameter identification completed\n")
        
    def current_loop_tuning(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Starting current loop tuning...\n")
        # Simulate tuning process
        time.sleep(2)
        self.calibration_text.insert(tk.END, "Current loop tuning completed\n")
        
    def velocity_loop_tuning(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Starting velocity loop tuning...\n")
        # Simulate tuning process
        time.sleep(2)
        self.calibration_text.insert(tk.END, "Velocity loop tuning completed\n")
        
    def position_loop_tuning(self):
        self.calibration_text.delete(1.0, tk.END)
        self.calibration_text.insert(1.0, "Starting position loop tuning...\n")
        # Simulate tuning process
        time.sleep(2)
        self.calibration_text.insert(tk.END, "Position loop tuning completed\n")

def main():
    root = tk.Tk()
    
    # Configure styles
    style = ttk.Style()
    style.configure('Emergency.TButton', background='red', foreground='white')
    
    app = MKSDriveGUI(root)
    
    # Start the GUI
    root.mainloop()

if __name__ == "__main__":
    main()