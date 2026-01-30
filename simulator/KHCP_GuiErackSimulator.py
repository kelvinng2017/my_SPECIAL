#!/usr/bin/env python
# -*- coding: utf-8 -*-
import json
import traceback
#from typing import Counter
#import serial
import tkinter as tk
import tkinter.messagebox as tkMessageBox
from tkinter import *
import threading
import json
#import queue 
#import requests
import xml.etree.ElementTree as ET
import time
from time import sleep
import random
from tkinter import ttk
from tkinter.messagebox import showinfo
import socket
#from numpy import * 
#from functools import partial
import argparse
import sys

carbutton=[]
window=0
loading_state_handle=0
load_carrierid_handle=[]
load_lotid_handle=[]
slot_no_label_handle=[]        
slot_carrierid_label_handle=[]
slot_carrierid_label1_handle=[]
slot_title_value1_handle=[]
slot_title_value2_handle=[]
slot_title_value3_handle=[]
slot_title_value4_handle=[]
carcombobox=[]
slot_lotid_label_handle=[]
slot_lotid_value_handle=[]
slot_operation_label_handle=[]
slot_operation_value_handle=[]
vv={}
selected=None
carrierNO=None
carrierID_status_list=[]
slot_datasets=[]
action_flag=1
clear_flag=0
row=3
col=4

# Grating sensor state variables
grating_reset_state = 'NORMAL'  # NORMAL, RESETTING
grating_detection_state = 'DISABLED'  # ENABLED, DISABLED
grating_status_info = {
    'reset_state': 'NORMAL',
    'detection_state': 'DISABLED',
    'fault_count': 0,
    'last_detection': '',
    'zone_id': ''
}

# Light gate trigger simulation variables
light_gate_triggers = {}  # Zone-based trigger states
light_gate_states = {}  # Current light gate states per zone

slot_datasets=[{'carrierID':'', 'lotID':'', 'stage':'', 'order':'', 'machine':'', 'errorCode':'0000', 'led_status':'0000', 'status':'EMPTY', 'lastQueryTime': 0} for i in range(row*col)]

class mWarning(Exception):
    pass

class eRackSimulator(threading.Thread):
    def startup(self):
        global window
        global loading_state_handle
        global carrierID
        global c
            
        def close_window():
            #self.tcpsock.close()
            window.destroy()
            sys.exit()

    #取carrierID status&value======================================================
        def get_id(c):
            global carrierNO
            carrierNO=slot_title_value2_handle[c-1].get() 

            if slot_datasets[c-1]["status"] == 'EMPTY':
                   
                if carrierNO == "":
                    
                    slot_datasets[c-1]['status']='ERROR'
                    slot_datasets[c-1]['carrierID']="UNKF{}{}{}".format(self.name1,self.port_name[c-1],time.strftime("%Y%m%d%H%M%S"))
                    slot_title_value3_handle[c-1].config(text=slot_datasets[c-1]['carrierID'])
                else:
                    print("**********************:{}".format(len(slot_datasets)))
                    dupiclate_carrierID = False
                    # print("carrierNO:{}".format(carrierNO))
                    # for slot_datasets_index in slot_datasets:
                    #     print("slot_datasets_index['carrierID']:{}".format(slot_datasets_index['carrierID']))
                    #     if carrierNO == slot_datasets_index['carrierID']:
                    #         print(slot_datasets_index['carrierID'])
                    #         dupiclate_carrierID=True
                    #         break
                    if dupiclate_carrierID:
                        
                        slot_datasets[c-1]['carrierID']="UNKD{}{}".format(carrierNO,time.strftime("%Y%m%d%H%M%S"))
                        slot_title_value3_handle[c-1].config(text=slot_datasets[c-1]['carrierID'])
                        slot_datasets[c-1]['status']='ERROR'
                        slot_title_value2_handle[c-1].delete(0,END)
                    else:
                        slot_title_value3_handle[c-1].config(text=carrierNO)
                        slot_datasets[c-1]['carrierID']=carrierNO
                        slot_datasets[c-1]['status']='IDENTIFIED'
                        slot_title_value2_handle[c-1].delete(0,END)

                slot_carrierid_label_handle[c-1].config(text="unload")

            else:
                slot_datasets[c-1]['carrierID']=""
                slot_datasets[c-1]['status']='EMPTY'
                slot_title_value3_handle[c-1].config(text='EMPTY')
                slot_title_value2_handle[c-1].delete(0,END)

                slot_carrierid_label_handle[c-1].config(text=" load ")
         
  
        window=tk.Tk()
        window.geometry("100x50")
        window.title(self.name1)
        window.geometry("")
        window.config(bg='white')
        root=tk.Frame(window, bg='white')
        root.pack()

        f=tk.Frame(root, padx=8, pady=7, bg='LightBlue')
        #robot mmessage view
        f=tk.Frame(root, padx=8, pady=7, bg='LightBlue' )
        f.pack(side='bottom', fill='x')
        
        tk.Label(f, text="Link:", font=("Arial",15),  bg='LightBlue' ).pack(side='left')
        vv['robot_link_handle']=tk.Label(f, text=self.ip , fg='red', font=("Arial",15), bg='LightBlue' )
        vv['robot_link_handle'].pack(side='left')

        tk.Label(f, text="port:", font=("Arial",15),  bg='LightBlue' ).pack(side='left')
        vv['robot_port_handle']=tk.Label(f, text=self.port , fg='red', font=("Arial",15), bg='LightBlue' )
        vv['robot_port_handle'].pack(side='left')
        
        tk.Label(f, text=" Connection status:", font=("Arial",15),  bg='LightBlue' ).pack(side='left')
        vv['Connection_status1']=tk.Label(f, text="offline", fg='red', font=("Arial",15), bg='LightBlue' )
        vv['Connection_status1'].pack(side='left')

        button=tk.Button(f, text='Exit', font=("Arial",15), bg='LightBlue', command= close_window)
        button.pack(side='right')
 
        mf=tk.Frame(root, bg='LightYellow')
        mf.pack(side='left')
        for i in range(row):
            for j in range(col):
                n=i*col+j+1
                carrierID=None
                m=tk.Frame(mf, padx=3, pady=3, borderwidth=2, relief='groove')
                m.grid(row=i,column=j)
                f=tk.Frame(m)
                f.pack(side='left')        
    #CarrierID
                CarrierID=tk.Label(f, text="1-"+str(n), font=("Arial", 14), width=10, height=1, relief='groove', bg='LightYellow')
                CarrierID.pack(anchor='w')   

    #CarrierID input
                carrierID=tk.Entry(f, font=("Arial",14), width=10, bg='LightGray')#手動輸入貨號
                carrierID.pack()
                slot_title_value2_handle.append(carrierID)
                slot_title_value2_handle[n-1].pack()
                f=tk.Frame(m)
                f.pack(side='left')
    #status
                status=tk.Label(f, font=("Arial",14), width=10, bg='LightGray')
                status.pack()
                slot_title_value3_handle.append(status)
                slot_title_value3_handle[n-1].config(text="EMPTY")
                slot_title_value3_handle[n-1].pack()
                if args.s[0]:
                    if slot_datasets[n-1]["carrierID"] != '':
                        slot_title_value3_handle[n-1].config(text=slot_datasets[n-1]["carrierID"])
                    else:
                        slot_title_value3_handle[n-1].config(text="EMPTY")      
    #CarrierID button-----------------------------------------------------------------------------------------------------------------------------------------------------------
                carrierID_state=tk.Button(f, text="load" , font=("Arial",13), width=8, height=1, relief='groove', bg='LightYellow', command= lambda m=n: get_id(m))
                carrierID_state.pack()
                slot_carrierid_label_handle.append(carrierID_state)
                slot_carrierid_label_handle[n-1].pack()
                if args.s[0]:
                    if slot_datasets[n-1]["carrierID"] != '':
                        slot_carrierid_label_handle[n-1].config(text="unload")
                    else:
                        slot_carrierid_label_handle[n-1].config(text="load")
                f=tk.Frame(m)
                f.pack(side='left')
    
        # Light Gate Control Panel
        self.add_light_gate_controls(root)
    #-------------------------------------------------------------------------------------------------------------------------------------------------------------------------  
    
    def handle_incoming_message(self, doc):
        """Handle incoming messages from KHCPMirleMCSErackAapter"""
        global grating_reset_state, grating_detection_state, grating_status_info
        
        try:
            message_type = doc.get('head', {}).get('typeName', '')
            
            
            if message_type == 'gratingcmd':
                # Handle GRATINGCMD messages
                data = doc.get('data', {})
                cpname1 = data.get('cpname1', '')
                cpval1 = data.get('cpval1', '')
                zoneid = data.get('zoneid', '')
                
                print("Received GRATINGCMD: {} {} for zone {}".format(cpname1, cpval1, zoneid))
                
                # Process the grating command
                success = self.process_gratingcmd(cpname1, cpval1, zoneid)
                
                if success:
                    print("GRATINGCMD {} executed successfully".format(cpname1))
                else:
                    print("GRATINGCMD {} execution failed".format(cpname1))
                    
            elif message_type == 'terminal_display':
                # Handle terminal display messages
                data = doc.get('data', {})
                message = data.get('message', '')
                zoneid = data.get('zoneid', '')
                
                print("Received terminal display for zone {}: {}".format(zoneid, message))
                
                # Display message in GUI
                self.display_terminal_message(message, zoneid)
            elif message_type == 'install_error':
                data = doc.get('data', {})
                prot_id=data.get('port_idx', '')
                scan_request=data.get('scan_request', False)
                unknown_carrierID=data.get('unknown_carrierID', '')
                print("prot_id:{} need change {}".format(prot_id,unknown_carrierID))
                self.handle_install_error(prot_id,unknown_carrierID,scan_request)
                    
            elif message_type == 'connection':
                # Handle connection messages
                connection_status = doc.get('data', {}).get('connection', False)
                if connection_status:
                    print("Connection established with eRack adapter")
                else:
                    print("Connection closed with eRack adapter")
                    
            else:
                # Handle direct command messages and legacy message formats
                
                
                if doc['res'] == 'found':
                    print(doc['datasets'])
                    for info in doc['datasets']:
                        slot_datasets[info['index']]['lotID'] = info['lotID']
                        slot_datasets[info['index']]['stage'] = info['stage']
                elif doc['res'] == 'scan':
                    print("*******************************************************")
                    print("do scan:{}".format(doc))
                        
        except Exception as e:
            print("Error handling message: {}".format(e))
            traceback.print_exc()

    
    def handle_install_error(self, port_id, unknown_carrierID, scan_request=False):
        """
        Handle install_error command from RCMD INSTALL_CLEAR
        Support two modes: normal mode and scan request mode
        
        Args:
            port_id (int): Port index to process install_error command
            unknown_carrierID (str): CarrierID for unknown carrier, empty for complete clear
            scan_request (bool): Whether this is a scan request (enables two-phase update)
        """
        global slot_datasets
        
        # Constants for consistent values
        DEFAULT_ERROR_CODE = '0000'
        DEFAULT_LED_STATUS = '0000'
        DEFAULT_QUERY_TIME = 0
        BUTTON_LOAD_TEXT = "load"
        
        try:
            port_idx = port_id
            
            print("Received install_error command for port: {} (scan_request: {})".format(
                port_idx + 1, scan_request))
            
            if not (0 <= port_idx < len(slot_datasets)):
                print("Invalid port index for install_error: {}".format(port_idx))
                return
                
            print("Processing install_error for port: {}".format(port_idx + 1))
            print("slot_datasets before clear: {}".format(slot_datasets[port_idx]))
            
            if scan_request and unknown_carrierID != "":
                # Scan request mode: two-phase update
                print("Using scan request mode for port: {}".format(port_idx + 1))
                self._handle_scan_request_mode(port_idx, unknown_carrierID, DEFAULT_ERROR_CODE, 
                                             DEFAULT_LED_STATUS, DEFAULT_QUERY_TIME, "unload")
            else:
                # Normal mode: direct update (preserve original logic)
                print("Using normal mode for port: {}".format(port_idx + 1))
                if unknown_carrierID != "":
                    if unknown_carrierID.startswith(('UNKF', 'UNKD', 'UNKS', 'UNKE','UN')):
                        # 有承運商ID的情況
                        has_unknown_carrier = True
                        carrier_id = unknown_carrierID
                        status = 'IDENTIFIED'
                        BUTTON_LOAD_TEXT = 'unload'
                        print(f"發現承運商ID: {carrier_id}, 狀態: {status}")
                    else:
                        # 沒有承運商ID的情況
                        has_unknown_carrier = False
                        carrier_id = ''
                        status = 'EMPTY'
                        BUTTON_LOAD_TEXT = 'load'
                        print(f"未發現承運商ID, 狀態: {status}")
                else:
                    # 沒有承運商ID的情況
                    has_unknown_carrier = False
                    carrier_id = ''
                    status = 'EMPTY'
                    BUTTON_LOAD_TEXT = 'load'
                    print(f"未發現承運商ID, 狀態: {status}")
                
                # Create new slot dataset
                slot_datasets[port_idx] = self._create_slot_dataset(
                    carrier_id, status, DEFAULT_ERROR_CODE, DEFAULT_LED_STATUS, DEFAULT_QUERY_TIME
                )
                
                print("slot_datasets after clear: {}".format(slot_datasets[port_idx]))
                
                # Update GUI components
                self._update_gui_components(port_idx, carrier_id, BUTTON_LOAD_TEXT)
                
                print("Port {} cleared to {} status successfully".format(port_idx + 1, status))
                
        except Exception as e:
            print("Error handling install_error: {}".format(e))
            import traceback
            traceback.print_exc()

    def _create_slot_dataset(self, carrier_id, status, error_code, led_status, query_time):
        """
        Create a standardized slot dataset structure
        
        Args:
            carrier_id (str): Carrier ID
            status (str): Slot status
            error_code (str): Error code
            led_status (str): LED status
            query_time (int): Last query time
            
        Returns:
            dict: Slot dataset dictionary
        """
        return {
            'carrierID': carrier_id,
            'lotID': '',
            'stage': '',
            'order': '',
            'machine': '',
            'errorCode': error_code,
            'led_status': led_status,
            'status': status,
            'lastQueryTime': query_time
        }
    
    def _update_gui_components(self, port_idx, carrier_id, button_text):
        """
        Update GUI components for the specified port
        
        Args:
            port_idx (int): Port index
            carrier_id (str): Carrier ID to display, empty string for EMPTY status
            button_text (str): Button text to set
        """
        import tkinter as tk
        
        # Determine display text based on carrier_id
        display_text = "EMPTY" if carrier_id == "" else carrier_id
        
        # Update status label
        if port_idx < len(slot_title_value3_handle):
            slot_title_value3_handle[port_idx].config(text=display_text)
            print("Updated port {} status label to: {}".format(port_idx + 1, display_text))
        
        # Clear input field safely
        if port_idx < len(slot_title_value2_handle):
            try:
                slot_title_value2_handle[port_idx].delete(0, tk.END)
                print("Cleared port {} input field".format(port_idx + 1))
            except tk.TclError as e:
                print("Error clearing input field for port {}: {}".format(port_idx + 1, e))
        
        # Update button state
        if port_idx < len(slot_carrierid_label_handle):
            slot_carrierid_label_handle[port_idx].config(text=button_text)
            print("Updated port {} button to {} state".format(port_idx + 1, button_text))

    def _handle_scan_request_mode(self, port_idx, unknown_carrierID, error_code, led_status, query_time, button_text):
        """
        Handle scan request mode with two-phase update:
        Phase 1: Set to EMPTY status immediately
        Phase 2: Set to IDENTIFIED status after 5 seconds (non-blocking)
        
        Args:
            port_idx (int): Port index
            unknown_carrierID (str): CarrierID for final IDENTIFIED state
            error_code (str): Error code for slot dataset
            led_status (str): LED status for slot dataset
            query_time (int): Query time for slot dataset
            button_text (str): Button text to set
        """
        print("Starting scan request mode for port: {}".format(port_idx + 1))
        
        # Phase 1: Set to EMPTY immediately
        # print("Phase 1: Setting port {} to EMPTY status".format(port_idx + 1))
        # self._set_port_status_immediate(port_idx, '', 'EMPTY', error_code, led_status, query_time, button_text)
        
        # Phase 2: Schedule IDENTIFIED status after 5 seconds (non-blocking)
        
        four_digit = random.randint(1000, 9999)
        random_carridID = "F{}".format(four_digit)
        change_carrierID=random.choice([random_carridID , unknown_carrierID])
        print("Phase 2: Scheduling delayed update for port {} in 5 seconds".format(port_idx + 1))
        self._schedule_delayed_update(port_idx, change_carrierID, 'IDENTIFIED', 
                                    error_code, led_status, query_time, button_text, 0.0)
        
        print("Scan request mode setup completed for port: {}".format(port_idx + 1))

    def _set_port_status_immediate(self, port_idx, carrier_id, status, error_code, led_status, query_time, button_text):
        """
        Set port status immediately
        
        Args:
            port_idx (int): Port index
            carrier_id (str): Carrier ID
            status (str): Slot status
            error_code (str): Error code
            led_status (str): LED status
            query_time (int): Query time
            button_text (str): Button text
        """
        global slot_datasets
        
        slot_datasets[port_idx] = self._create_slot_dataset(
            carrier_id, status, error_code, led_status, query_time
        )
        
        self._update_gui_components(port_idx, carrier_id, button_text)
        
        print("Port {} set to {} status immediately (carrierID: '{}')".format(
            port_idx + 1, status, carrier_id))
        print("slot_datasets updated: {}".format(slot_datasets[port_idx]))

    def _schedule_delayed_update(self, port_idx, carrier_id, status, error_code, led_status, 
                               query_time, button_text, delay_seconds):
        """
        Schedule delayed status update using threading.Timer (non-blocking)
        
        Args:
            port_idx (int): Port index
            carrier_id (str): Carrier ID for delayed update
            status (str): Status for delayed update
            error_code (str): Error code
            led_status (str): LED status
            query_time (int): Query time
            button_text (str): Button text
            delay_seconds (float): Delay time in seconds
        """
        import threading
        
        def delayed_update():
            """Internal function to execute delayed update"""
            global slot_datasets
            
            try:
                print("Executing delayed update for port: {} (carrierID: '{}', status: '{}')".format(
                    port_idx + 1, carrier_id, status))
                
                slot_datasets[port_idx] = self._create_slot_dataset(
                    carrier_id, status, error_code, led_status, query_time
                )
                
                self._update_gui_components(port_idx, carrier_id, button_text)
                
                print("Port {} delayed update to {} status completed (carrierID: '{}')".format(
                    port_idx + 1, status, carrier_id))
                print("slot_datasets after delayed update: {}".format(slot_datasets[port_idx]))
                
            except Exception as e:
                print("Error in delayed update for port {}: {}".format(port_idx + 1, e))
                import traceback
                traceback.print_exc()
        
        # Create and start the timer (daemon thread for automatic cleanup)
        timer = threading.Timer(delay_seconds, delayed_update)
        timer.daemon = True
        timer.start()
        
        print("Scheduled delayed update for port {} in {} seconds (carrierID: '{}' → '{}')".format(
            port_idx + 1, delay_seconds, slot_datasets[port_idx].get('carrierID', ''), carrier_id))

    def send_error_status_message(self, port_idx):
        """
        Send ERROR status message in the required format
        
        Args:
            port_idx (int): Port index (0-based)
        """
        try:
            # Create the error port data
            error_port_data = {
                'status': 'ERROR',
                'carrierID': '',
                'lotID': '',
                'order': '',
                'stage': ''
            }
            
            # Print the required format message
            print("ERACK==>TSC,idx:{},port:{}".format(port_idx, error_port_data))
            
            # Also send via socket if connection exists
            if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                try:
                    # Send immediate status update for this specific port
                    query_payload = [error_port_data]  # Send only the error port data
                    
                    message_data = json.dumps(query_payload).encode('utf-8')
                    self.clientsock.send(bytearray(message_data))
                    
                    print("ERROR status message sent via socket for port: {}".format(port_idx + 1))
                    
                except Exception as e:
                    print("Error sending ERROR status via socket: {}".format(e))
            else:
                print("No socket connection for ERROR status update")
                
        except Exception as e:
            print("Error in send_error_status_message: {}".format(e))
            traceback.print_exc()

    def display_terminal_message(self, message, zoneid):
        """Display terminal message in the GUI
        
        Args:
            message (str): Terminal display message
            zoneid (str): Zone identifier
        """
        try:
            import tkinter.messagebox as messagebox
            
            # Show message in a popup dialog
            title = "Terminal Display - Zone {}".format(zoneid)
            messagebox.showinfo(title, message)
            
            # Also print to console for logging
            print("Terminal Display shown for zone {}: {}".format(zoneid, message))
            
        except Exception as e:
            print("Error displaying terminal message: {}".format(e))
            # Fallback to console output if GUI fails
            print("TERMINAL DISPLAY [Zone {}]: {}".format(zoneid, message))
    
    def process_gratingcmd(self, cpname1, cpval1, zoneid):
        print("=============================================")
        """Process GRATINGCMD operations"""
        global grating_reset_state, grating_detection_state, grating_status_info
        
        try:
            current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
            grating_status_info['zone_id'] = zoneid
            
            if cpname1 == 'GRATINGREST':
                if cpval1 == '0':  # Execute reset
                    grating_reset_state = 'RESETTING'
                    grating_status_info['reset_state'] = 'RESETTING'
                    print("Grating sensor reset started for zone {}".format(zoneid))

                    # Execute light gate reset immediately
                    self.execute_light_gate_reset(zoneid)

                    # Simulate reset completion after short delay
                    def reset_complete():
                        global grating_reset_state, grating_status_info
                        sleep(2)  # Simulate reset time
                        grating_reset_state = 'NORMAL'
                        grating_status_info['reset_state'] = 'NORMAL'
                        print("Grating sensor reset completed for zone {}".format(zoneid))

                    reset_thread = threading.Thread(target=reset_complete)
                    reset_thread.daemon = True
                    reset_thread.start()
                    
                elif cpval1 == '1':  # Stop reset
                    grating_reset_state = 'NORMAL'
                    grating_status_info['reset_state'] = 'NORMAL'
                    print("Grating sensor reset stopped for zone {}".format(zoneid))
                
                return True
                
            elif cpname1 == 'GRATINGPASS':
                if cpval1 == '1':  # Enable detection
                    grating_detection_state = 'ENABLED'
                    grating_status_info['detection_state'] = 'ENABLED'
                    print("Grating sensor detection enabled for zone {}".format(zoneid))
                elif cpval1 == '0':  # Disable detection
                    grating_detection_state = 'DISABLED'
                    grating_status_info['detection_state'] = 'DISABLED'
                    print("Grating sensor detection disabled for zone {}".format(zoneid))

                # Update button state to match command
                self.update_grating_button_state(zoneid)

                return True
                
            elif cpname1 == 'GRATINSTS':
                # Query status - update status info
                grating_status_info['reset_state'] = grating_reset_state
                grating_status_info['detection_state'] = grating_detection_state
                grating_status_info['last_detection'] = current_time
                
                print("Grating sensor status query for zone {}: Reset={}, Detection={}".format(
                    zoneid, grating_reset_state, grating_detection_state))
                
                # Send light gate status event for GRAINSTS query
                current_light_gate_state = light_gate_states.get(zoneid, 1)  # Default to Not Trigger
                # self.send_light_gate_status_event(zoneid, current_light_gate_state, 'status_query')
                
                return True
                
            else:
                print("Unknown GRATINGCMD: {}".format(cpname1))
                return False
                
        except Exception as e:
            print("Error processing GRATINGCMD: {}".format(e))
            traceback.print_exc()
            return False
    
    def get_grating_status(self):
        """Get current grating sensor status"""
        return {
            'reset_state': grating_reset_state,
            'detection_state': grating_detection_state,
            'status_info': grating_status_info.copy()
        }

    
    def get_simple_grating_status(self):
        """Get simple grating status: opened, trigger, or closed"""
        global grating_detection_state, light_gate_states

        try:
            # Get current zone_id
            current_zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))

            # Get current light gate state for the zone
            current_light_gate_state = light_gate_states.get(current_zone_id, 1)  # Default to Not Trigger

            # Determine simple status based on light gate state and detection state
            if current_light_gate_state == 0:
                # Light gate is triggered
                return 'trigger'
            elif grating_detection_state == 'ENABLED':
                # Detection enabled but not triggered - gate is open
                return 'opened'
            else:
                # Detection disabled - gate is closed
                return 'closed'

        except Exception as e:
            print("Error getting simple grating status: {}".format(e))
            # Return default status if error occurs
            return 'closed'
    
    def simulate_light_gate_trigger(self, zoneid, trigger_state):
        """
        Simulate light gate trigger event
        
        Args:
            zoneid (str): Target zone identifier
            trigger_state (int): 0=Trigger, 1=Not Trigger
        """
        global light_gate_triggers, light_gate_states
        
        try:
            # Update internal state
            light_gate_triggers[zoneid] = trigger_state
            light_gate_states[zoneid] = trigger_state
            
            print("Light gate simulation: Zone={}, State={}".format(
                zoneid, "Trigger" if trigger_state == 0 else "Not Trigger"))
            
            # Create event message
            event_data = [
                {
                    "service": "event",
                    "typeName": "lightgate_state_changed",
                    "zoneid": zoneid,
                    "light_gate_state": trigger_state,
                    "event_type": "detection",
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                }
            ]
            
            # Send via socket if connected - use KHCPMirleMCSErackAapter format
            if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                try:
                    # Format message for KHCPMirleMCSErackAapter (with [] brackets)
                    message = json.dumps(event_data)
                    
                    print("Light gate event sent: Zone={}, State={}".format(
                        zoneid, "Trigger" if trigger_state == 0 else "Not Trigger"))
                except Exception as e:
                    print("Error sending light gate event: {}".format(e))
                    # Reset client socket on send error
                    self.clientsock = None
            else:
                print("No socket connection for light gate event")
                
        except Exception as e:
            print("Error in light gate simulation: {}".format(e))
            traceback.print_exc()
    
    def trigger_light_gate_manually(self, zoneid=None):
        """Manual light gate trigger for testing"""
        if zoneid is None:
            zoneid = getattr(self, 'zone_id', 'DEFAULT_ZONE')
            
        # Toggle trigger state
        current_state = light_gate_states.get(zoneid, 1)
        new_state = 0 if current_state == 1 else 1
        
        self.simulate_light_gate_trigger(zoneid, new_state)
        
        return new_state
    
    
    
    def get_light_gate_state(self, zoneid):
        """Get current light gate state for specified zone"""
        return light_gate_states.get(zoneid, 1)  # Default to Not Trigger
    
    def send_light_gate_status_event(self, zoneid, light_gate_state, event_type):
        """
        Send light gate status event specifically for GRAINSTS queries
        
        Args:
            zoneid (str): Target zone identifier
            light_gate_state (int): 0=Trigger, 1=Not Trigger
            event_type (str): Type of event (status_query, reset_complete, etc.)
        """
        try:
            # Create event message for status query
            
            event_data=[
                {
                    "service": "event",
                    "typeName": "lightgate_state_changed",
                    "zoneid": zoneid,
                    "light_gate_state": light_gate_state,
                    "event_type": event_type,
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                }
            ]

            
            
            # Send via socket if connected - use KHCPMirleMCSErackAapter format
            if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                try:
                    # Format message for KHCPMirleMCSErackAapter (with [] brackets)
                    message = json.dumps(event_data)
                    
                    print("Light gate status event sent: Zone={}, State={}, Type={}".format(
                        zoneid, "Trigger" if light_gate_state == 0 else "Not Trigger", event_type))
                except Exception as e:
                    print("Error sending light gate status event: {}".format(e))
                    # Reset client socket on send error
                    self.clientsock = None
            else:
                print("No socket connection for light gate status event")
                
        except Exception as e:
            print("Error in light gate status event: {}".format(e))
    
    def add_light_gate_controls(self, parent):
        """Add light gate simulation controls to GUI"""
        global grating_detection_state
        
        try:
            # Light gate control frame
            light_gate_frame = tk.Frame(parent, padx=10, pady=5, bg='LightGreen', relief='ridge', bd=2)
            light_gate_frame.pack(side='bottom', fill='x', pady=5)
            
            # Title
            title_label = tk.Label(light_gate_frame, text="Light Gate Controls", 
                                font=("Arial", 12, "bold"), bg='LightGreen')
            title_label.pack(pady=2)
            
            # Control buttons frame
            button_frame = tk.Frame(light_gate_frame, bg='LightGreen')
            button_frame.pack(pady=3)
            
            # Manual trigger button
            self.trigger_button = tk.Button(
                button_frame, 
                text="Trigger Light Gate", 
                font=("Arial", 10), 
                width=15, 
                height=1,
                bg='Yellow',
                command=self.manual_trigger_callback
            )
            self.trigger_button.pack(side='left', padx=5)
            
            
            # Light gate detection toggle button
            initial_state = grating_detection_state == 'ENABLED'
            button_text = "Gate OPEN" if initial_state else "Gate CLOSED"
            button_color = 'Green' if initial_state else 'Red'
            
            self.grating_toggle_button = tk.Button(
                button_frame,
                text=button_text,
                font=("Arial", 10),
                width=12,
                height=1,
                bg=button_color,
                fg='White',
                command=self.toggle_grating_detection_callback
            )
            self.grating_toggle_button.pack(side='left', padx=5)

            # Light gate reset button
            self.reset_gate_button = tk.Button(
                button_frame,
                text="Reset Gate",
                font=("Arial", 10),
                width=12,
                height=1,
                bg='Orange',
                fg='White',
                command=self.reset_light_gate_callback
            )
            self.reset_gate_button.pack(side='left', padx=5)

            # Status display
            status_frame = tk.Frame(light_gate_frame, bg='LightGreen')
            status_frame.pack(pady=3)
            
            tk.Label(status_frame, text="Status:", font=("Arial", 10), bg='LightGreen').pack(side='left')
            
            self.status_label = tk.Label(status_frame, text="Not Trigger", 
                                    font=("Arial", 10, "bold"), 
                                    bg='LightGreen', fg='Red')
            self.status_label.pack(side='left', padx=5)
            
            # Zone info
            zone_info = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            tk.Label(status_frame, text="Zone: {}".format(zone_info), 
                font=("Arial", 9), bg='LightGreen').pack(side='right', padx=5)
            
            print("Light gate controls added to GUI with toggle button")
            
        except Exception as e:
            print("Error adding light gate controls: {}".format(e))
            traceback.print_exc()
    
    def manual_trigger_callback(self):
        """Callback for manual trigger button"""
        try:
            zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            new_state = self.trigger_light_gate_manually(zone_id)
            
            # Update status display
            if hasattr(self, 'status_label'):
                state_text = "Trigger" if new_state == 0 else "Not Trigger"
                color = "Green" if new_state == 0 else "Red"
                self.status_label.config(text=state_text, fg=color)
                
            # Update button text
            if hasattr(self, 'trigger_button'):
                next_action = "Release Gate" if new_state == 0 else "Trigger Gate"
                self.trigger_button.config(text=next_action)
                
        except Exception as e:
            print("Error in manual trigger callback: {}".format(e))
            traceback.print_exc()
    

    def toggle_grating_detection_callback(self):
        """Callback for grating detection toggle button"""
        global grating_detection_state
        
        try:
            # Toggle the grating detection state
            if grating_detection_state == 'ENABLED':
                grating_detection_state = 'DISABLED'
                button_text = "Gate CLOSED"
                button_color = 'Red'
                print("Light gate detection disabled")
            else:
                grating_detection_state = 'ENABLED'
                button_text = "Gate OPEN"
                button_color = 'Green'
                print("Light gate detection enabled")
            
            # Update button appearance
            if hasattr(self, 'grating_toggle_button'):
                self.grating_toggle_button.config(
                    text=button_text,
                    bg=button_color
                )
                
            # Update global grating status info
            grating_status_info['detection_state'] = grating_detection_state
            
            # Get zone information for event notification
            zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            
            # Send state change event via socket if connected
            if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                try:
                    event_data = [{
                        "service": "event",
                        "typeName": "grating_detection_state_changed",
                        "zoneid": zone_id,
                        "detection_state": grating_detection_state,
                        "event_type": "manual_toggle",
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                    }]
                    
                    message = json.dumps(event_data)
                   
                    print("Grating detection state change event sent: Zone={}, State={}".format(
                        zone_id, grating_detection_state))
                except Exception as e:
                    print("Error sending grating detection state event: {}".format(e))
            
            print("Grating detection state toggled to: {} for zone {}".format(
                grating_detection_state, zone_id))
                
        except Exception as e:
            print("Error in grating detection toggle callback: {}".format(e))
            traceback.print_exc()

    def reset_light_gate_callback(self):
        """Reset light gate to proper state based on detection setting"""
        global grating_detection_state, light_gate_states
        
        try:
            # Get zone information
            zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            
            # Get current status
            current_status = self.get_simple_grating_status()
            
            print("Reset light gate requested for zone: {}".format(zone_id))
            print("Current status before reset: {}".format(current_status))
            
            # Only reset if currently in triggered state
            if current_status == 'trigger':
                # Reset light gate physical state to Not Trigger
                light_gate_states[zone_id] = 1
                
                # Determine final status based on detection state
                if grating_detection_state == 'ENABLED':
                    final_status = 'opened'
                    print("Light gate reset to opened state (detection enabled)")
                else:
                    final_status = 'closed'
                    print("Light gate reset to closed state (detection disabled)")
                
                # Update status display
                if hasattr(self, 'status_label'):
                    self.status_label.config(text="Not Trigger", fg='Red')
                
                # Update trigger button text
                if hasattr(self, 'trigger_button'):
                    self.trigger_button.config(text="Trigger Light Gate")
                
                # Send reset event via socket if connected
                if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                    try:
                        event_data = [{
                            "service": "event",
                            "typeName": "lightgate_reset_completed",
                            "zoneid": zone_id,
                            "light_gate_state": 1,
                            "final_status": final_status,
                            "event_type": "manual_reset",
                            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                        }]
                        
                        message = json.dumps(event_data)
                        # self.clientsock.send(bytearray(message, encoding='utf-8'))
                        print("Light gate reset event sent: Zone={}, Final Status={}".format(
                            zone_id, final_status))
                    except Exception as e:
                        print("Error sending light gate reset event: {}".format(e))
                
                print("Light gate successfully reset for zone: {} to status: {}".format(
                    zone_id, final_status))
                
            else:
                print("No reset needed - light gate is not in triggered state (current: {})".format(
                    current_status))
                
        except Exception as e:
            print("Error in light gate reset callback: {}".format(e))
            traceback.print_exc()

    def execute_light_gate_reset(self, zoneid):
        """Execute light gate reset for specific zone (called from GRATINGREST command)"""
        global grating_detection_state, light_gate_states
        
        try:
            print("Executing light gate reset for zone: {} (GRATINGREST command)".format(zoneid))
            
            # Get current status for this zone
            current_zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            current_light_gate_state = light_gate_states.get(zoneid, 1)
            
            # Determine current status
            if current_light_gate_state == 0:
                current_status = 'trigger'
            elif grating_detection_state == 'ENABLED':
                current_status = 'opened'
            else:
                current_status = 'closed'
            
            print("Current status before reset: {} for zone: {}".format(current_status, zoneid))
            
            # Reset light gate physical state to Not Trigger
            light_gate_states[zoneid] = 1
            
            # Determine final status based on detection state
            if grating_detection_state == 'ENABLED':
                final_status = 'opened'
                print("Light gate reset to opened state (detection enabled) for zone: {}".format(zoneid))
            else:
                final_status = 'closed'
                print("Light gate reset to closed state (detection disabled) for zone: {}".format(zoneid))
            
            # Update GUI only if this is the current zone
            if zoneid == current_zone_id:
                # Update status display
                if hasattr(self, 'status_label'):
                    self.status_label.config(text="Not Trigger", fg='Red')
                
                # Update trigger button text
                if hasattr(self, 'trigger_button'):
                    self.trigger_button.config(text="Trigger Light Gate")
            
            # Send reset event via socket if connected
            if hasattr(self, 'clientsock') and self.clientsock and self.clientsock != 0:
                try:
                    event_data = [{
                        "service": "event",
                        "typeName": "lightgate_reset_completed",
                        "zoneid": zoneid,
                        "light_gate_state": 1,
                        "final_status": final_status,
                        "event_type": "gratingrest_command",
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                    }]
                    
                    message = json.dumps(event_data)
                    self.clientsock.send(bytearray(message, encoding='utf-8'))
                    print("Light gate reset event sent: Zone={}, Final Status={} (GRATINGREST)".format(
                        zoneid, final_status))
                except Exception as e:
                    print("Error sending light gate reset event: {}".format(e))
            
            print("Light gate successfully reset for zone: {} to status: {} (GRATINGREST command)".format(
                zoneid, final_status))
                
        except Exception as e:
            print("Error in light gate reset execution: {}".format(e))
            traceback.print_exc()

    def update_grating_button_state(self, zoneid):
        """Update grating detection button state for specific zone (called from GRATINGPASS command)"""
        global grating_detection_state
        
        try:
            # Get current zone_id
            current_zone_id = getattr(self, 'zone_id', getattr(self, 'name1', 'DEFAULT_ZONE'))
            
            print("Updating grating button state for zone: {} (GRATINGPASS command)".format(zoneid))
            print("Current detection state: {}".format(grating_detection_state))
            
            # Only update GUI if this is the current zone
            if zoneid == current_zone_id:
                # Determine button appearance based on grating_detection_state
                if grating_detection_state == 'ENABLED':
                    button_text = "Gate OPEN"
                    button_color = 'Green'
                    print("Button updated to OPEN state (green)")
                else:
                    button_text = "Gate CLOSED"
                    button_color = 'Red'
                    print("Button updated to CLOSED state (red)")
                
                # Update button appearance
                if hasattr(self, 'grating_toggle_button'):
                    self.grating_toggle_button.config(
                        text=button_text,
                        bg=button_color
                    )
                    print("Grating toggle button successfully updated for zone: {}".format(zoneid))
                else:
                    print("Grating toggle button not found - GUI may not be initialized")
            else:
                print("Zone {} is not current display zone ({}), GUI not updated".format(
                    zoneid, current_zone_id))
                
        except Exception as e:
            print("Error updating grating button state: {}".format(e))
            traceback.print_exc()
    
    def runloop(self):        
        window.mainloop()

    def __init__(self, ip, port, name1, slot_datasets):
        global row, col
        self.ip=ip
        self.port=port
        self.name1=name1
        self.row=row
        self.col=col
        
        # Generate port_name mapping dynamically based on row and col
        self.port_name={}
        for i in range(self.row * self.col):
            row_num=i // self.col + 1
            col_num=i % self.col + 1
            self.port_name[i]="-{}-{}".format(row_num, col_num)
        self.clientsock = None  # Initialize client socket instance variable
        threading.Thread.__init__(self)
    
    def run(self):
        global selected
        self.clientsock=0
        self.tcpsock=0

        print('start remote thread')
        self.tcpsock=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcpsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcpsock.bind(('', self.port))
        self.tcpsock.listen(10)
        remote_status='off'

        while True:
          try:
            sleep(1)
            if remote_status == 'off':               
                print('Accepting')#
                (self.clientsock, (self.ip, self.port))=self.tcpsock.accept() #blocking
                remote_status='on'
                vv['Connection_status1'].configure(text='online')
                print('Connection established with client: {}:{}'.format(self.ip, self.port))

            else:
                # Check if there's incoming data without blocking
                self.clientsock.settimeout(1)  # Short timeout for non-blocking check
                try:
                    raw_data = self.clientsock.recv(2048).decode('utf-8')
                    if raw_data:
                        # Process incoming messages from KHCPMirleMCSErackAapter
                        for line in raw_data.strip().split('\n'):
                            if line.strip():
                                try:
                                    doc = json.loads(line)
                                    self.handle_incoming_message(doc)
                                except json.JSONDecodeError as e:
                                    print("JSON decode error: {}".format(e))
                                except Exception as e:
                                    print("Error processing message: {}".format(e))
                    else:
                        # Empty data indicates client disconnected
                        print("Client disconnected - empty data received")
                        raise ConnectionResetError("Client disconnected")
                        
                except socket.timeout:
                    # No data received, continue with normal operation
                    pass
                except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as e:
                    print("Connection error detected: {}".format(e))
                    raise e  # Re-raise to trigger reconnection logic
                except Exception as e:
                    print("Unexpected socket error during receive: {}".format(e))
                    raise e
                
                # Send periodic status update
                query_payload=[]
                for slot_idx in range(row*col):
                    query_payload.append({'status':slot_datasets[slot_idx]['status'],
                                          'carrierID':slot_datasets[slot_idx]['carrierID'],
                                          'lotID':slot_datasets[slot_idx]['lotID'],
                                          'order':slot_datasets[slot_idx]['order'],
                                          'stage':slot_datasets[slot_idx]['stage']})

                # Get simple grating status and append to payload
                grating_status = self.get_simple_grating_status()
                print("-----------------------------------------------------------")
                print(grating_status)
                print("-----------------------------------------------------------")
                query_payload.append({'GRATING_STATUS': grating_status})
                
                # Only send status update if connection is still active
                try:
                    self.clientsock.settimeout(5)
                    # Format status update message to match expected format
                    message_data = json.dumps(query_payload).encode('utf-8')
                    self.clientsock.send(bytearray(message_data))
                    
                except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as e:
                    print("Connection error during send: {}".format(e))
                    raise e  # Re-raise to trigger reconnection logic
                except socket.timeout as e:
                    print("Socket timeout during send: {}".format(e))
                    raise e
                except Exception as e:
                    print("Unexpected error sending status update: {}".format(e))
                    raise e
                    
            #tcpsock.close()
#---------------------------------------------------------------------------------------------------
          except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError) as e:
            print("Network connection error: {} - attempting reconnection".format(e))
            remote_status='off'
            vv['Connection_status1'].configure(text='offline')
            
            # Properly close and reset client socket
            if self.clientsock and self.clientsock != 0:
                try:
                    self.clientsock.close()
                except:
                    pass  # Ignore errors during close
                self.clientsock = 0
            
            print("Connection reset - waiting for new client connection")
            sleep(2)  # Brief delay before accepting new connections
            
          except Exception as e:
            print("Unexpected error in simulator: {}".format(e))
            traceback.print_exc()  
            remote_status='off'
            vv['Connection_status1'].configure(text='offline')
            
            # Properly close and reset client socket
            if self.clientsock and self.clientsock != 0:
                try:
                    self.clientsock.close()
                except:
                    pass  # Ignore errors during close
                self.clientsock = 0
            
            sleep(1)
    
if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument('port', metavar='PORT', type=int, nargs=1, help='eRack Port')
    parser.add_argument('name1', metavar='Robot', type=str, nargs=1, help='eRack name')
    parser.add_argument('-s', '-slot', metavar='FILENAME', type=argparse.FileType('r'), nargs=1, help='slot data setting file', default=[None])
    parser.add_argument('-r', '-row', metavar='Row', type=int, nargs=1, help='eRack row number', default=[3], dest="row")
    parser.add_argument('-c', '-col', metavar='Col', type=int, nargs=1, help='eRack column number', default=[4], dest="col")

    if len(sys.argv) == 1:
        print('Please enter port number and Erack name')
        sys.exit(1)

    args=parser.parse_args()
    row=args.row[0]
    col=args.col[0]

    if args.s[0]:
        slot_datasets=json.load(args.s[0])
    else:
        slot_datasets=[{'carrierID':'', 'lotID':'', 'stage':'', 'order':'', 'machine':'', 'errorCode':'0000', 'led_status':'0000', 'status':'EMPTY', 'lastQueryTime': 0} for i in range(row*col)]
    print(slot_datasets)

    h=eRackSimulator('127.0.0.1', args.port[0], args.name1[0], slot_datasets)
    h.setDaemon(True)
    h.start()
    h.startup()
    h.runloop()

    while True:
        try:
            res=input()
        except:
            pass
        sleep(5)
    
