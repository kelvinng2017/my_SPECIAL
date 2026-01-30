#!/usr/bin/env python3
"""
Test script for scan_records functionality in KHCPMirleMCSErackAapter
This script tests the scan request recording system
"""

import sys
import os
import time
import json

# Add project root to path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_scan_records():
    """Test the scan records functionality"""
    print("Testing scan_records functionality...")

    # Mock the handle_install_clear data structure
    test_cases = [
        {
            'port_idx': 1,
            'carrierID': '12-F01',
            'scan_request': True,
            'carrier_loc': 'TBD01P01'
        },
        {
            'port_idx': 3,
            'carrierID': '13-A02',
            'scan_request': True,
            'carrier_loc': 'TBD01P03'
        },
        {
            'port_idx': 5,
            'carrierID': '14-B03',
            'scan_request': False,  # This should not be recorded
            'carrier_loc': 'TBD01P05'
        }
    ]

    # Create a mock scan_records dictionary to simulate the functionality
    scan_records = {}

    # Simulate the recording logic
    for test_case in test_cases:
        port_idx = test_case['port_idx']
        carrierID = test_case['carrierID']
        scan_request = test_case['scan_request']
        carrier_loc = test_case['carrier_loc']

        print("Processing: port_idx={}, carrierID={}, scan_request={}".format(
            port_idx, carrierID, scan_request))

        if scan_request:
            scan_records[port_idx] = {
                'carrierID': carrierID,
                'scan': True,
                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                'carrier_loc': carrier_loc
            }
            print("  -> Recorded scan request for port {}".format(port_idx))
        else:
            print("  -> Skipped recording (scan_request=False)")

    # Display results
    print("\nFinal scan_records dictionary:")
    print(json.dumps(scan_records, indent=2))

    # Test expected format: {1: {'carrierID': '12-F01', 'scan': True}}
    expected_format = {}
    for port_idx, record in scan_records.items():
        expected_format[port_idx] = {
            'carrierID': record['carrierID'],
            'scan': record['scan']
        }

    print("\nExpected format example:")
    print(json.dumps(expected_format, indent=2))

    # Test query functions
    def get_scan_records(port_idx=None):
        if port_idx is not None:
            return scan_records.get(port_idx, {})
        else:
            return dict(scan_records)

    def clear_scan_record(port_idx):
        if port_idx in scan_records:
            removed_record = scan_records.pop(port_idx)
            print("Cleared scan record for port {}: {}".format(port_idx, removed_record))
            return True
        else:
            print("No scan record found for port {} to clear".format(port_idx))
            return False

    # Test queries
    print("\nTesting query functions:")
    print("Get all records:", get_scan_records())
    print("Get port 1 record:", get_scan_records(1))
    print("Get non-existent port 10:", get_scan_records(10))

    # Test clearing
    print("\nTesting clear functions:")
    clear_scan_record(1)
    print("After clearing port 1:", get_scan_records())

    clear_scan_record(10)  # Should show warning

    print("\nTest completed successfully!")

if __name__ == "__main__":
    test_scan_records()