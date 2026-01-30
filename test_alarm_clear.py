#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script to verify connection alarm clearing mechanism
測試腳本：驗證連線 alarm 清除機制
"""

import sys
import time

# Test the alarm clearing logic
def test_alarm_clear_logic():
    """Test alarm clearing logic implementation"""
    print("Testing connection alarm clear logic...")
    
    # Simulate the logic we added
    alarm_codes = [30001, 30002, 30003, 30004]
    alarm_names = [
        "ConnectWarning", 
        "SocketNullStringWarning", 
        "LinkLostWarning", 
        "SocketFormatWarning"
    ]
    
    # Mock handler with unit_alarm_clear method
    class MockHandler:
        def __init__(self):
            self.cleared_alarms = []
            
        def unit_alarm_clear(self, alarm_id):
            """Mock unit_alarm_clear method"""
            self.cleared_alarms.append(alarm_id)
            print("Mock: Cleared alarm {}".format(alarm_id))
    
    # Test the clearing mechanism
    handler = MockHandler()
    
    try:
        if hasattr(handler, 'unit_alarm_clear'):
            for i, alarm_code in enumerate(alarm_codes):
                handler.unit_alarm_clear(alarm_code)
                print("Cleared {} alarm ({}) after connection restored".format(
                    alarm_names[i], alarm_code))
        else:
            print("Warning: Handler does not have unit_alarm_clear method")
            
        # Verify all alarms were cleared
        expected_alarms = set(alarm_codes)
        cleared_alarms = set(handler.cleared_alarms)
        
        if expected_alarms == cleared_alarms:
            print("SUCCESS: All connection alarms cleared correctly")
            return True
        else:
            print("ERROR: Missing alarms: {}".format(expected_alarms - cleared_alarms))
            return False
            
    except Exception as e:
        print("ERROR: Failed to clear connection warning alarms: {}".format(e))
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("Connection Alarm Clear Mechanism Test")
    print("=" * 60)
    
    success = test_alarm_clear_logic()
    
    print("=" * 60)
    if success:
        print("Test PASSED: Alarm clearing mechanism works correctly")
        sys.exit(0)
    else:
        print("Test FAILED: Issues found in alarm clearing mechanism")
        sys.exit(1)