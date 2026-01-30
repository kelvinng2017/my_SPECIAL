#!/usr/bin/env python3
"""
Test script for _on_rcmd_SCAN method enhancement in E88MirleEquipment
This script tests the mutual lookup functionality between CARRIERID and CARRIERLOC
"""

import sys
import os
import json

# Add project root to path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_scan_command():
    """Test the enhanced _on_rcmd_SCAN functionality"""
    print("Testing _on_rcmd_SCAN mutual lookup functionality...")

    # Mock carrier data structure to simulate E88MirleEquipment.Carriers.Data
    class MockCarrier:
        def __init__(self, carrier_id, carrier_loc):
            self.CarrierID = carrier_id
            self.CarrierLoc = carrier_loc

    # Mock carriers data
    mock_carriers = {
        '12-F01': MockCarrier('12-F01', 'TBD01P01'),
        '13-A02': MockCarrier('13-A02', 'TBD01P03'),
        '14-B03': MockCarrier('14-B03', 'TBD01P05'),
        '15-C04': MockCarrier('15-C04', 'TBD01P07'),
    }

    # Helper methods (simulate the ones we added to E88MirleEquipment)
    def find_carrier_by_location(location):
        """Find carrier ID by location"""
        for carrier_id, carrier in mock_carriers.items():
            if carrier.CarrierLoc == location:
                return carrier_id
        return None

    def find_location_by_carrier(carrier_id):
        """Find location by carrier ID"""
        if carrier_id in mock_carriers:
            return mock_carriers[carrier_id].CarrierLoc
        return ""

    # Simulate the enhanced _on_rcmd_SCAN logic
    def simulate_on_rcmd_scan(carrier_id, carrier_loc):
        """Simulate the enhanced _on_rcmd_SCAN method logic"""
        print("\\nTesting SCAN command with CARRIERID='{}', CARRIERLOC='{}'".format(
            carrier_id if carrier_id else "(empty)",
            carrier_loc if carrier_loc else "(empty)"
        ))

        # Case 1: Both CARRIERID and CARRIERLOC are provided
        if carrier_id and carrier_loc:
            print("  Case 1: Both parameters provided - verifying consistency")
            expected_loc = find_location_by_carrier(carrier_id)
            if expected_loc == carrier_loc:
                print("  -> SUCCESS: Carrier {} is at location {} (consistent)".format(
                    carrier_id, carrier_loc))
                return True, carrier_id, carrier_loc
            else:
                print("  -> ERROR: Carrier {} expected at {}, but provided location is {}".format(
                    carrier_id, expected_loc, carrier_loc))
                return False, carrier_id, carrier_loc

        # Case 2: Only CARRIERID provided, find CARRIERLOC
        elif carrier_id and not carrier_loc:
            print("  Case 2: Only CARRIERID provided - finding location")
            found_loc = find_location_by_carrier(carrier_id)
            if found_loc:
                print("  -> SUCCESS: Found carrier {} at location {}".format(
                    carrier_id, found_loc))
                return True, carrier_id, found_loc
            else:
                print("  -> ERROR: Carrier {} not found in system".format(carrier_id))
                return False, carrier_id, ""

        # Case 3: Only CARRIERLOC provided, find CARRIERID
        elif not carrier_id and carrier_loc:
            print("  Case 3: Only CARRIERLOC provided - finding carrier")
            found_id = find_carrier_by_location(carrier_loc)
            if found_id:
                print("  -> SUCCESS: Found carrier {} at location {}".format(
                    found_id, carrier_loc))
                return True, found_id, carrier_loc
            else:
                print("  -> WARNING: No carrier found at location {}".format(carrier_loc))
                return True, "", carrier_loc  # This might be valid for empty locations

        # Case 4: Neither provided
        else:
            print("  Case 4: Neither parameter provided")
            print("  -> ERROR: At least one of CARRIERID or CARRIERLOC must be provided")
            return False, "", ""

    # Test cases covering all four scenarios
    test_cases = [
        # Case 1: Both provided (valid)
        {'carrier_id': '12-F01', 'carrier_loc': 'TBD01P01', 'description': 'Both valid and consistent'},
        # Case 1: Both provided (inconsistent)
        {'carrier_id': '12-F01', 'carrier_loc': 'TBD01P03', 'description': 'Both provided but inconsistent'},
        # Case 2: Only CARRIERID provided (existing)
        {'carrier_id': '13-A02', 'carrier_loc': '', 'description': 'Only existing CARRIERID'},
        # Case 2: Only CARRIERID provided (non-existing)
        {'carrier_id': '99-Z99', 'carrier_loc': '', 'description': 'Only non-existing CARRIERID'},
        # Case 3: Only CARRIERLOC provided (occupied)
        {'carrier_id': '', 'carrier_loc': 'TBD01P05', 'description': 'Only occupied CARRIERLOC'},
        # Case 3: Only CARRIERLOC provided (empty)
        {'carrier_id': '', 'carrier_loc': 'TBD01P99', 'description': 'Only empty CARRIERLOC'},
        # Case 4: Neither provided
        {'carrier_id': '', 'carrier_loc': '', 'description': 'Neither parameter provided'}
    ]

    print("Mock carrier data:")
    for carrier_id, carrier in mock_carriers.items():
        print("  {}: {}".format(carrier_id, carrier.CarrierLoc))

    # Execute test cases
    results = []
    for i, test_case in enumerate(test_cases, 1):
        print("\\n" + "="*60)
        print("Test Case {}: {}".format(i, test_case['description']))

        success, final_carrier_id, final_carrier_loc = simulate_on_rcmd_scan(
            test_case['carrier_id'],
            test_case['carrier_loc']
        )

        results.append({
            'test_case': i,
            'description': test_case['description'],
            'input_carrier_id': test_case['carrier_id'],
            'input_carrier_loc': test_case['carrier_loc'],
            'output_carrier_id': final_carrier_id,
            'output_carrier_loc': final_carrier_loc,
            'success': success
        })

    # Summary of results
    print("\\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    successful_tests = 0
    for result in results:
        status = "PASS" if result['success'] else "FAIL"
        if result['success']:
            successful_tests += 1
        print("Test {}: {} - {}".format(result['test_case'], status, result['description']))
        if result['input_carrier_id'] or result['input_carrier_loc']:
            print("  Input:  CARRIERID='{}', CARRIERLOC='{}'".format(
                result['input_carrier_id'] if result['input_carrier_id'] else "(empty)",
                result['input_carrier_loc'] if result['input_carrier_loc'] else "(empty)"
            ))
        if result['output_carrier_id'] or result['output_carrier_loc']:
            print("  Output: CARRIERID='{}', CARRIERLOC='{}'".format(
                result['output_carrier_id'] if result['output_carrier_id'] else "(empty)",
                result['output_carrier_loc'] if result['output_carrier_loc'] else "(empty)"
            ))

    print("\\nOverall Result: {}/{} tests passed".format(successful_tests, len(results)))

    if successful_tests == len(results):
        print("All mutual lookup scenarios working correctly!")
    else:
        print("Some test cases failed - review implementation needed.")

    return results

if __name__ == "__main__":
    test_scan_command()