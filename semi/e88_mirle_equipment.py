# -*- coding: utf-8 -*-
#####################################################################
# gem_equipment.py
#
# (c) Copyright 2016, Benjamin Parzella. All rights reserved.
#
# This library is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License as published by the Free Software Foundation; either
# version 2.1 of the License, or (at your option) any later version.
#
# This software is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Lesser General Public License for more details.
#####################################################################

import logging
import code

import secsgem

import collections

import traceback
from time import strftime
from time import localtime
from time import sleep
from datetime import datetime
#from communication_log_file_handler import CommunicationLogFileHandler
import subprocess
from . import E88_dataitems as DI

from global_variables import remotecmd_queue
from secsgem.common.fysom import Fysom

from datetime import datetime

import threading
from web_service_log import *
#from global_variables import eRacks

#from vehicle import VehicleMgr 
#chocp 2021/1/6


#chocp add
lock=threading.Lock()
def report_event(secsgem_h, ceid, dataset={}):
    lock.acquire()
    try:
        for key, value in dataset.items():
            erack_logger.warning("key:{},value:{}".format(key,value))
            setattr(secsgem_h, key, value)
        erack_logger.warning("ceid,1,1,3:{}".format(ceid))
        secsgem_h.trigger_collection_events([ceid])
        #print('report_vehicle_event, ceid=%d'%ceid)
    except Exception as e:
        getattr(secsgem_h, "communicationLogger").warn('*** report event error ***')
        getattr(secsgem_h, "communicationLogger").warn('CEID:{}, DATASET:{}'.format(ceid, dataset))
        getattr(secsgem_h, "communicationLogger").warn(e)
        traceback.print_exc()
        pass
        
    lock.release()
    return




def alarm_set(secsgem_h, alid, alarm_set, dataset={}):
    lock.acquire()
    try:
        for key, value in dataset.items():
            #print(key, value)
            setattr(secsgem_h, key, value)
            
        if alarm_set:
            secsgem_h.set_alarm(alid,dataset.get("UnitID",""))
        else:
            secsgem_h.clear_alarm(alid)
        #print('alarm_set, alid=%d'%alid)
        sleep(0.05) #chocp 2021/11/24
    except Exception as e:
        getattr(secsgem_h, "communicationLogger").warn('*** report event error ***')
        getattr(secsgem_h, "communicationLogger").warn('ALID:{}, SET:{}, DATASET:{}'.format(alid, alarm_set, dataset))
        getattr(secsgem_h, "communicationLogger").warn(e)
        traceback.print_exc()
        pass
        
    lock.release()
    return

def unit_alarm_set(secsgem_h, alid, unit_id, is_set, dataset={}):
    """Set or clear unit alarm and trigger UnitAlarmSet/UnitAlarmCleared events
    
    :param secsgem_h: SECSGEM handler
    :param alid: Alarm ID
    :param unit_id: Unit ID
    :param is_set: True for set alarm, False for clear alarm
    :param dataset: Additional data for the alarm
    """
    lock.acquire()
    try:
        for key, value in dataset.items():
            setattr(secsgem_h, key, value)
            
        if is_set:
            secsgem_h.unit_alarm_set(alid, unit_id, dataset.get("ALTX", ""))
        else:
            secsgem_h.unit_alarm_clear(alid, unit_id, dataset.get("ALTX", ""))
            
        sleep(0.05)
    except Exception as e:
        getattr(secsgem_h, "communicationLogger").warn('*** unit alarm error ***')
        getattr(secsgem_h, "communicationLogger").warn('ALID:{}, UNIT_ID:{}, SET:{}, DATASET:{}'.format(alid, unit_id, is_set, dataset))
        getattr(secsgem_h, "communicationLogger").warn(e)
        traceback.print_exc()
        pass
        
    lock.release()
    return

# Mike: 2020/07/29
def get_variables(secsgem_h, key):
    lock.acquire()
    try:

        value=''
        value=getattr(secsgem_h, key)
            
    except Exception as e:
        getattr(secsgem_h, "communicationLogger").warn('*** get variables error ***')
        getattr(secsgem_h, "communicationLogger").warn(e)
        traceback.print_exc()
        pass
        
    lock.release()
    return value

# Mike: 2020/07/29
def update_variables(secsgem_h, dataset={}):
    lock.acquire()
    try:

        for key, value in dataset.items():
            #print(key, value)
            setattr(secsgem_h, key, value)
            
    except Exception as e:
        getattr(secsgem_h, "logger").warn('*** update variables error ***')
        getattr(secsgem_h, "logger").warn(e)
        traceback.print_exc()
        pass
        
    lock.release()
    return



CarrierNum=5
CommandNum=5
PortNum=5
VehicleNum=5
TransNum=5

########################
#       SVID
########################
''' basic '''
#GEM_ALARMID=1
#GEM_ESTABLISH_COMMUNICATIONS_TIMEOUT=2
GEM_ALARMS_ENABLED=3
GEM_ALARMS_SET=4
GEM_CLOCK=5
GEM_CONTROL_STATE=6
GEM_EVENTS_ENABLED=7
GEM_LINK_STATE=8
GEM_MDLN=9
GEM_SOFTREV=10

GEM_SPOOL_COUNT_ACTUAL=23
GEM_SPOOL_COUNT_TOTAL=24
GEM_SPOOL_FULL_TIME=25
GEM_SPOOL_START_TIME=27
GEM_SPOOL_STATE=28
GEM_SPOOL_UNLOAD_SUPSTATE=29


''' SV '''
SV_SCState=73 # U2: init=1, paused=2, auto=3, pausing=4
SV_EqpName=61 # A
SV_ActiveCarriers=301 # CarrierInfo*n
SV_ActiveTransfers=52 # TransferCommand*n
SV_ActiveZones=53 # ZoneData*n
SV_EnhancedCarriers=51 # EnhancedCarrierInfo*n
SV_EnhancedTransfers=302 # EnhancedTranferCommand*n
SV_EnhancedActiveZones=107 # EnhancedZoneData*n


SV_UnitAlarmList=360 # UnitAlarmInfo*n
SV_UnitAlarmInfo=361 # ALCD, ALID, ALTX, ALED


''' tmp sv, for events, not available '''
SV_CarrierID=54 # A
SV_CarrierInfo=55 # CarrierID, CarrierLoc
SV_CarrierLoc=56 # A
SV_CarrierState=203 # U2: wait_in=1, transfer=2, wait_out=3, completed=4, alternate=5
SV_CarrierZoneName=370 # A
#SV_CurrentPortStates=81 # PortID, PortTransferState 2=Normal, 1=Abnormal
SV_CommandID=58 # A
SV_CommandInfo=59 # CommandID, Priority
#SV_CommandName=57 # A
SV_CommandType=608 # A
SV_Dest=60 # A
SV_EmptyCarrier=62 # U2: empty=0, not empty=1
SV_EnhancedCarrierInfo=611 # CarrierID, CarrierLoc, CarrierZoneName, InstallTime, CarrierState
SV_EnhancedTransferCommand=612 # TransferState, CommandInfo, TransferInfo
SV_EnhancedZoneData=613 # ZoneName, ZoneCapacity, ZoneSize, ZoneType
SV_ErrorID=63 # A
SV_HandoffType=64 # U2: man=1, auto=2
SV_IDReadStatus=67 # U2: succ=0, fail=1, duplicate=2, mismatch=3
SV_InstallTime=12 # A: TIME
#SV_PortID=80 # A
SV_PortType=64 # A: OP=output, BP=buffer, LP=loading
SV_Priority=65 # U2
SV_RecoveryOptions=68 # A: blank, RETRY, ABORT
SV_ResultCode=69 # U2: succ=0, cancel=1, abort=2
SV_Source=70 # A
SV_StockerCraneID=623 # A
SV_StockerUnitID=71 # A
SV_StockerUnitInfo=80 # StockerUnitID, StockerUnitState
SV_ShelfUnitInfo=77 # ShelfUnitID, ShelfUnitState
SV_ShelfUnitState=84 # U2: AVAIL=1, PROHIBIT=2, PICKUP(Manual)=3, RESERVED(Manual)=4, RESERVED(AUTO)=5
SV_ShelfUnitID=78 # ShelfUnitID, ShelfUnitState, CarrierID
SV_StockerUnitState=79 # U2: unknown=0, empty=1, occupied=2, error=3, manual=4
SV_TransferCommand=74 # CommandInfo, TransferInfo
SV_TransferInfo=75 # CarrierID, CarrierLoc, Dest
SV_TransferState=629 # U2: queued=1, transfering=2, paused=3, canceling=4, aborting=5
SV_ZoneCapacity=76 # U2
SV_ZoneData=172 # ZoneName, ZoneCapacity, ZoneTotalSize, ZoneType, CarrierLocations
SV_ZoneName=372 # A
SV_ZoneSize=175 # U2
SV_ZoneType=176 # U2: shelf=1, port=2, other=3
SV_ZoneState=635 # U2: UP=1, DOWN=2, other=0
SV_CarrierLocations=94 # CarrierLocationInfo*n
SV_CarrierLocation=371
SV_DeviceID=640
SV_UnitInfo=72

SV_ALID=81
SV_ALTX=82
SV_ALSV=652
SV_AlarmsSetDescription=40
SV_UnitType=653
SV_UnitID=83
SV_Level=655
SV_SubCode=657


# Light Gate Status Variables
SV_LightGateZoneID=660   # A: Zone identifier for light gate
SV_LightGateState=207    # U2: 0=Triggered, 1=Not Triggered (VID 207 per specification)=661    # U2: 0=Triggered, 1=Not Triggered
SV_LightGateEventType=662 # A: Event type (detection, status_query, etc.)

# 添加SV_ShelfState定義
SV_ShelfState=204 # U2: AVAIL=1, PROHIBIT=2, PICKUP(Manual)=3, RESERVED(Manual)=4, RESERVED(AUTO)=5

########################
#       CEID
########################
''' Control State '''
GEM_EQP_OFFLINE=1
GEM_CONTROL_STATE_LOCAL=2
GEM_CONTROL_STATE_REMOTE=3

''' ShelfStatusChange '''
# ShelfStatusChange=4

''' SC state transition events '''
SCAutoCompleted=53
SCAutoInitiated=54
SCPauseCompleted=55
SCPaused=56
SCPauseInitiated=57

''' transfer command state transition events '''
TransferAbortCompleted=101
TransferAbortFailed=102
TransferAbortInitiated=103
TransferCancelCompleted=104
TransferCancelFailed=105
TransferCancelInitiated=106
TransferCompleted=107
TransferInitiated=108
TransferPaused=109
TransferResumed=110

''' stocker carrier state transition events '''
CarrierInstallCompleted=151
CarrierRemoveCompleted=152
CarrierRemoved=153
CarrierResumed=154
CarrierStored=155
CarrierStoredAlt=156
CarrierTransferring=157
CarrierWaitIn=158
CarrierWaitOut=159
ZoneCapacityChange=160

''' stocker crane state transition events '''
CraneActive=201
CraneIdle=202

''' port transfer state transition events'''
#PortInService=301
#PortOutOfService=302

''' non-transition events '''
CarrierIDRead=251
QueryLotID=264
CarrierLocateCompleted=252
IDReadError=253
OperatorInitiatedAction=254
ShelfStatusChange=4

# Add CEID 52 for AlarmSet and CEID 51 for AlarmCleared reports
AlarmSet=52
AlarmCleared=51

# Add CEID 503 for UnitAlarmSet and CEID 504 for UnitAlarmCleared reports
UnitAlarmSet=503
UnitAlarmCleared=504

DeviceOnline=301
DeviceOffline=302

# Light Gate Events



            
# Light Gate State Change Report - CEID 267 (per specification)
LightGateStateChanged=267

secsgem.gem.equipmenthandler.GEM_MDLN=GEM_MDLN
secsgem.gem.equipmenthandler.GEM_SOFTREV=GEM_SOFTREV
secsgem.gem.equipmenthandler.GEM_CLOCK=GEM_CLOCK
secsgem.gem.equipmenthandler.GEM_ALARMS_ENABLED=GEM_ALARMS_ENABLED
secsgem.gem.equipmenthandler.GEM_ALARMS_SET=GEM_ALARMS_SET
secsgem.gem.equipmenthandler.GEM_CONTROL_STATE=GEM_CONTROL_STATE
secsgem.gem.equipmenthandler.GEM_LINK_STATE=GEM_LINK_STATE
secsgem.gem.equipmenthandler.GEM_EVENTS_ENABLED=GEM_EVENTS_ENABLED
secsgem.gem.equipmenthandler.GEM_EQP_OFFLINE=GEM_EQP_OFFLINE
secsgem.gem.equipmenthandler.GEM_CONTROL_STATE_LOCAL=GEM_CONTROL_STATE_LOCAL
secsgem.gem.equipmenthandler.GEM_CONTROL_STATE_REMOTE=GEM_CONTROL_STATE_REMOTE
secsgem.gem.equipmenthandler.GEM_SPOOL_COUNT_ACTUAL=GEM_SPOOL_COUNT_ACTUAL
secsgem.gem.equipmenthandler.GEM_SPOOL_COUNT_TOTAL=GEM_SPOOL_COUNT_TOTAL
secsgem.gem.equipmenthandler.GEM_SPOOL_FULL_TIME=GEM_SPOOL_FULL_TIME
secsgem.gem.equipmenthandler.GEM_SPOOL_START_TIME=GEM_SPOOL_START_TIME
secsgem.gem.equipmenthandler.GEM_SPOOL_STATE=GEM_SPOOL_STATE
secsgem.gem.equipmenthandler.GEM_SPOOL_UNLOAD_SUPSTATE=GEM_SPOOL_UNLOAD_SUPSTATE


class Carrier():
    def __init__(self, secsgem_h, CARRIERID):
        self.h=secsgem_h
        self.CarrierID=CARRIERID
        self.CarrierIDRead=''
        self.CarrierLoc=''
        self.CarrierState=0 # U2: wait_in=1, transfer=2, wait_out=3, completed=6, alternate=5
        self.CarrierZoneName=''
        self.CarrierDeviceName=''
        self.CommandID=''
        self.Dest=''
        self.HandoffType=1 # U2: man=1, auto=2
        self.IDReadStatus=0 # U2: succ=0, fail=1, duplicate=2, mismatch=3
        self.InstallTime=''
        self.PortType='' # A: OP=output, BP=buffer, LP=loading

        #####################################
        #   control state 
        #####################################
        ''' CarrierState '''
        self.State=Fysom({
            'initial': "none",
            'events': [
                {'name': 'wait_in', 'src': ['none', 'WAIT_OUT', 'WAIT_OUT_2'], 'dst': 'WAIT_IN'},  # 1, 13
                {'name': 'transfer', 'src': ['WAIT_IN', 'COMPLETED'], 'dst': 'TRANSFERING'},  # 2, 4
                {'name': 'store', 'src': 'TRANSFERING', 'dst': 'COMPLETED'},  # 3
                {'name': 'wait_out', 'src': ['none', 'TRANSFERING', 'WAIT_OUT_2'], 'dst': 'WAIT_OUT'},  # 5, 6, 14
                {'name': 'wait_out', 'src': 'WAIT_OUT', 'dst': 'WAIT_OUT_2'},  # 6
                {'name': 'remove', 'src': ['WAIT_OUT', 'WAIT_OUT_2'], 'dst': 'none'},  # 7
                {'name': 'alternated', 'src': 'TRANSFERING', 'dst': 'ALTERNATE'},  # 8
                {'name': 'resume', 'src': 'ALTERNATE', 'dst': 'TRANSFERING'},  # 9
                {'name': 'add_carrier', 'src': 'none', 'dst': 'COMPLETED'},  # 10
                {'name': 'mod_carrier', 'src': 'COMPLETED', 'dst': 'COMPLETED'},  #
                {'name': 'kill_carrier', 'src': ['WAIT_IN', 'TRANSFERING', 'WAIT_OUT', 'WAIT_OUT_2', 'COMPLETED', 'ALTERNATE'], 'dst': 'none'},  # 11
            ],
            'callbacks': {
                'onWAIT_IN': self._on_carrier_state_WAIT_IN,  # 
                'onTRANSFERING': self._on_carrier_state_TRANSFERING,  # 
                'onWAIT_OUT': self._on_carrier_state_WAIT_OUT,  # 
                'onWAIT_OUT_2': self._on_carrier_state_WAIT_OUT,  # 
                'onCOMPLETED': self._on_carrier_state_COMPLETED,  # 
                'onALTERNATE': self._on_carrier_state_ALTERNATE,  # 
                'onbeforewait_in': self._on_carrier_state_wait_in,  # 1, send collection event (CarrierWaitIn)
                'onbeforetransfer': self._on_carrier_state_transfer,  # 2, 4, send collection event (CarrierTransferring)
                'onbeforestore': self._on_carrier_state_store,  # 3, send collection event (CarrierStored)
                'onbeforewait_out': self._on_carrier_state_wait_out,  # 5, 6, send collection event (CarrierWaitOut)
                'onbeforeremove': self._on_carrier_state_remove,  # 7, send collection event (CarrierRemoved)
                'onbeforealternated': self._on_carrier_state_alternated,  # 8, send collection event (CarrierStoredAlt)
                'onbeforeresume': self._on_carrier_state_resume,  # 9, send collection event (CarrierResumed)
                'onbeforeadd_carrier': self._on_carrier_state_add_carrier,  # 10, send collection event (CarrierInstallCompleted)
                'onbeforemod_carrier': self._on_carrier_state_mod_carrier,  # send collection event (CarrierInstallCompleted)
                'onbeforekill_carrier': self._on_carrier_state_kill_carrier,  # 11, send collection event (CarrierRemoveCompleted)
            },
            'autoforward': [
                # {'src': '', 'dst': ''},  # 
            ]
        })

    #####################################
    #       State Machine Callback
    #####################################
    def _on_carrier_state_WAIT_IN(self, _):  # 
        self.CarrierState=1

    def _on_carrier_state_TRANSFERING(self, _):  # 
        self.CarrierState=2

    def _on_carrier_state_WAIT_OUT(self, _):  # 
        self.CarrierState=3

    def _on_carrier_state_COMPLETED(self, _):  # 
        self.CarrierState=6

    def _on_carrier_state_ALTERNATE(self, _):  # 
        self.CarrierState=5

    

    def _on_carrier_state_wait_in(self, _):  # 1, send collection event (CarrierWaitIn)
        
        dataset={}
        dataset['CarrierID']=self.CarrierIDRead
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        e88equipmen_logger.warning("CarrierWaitIn1: {}".format(dataset))
        report_event(self.h, CarrierWaitIn, dataset)

    def _on_carrier_state_transfer(self, _):  # 2, 4, send collection event (CarrierTransferring)
        # e88equipmen_logger.warning("CarrierTransferring")
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        e88equipmen_logger.warning("CarrierTransferring1: {}".format(dataset))
        report_event(self.h, CarrierTransferring, dataset)

    def _on_carrier_state_store(self, _):  # 3, send collection event (CarrierStored)
        # e88equipmen_logger.warning("CarrierInstallComplete1")
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        # dataset['HandoffType']=self.HandoffType
        # dataset['PortType']=self.PortType
        e88equipmen_logger.warning("CarrierInstallComplete1: {}".format(dataset))
        report_event(self.h, CarrierInstallCompleted, dataset)

    

    def _on_carrier_state_wait_out(self, _):  # 5, 6, send collection event (CarrierWaitOut)
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['PortType']=self.PortType
        report_event(self.h, CarrierWaitOut, dataset)
        if self.IDReadStatus != 0:
            dataset={}
            dataset['CarrierID']=self.CarrierID
            dataset['CarrierLoc']=self.CarrierLoc
            dataset['IDReadStatus']=IDREADSTATUS
            report_event(self.h, IDReadError, dataset)

    def _on_carrier_state_remove(self, _):  # 7, send collection event (CarrierRemoved)
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['HandoffType']=self.HandoffType
        dataset['PortType']=self.PortType
        e88equipmen_logger.warning("CarrierRemoved: {}".format(dataset))
        report_event(self.h, CarrierRemoved, dataset)

    def _on_carrier_state_alternated(self, _):  # 8, send collection event (CarrierStoredAlt)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['Dest']=self.Dest
        report_event(self.h, CarrierStoredAlt, dataset)

    def _on_carrier_state_resume(self, _):  # 9, send collection event (CarrierResumed)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['Dest']=self.Dest
        report_event(self.h, CarrierResumed, dataset)

    def _on_carrier_state_add_carrier(self, _):  # 10, send collection event (CarrierInstallCompleted)
        # e88equipmen_logger.warning("CarrierInstallComplete2")
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['HandoffType']=self.HandoffType
        dataset['PortType']=self.PortType
        e88equipmen_logger.warning("CarrierInstallComplete2: {}".format(dataset))
        report_event(self.h, CarrierInstallCompleted, dataset)

    def _on_carrier_state_mod_carrier(self, _):  # send collection event (CarrierInstallCompleted)
        # e88equipmen_logger.warning("CarrierInstallComplete3")
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['HandoffType']=self.HandoffType
        dataset['PortType']=self.PortType
        e88equipmen_logger.warning("CarrierInstallComplete3: {}".format(dataset))
        report_event(self.h, CarrierInstallCompleted, dataset)

    def _on_carrier_state_kill_carrier(self, _):  # 11, send collection event (CarrierRemoveCompleted)
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['HandoffType']=self.HandoffType
        dataset['PortType']=self.PortType
        e88equipmen_logger.warning("CarrierRemoveCompleted: {}".format(dataset))
        report_event(self.h, CarrierRemoveCompleted, dataset)

    #####################################
    #       Normal Function Define
    #####################################

    def locate(self):
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, CarrierLocateCompleted, dataset)
    
    def id_read(self, CARRIERID, IDREADSTATUS=0):
        self.CarrierID=CARRIERID
        dataset={}
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['IDReadStatus']=IDREADSTATUS
        report_event(self.h, CarrierIDRead, dataset)

class TransferCommand():
    def __init__(self, secsgem_h, COMMANDID):
        self.h=secsgem_h
        self.CommandID=COMMANDID
        self.CarrierID=''
        self.CarrierLoc=''
        self.CarrierZoneName=''
        self.Priority=''
        self.ResultCode=0 # U2: succ=0, cancel=1, abort=2
        self.Dest=''
        self.TransferState=0 # U2: queued=1, transfering=2, paused=3, canceling=4, aborting=5

        #####################################
        #   control state 
        #####################################
        ''' TransferState '''
        self.State=Fysom({
            'initial': "none",
            'events': [
                {'name': 'queue', 'src': 'none', 'dst': 'QUEUED'},  # 0
                {'name': 'transfer', 'src': ['QUEUED', 'CANCELLING'], 'dst': 'TRANSFERING'},  # 1, 10
                {'name': 'cancel', 'src': 'QUEUED', 'dst': 'CANCELLING'},  # 2
                {'name': 'cancel_completed', 'src': 'CANCELLING', 'dst': 'COMPLETED'},  # 3
                {'name': 'pause', 'src': 'TRANSFERING', 'dst': 'PAUSED'},  # 4
                {'name': 'resume', 'src': 'PAUSED', 'dst': 'TRANSFERING'},  # 5
                {'name': 'complete', 'src': ['COMPLETED', 'TRANSFERING', 'PAUSED'], 'dst': 'none'},  # 6
                {'name': 'abort', 'src': ['TRANSFERING', 'PAUSED'], 'dst': 'ABORTING'},  # 7
                {'name': 'abort_completed', 'src': 'ABORTING', 'dst': 'COMPLETED'},  # 8
                {'name': 'abort_failed', 'src': 'ABORTING', 'dst': 'ACTIVE'},  # 9
                {'name': 'cancel_failed', 'src': 'CANCELLING', 'dst': 'QUEUED'},  # 11
                {'name': 'history_tranfering', 'src': 'ACTIVE', 'dst': 'TRANSFERING'},  # 9-1
                {'name': 'history_paused', 'src': 'ACTIVE', 'dst': 'PAUSED'},  # 9-2
            ],
            'callbacks': {
                'onQUEUED': self._on_transfer_state_QUEUED,  # 
                'onTRANSFERING': self._on_transfer_state_TRANSFERING,  # 
                'onPAUSED': self._on_transfer_state_PAUSED,  # 
                'onCANCELLING': self._on_transfer_state_CANCELLING,  # 
                'onABORTING': self._on_transfer_state_ABORTING,  # 
                'onACTIVE': self._on_transfer_state_ACTIVE,  # 
                'onCOMPLETED': self._on_transfer_state_COMPLETED,  # 
                'onbeforetransfer': self._on_transfer_state_transfer,  # 1, 10, send collection event (TransferInitiated)
                'onbeforecancel': self._on_transfer_state_cancel,  # 2, send collection event (TransferCancelInitiated)
                'onbeforecancel_completed': self._on_transfer_state_cancel_completed,  # 3, send collection event (TransferCancelCompleted)
                'onbeforepause': self._on_transfer_state_pause,  # 4, send collection event (TransferPaused)
                'onbeforeresume': self._on_transfer_state_resume,  # 5, send collection event (TransferResumed)
                'onbeforecomplete': self._on_transfer_state_complete,  # 6, send collection event (TransferCompleted)
                'onbeforeabort': self._on_transfer_state_abort,  # 7, send collection event (TransferAbortInitiated)
                'onbeforeabort_completed': self._on_transfer_state_abort_completed,  # 8, send collection event (TransferAbortCompleted)
                'onbeforeabort_failed': self._on_transfer_state_abort_failed,  # 9, send collection event (TransferAbortFailed)
                'onbeforecancel_failed': self._on_transfer_state_cancel_failed,  # 11, send collection event (TransferCancelFailed)
            },
            'autoforward': [
            ]
        })

    #####################################
    #       State Machine Callback
    #####################################
    def _on_transfer_state_QUEUED(self, _):  # 
        self.TransferState=1

    def _on_transfer_state_TRANSFERING(self, _):  # 
        self.TransferState=2

    def _on_transfer_state_PAUSED(self, _):  # 
        self.TransferState=3

    def _on_transfer_state_CANCELLING(self, _):  # 
        self.TransferState=4

    def _on_transfer_state_ABORTING(self, _):  # 
        self.TransferState=5

    def _on_transfer_state_ACTIVE(self, _):  # 
        if self.history == 'TRANSFER':
            self.State.history_tranfering()
        else:
            self.State.history_paused()

    def _on_transfer_state_COMPLETED(self, _):  # 
        self.State.complete()

    def _on_transfer_state_transfer(self, _):  # 1, 10, send collection event (TransferInitiated)
        self.history='TRANSFER'
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        dataset['Dest']=self.Dest
        report_event(self.h, TransferInitiated, dataset)

    def _on_transfer_state_cancel(self, _):  # 2, send collection event (TransferCancelInitiated)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferCancelInitiated, dataset)

    def _on_transfer_state_cancel_completed(self, _):  # 3, send collection event (TransferCancelCompleted)
        self.ResultCode=1
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferCancelCompleted, dataset)

    def _on_transfer_state_pause(self, _):  # 4, send collection event (TransferPaused)
        self.history='PAUSED'
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferPaused, dataset)

    def _on_transfer_state_resume(self, _):  # 5, send collection event (TransferResumed)
        self.history='TRANSFER'
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferResumed, dataset)

    def _on_transfer_state_complete(self, _):  # 6, send collection event (TransferCompleted)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['ResultCode']=self.ResultCode
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferCompleted, dataset)

    def _on_transfer_state_abort(self, _):   # 7, send collection event (TransferAbortInitiated)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferAbortInitiated, dataset)

    def _on_transfer_state_abort_completed(self, _):  # 8, send collection event (TransferAbortCompleted)
        self.ResultCode=2
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferAbortCompleted, dataset)

    def _on_transfer_state_abort_failed(self, _):  # 9, send collection event (TransferAbortFailed)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferAbortFailed, dataset)

    def _on_transfer_state_cancel_failed(self, _):  # 11, send collection event (TransferCancelFailed)
        dataset={}
        dataset['CommandID']=self.CommandID
        dataset['CarrierID']=self.CarrierID
        dataset['CarrierLoc']=self.CarrierLoc
        dataset['CarrierZoneName']=self.CarrierZoneName
        report_event(self.h, TransferCancelFailed, dataset)

class Zone():
    def __init__(self, secsgem_h, ZONENAME):
        self.h=secsgem_h
        self.ZoneName=ZONENAME
        self.ZoneSize=0
        self.ZoneCapacity=0
        self.ZoneCarrierLoc=""
        self.ZoneCarrierID=""
        self.ZoneType=0 # U2: shelf=1, port=2, other=3
        self.ZoneState=0 # U2: UP=1, DOWN=2, OTHER=0
        self.WaterLevel='unknown'
        self.ZoneUnitState={}
        self.ShelfState={} # U2: AVAIL=1, PROHIBIT=2, PICKUP(Manual)=3, RESERVED(Manual)=4, RESERVED(AUTO)=5
        self.LightGateState=0
        self.StockerUnit={}
        self.lock=threading.Lock()

    def capacity_decrease(self):
        self.lock.acquire()
        self.ZoneCapacity -= 1
        dataset={}
        e88equipmen_logger.warning(" decrease ZoneName:{},ZoneCapacity:{}".format(self.ZoneName,self.ZoneCapacity))
        dataset['ZoneData']={'ZoneName':self.ZoneName, 'ZoneCapacity':self.ZoneCapacity}
        report_event(self.h, ZoneCapacityChange, dataset)
        self.lock.release()

    def capacity_increase(self):
        self.lock.acquire()
        self.ZoneCapacity += 1
        dataset={}
        e88equipmen_logger.warning(" dincrease ZoneName:{},ZoneCapacity:{}".format(self.ZoneName,self.ZoneCapacity))
        dataset['ZoneData']={'ZoneName':self.ZoneName, 'ZoneCapacity':self.ZoneCapacity}
        report_event(self.h, ZoneCapacityChange, dataset)
        self.lock.release()

    def zone_capacity_change(self, CAPACITY):
        self.lock.acquire()
        self.ZoneCapacity=CAPACITY
        dataset={}
        dataset['ZoneData']={'ZoneName':self.ZoneName, 'ZoneCapacity':self.ZoneCapacity}
        report_event(self.h, ZoneCapacityChange, dataset)
        self.lock.release()


    def set_shelf_state(self, shelf_id, carrierID,state,remark):#shelf_id,carrierID, shelf_state_value,remark
        self.lock.acquire()
        """Set shelf state for a specific shelf
        
        :param shelf_id: Shelf identifier
        :type shelf_id: str
        :param state: Shelf state value (1: AVAIL, 2: PROHIBIT, 3: PICKUP(Manual), 4: RESERVED(Manual), 5: RESERVED(AUTO))
        :type state: int
        DI.CARRIERLOC,DI.CARRIERID,DI.STOCKERUNITID,DI.REMARK
        """
        e88equipmen_logger.debug("carrierID,{}".format(carrierID))
        if state in [1, 2, 3, 4, 5]:
            old_state = self.ShelfState.get(shelf_id, 1)
            self.ShelfState[shelf_id] = state
            dataset={}
            dataset['CarrierLoc']=shelf_id
            dataset['CarrierID']=carrierID
            dataset['ShelfState']=state
            dataset['Remark']=remark
            report_event(self.h, ShelfStatusChange, dataset)
            

            # # # 觸發ShelfStatusChange事件 #ABC
            # if hasattr(self.h, 'on_shelf_state_change'):
            #     self.h.on_shelf_state_change(shelf_id, carrierID,state,remark)
        else:
            raise ValueError("Invalid shelf state. Must be 1-5 (AVAIL, PROHIBIT, PICKUP(Manual), RESERVED(Manual), RESERVED(AUTO))")
        self.lock.release()

    def get_shelf_state(self, shelf_id):
        """Get shelf state for a specific shelf
        
        :param shelf_id: Shelf identifier
        :type shelf_id: str
        :return: Shelf state value, default 1 (AVAIL) if not set
        :rtype: int
        """
        return self.ShelfState.get(shelf_id, 1)

    def zone_alarm_set(self, alid, is_set, dataset={}): # Mike: 2021/07/12
        dataset['ZoneName']=self.ZoneName
        ALSV=[]
        for key, value in dataset.items():
            ALSV.append(str(key)+':'+str(value))
        dataset['ALSV']=', '.join(ALSV)
        dataset['ALTX']=AlarmTable[alid]['text']
        alarm_set(self.h, alid, is_set, dataset)

    def zone_unit_alarm_set(self, alid, unit_id, is_set, dataset={}):
        """Set or clear unit alarm for this zone and trigger UnitAlarmSet/UnitAlarmCleared events
        
        :param alid: Alarm ID
        :type alid: int
        :param unit_id: Unit ID
        :type unit_id: str
        :param is_set: True for set alarm, False for clear alarm
        :type is_set: bool
        :param dataset: Additional data for the alarm
        :type dataset: dict
        """
        dataset['ZoneName']=self.ZoneName
        dataset['UnitID']=unit_id
        ALSV=[]
        for key, value in dataset.items():
            ALSV.append(str(key)+':'+str(value))
        dataset['ALSV']=', '.join(ALSV)
        dataset['ALTX']=AlarmTable[alid]['text']
        unit_alarm_set(self.h, alid, unit_id, is_set, dataset)


class Carriers():
    def __init__(self, secsgem_h):
        self.Data={}
        self.h=secsgem_h

    def add(self, CARRIERID):
        if CARRIERID not in self.Data:
            self.Data[CARRIERID]=Carrier(self.h, CARRIERID)
            self.Data[CARRIERID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
            return True
        return False

    def set(self, CARRIERID, datasets):
        if CARRIERID not in self.Data:
            self.add(CARRIERID)
        for key, value in datasets.items():
            setattr(self.Data[CARRIERID], key, value)

    def mod(self, CARRIERID, NEWCARRIERID):
        if CARRIERID in self.Data and NEWCARRIERID not in self.Data:
            self.Data[NEWCARRIERID]=self.Data[CARRIERID]
            del self.Data[CARRIERID]
            erack_logger.warning("nanana")
            return True
        return False

    def delete(self, CARRIERID):
        if CARRIERID in self.Data:
            del self.Data[CARRIERID]
            return True
        return False

class Transfers():
    def __init__(self,secsgem_h):
        self.Data={}
        self.h=secsgem_h

    def add(self, COMMANDID):
        if COMMANDID not in self.Data:
            self.Data[COMMANDID]=TransferCommand(self.h, COMMANDID)
            return True
        return False

    def set(self, COMMANDID, datasets):
        if COMMANDID not in self.Data:
            self.add(COMMANDID)
        for key, value in datasets.items():
            setattr(self.Data[COMMANDID], key, value)
            
    def mod(self, COMMANDID, NEWCOMMANDID):
        if COMMANDID in self.Data and NEWCOMMANDID not in self.Data:
            self.Data[NEWCOMMANDID]=self.Data[COMMANDID]
            del self.Data[COMMANDID]
            return True
        return False

    def delete(self, COMMANDID):
        if COMMANDID in self.Data:
            del self.Data[COMMANDID]
            return True
        return False

class Zones():
    def __init__(self, secsgem_h):
        self.Data={}
        self.ZoneMap={}
        self.h=secsgem_h

    def add(self, ZONENAME):
        if ZONENAME not in self.Data:
            self.Data[ZONENAME]=Zone(self.h, ZONENAME)
            return True
        return False

    def set(self, ZONENAME, datasets):
        if ZONENAME not in self.Data:
            self.add(ZONENAME)
        for key, value in datasets.items():
            setattr(self.Data[ZONENAME], key, value)

    def mod(self, ZONENAME, NEWZONENAME):
        if ZONENAME in self.Data and NEWZONENAME not in self.Data:
            self.Data[NEWZONENAME]=self.Data[ZONENAME]
            del self.Data[ZONENAME]
            return True
        return False

    def delete(self, ZONENAME):
        if ZONENAME in self.Data:
            del self.Data[ZONENAME]
            return True
        return False


GenIndex=0
GenLock=threading.Lock()
def FailureIDGEN(fail_loc, dup_carrier=None): # zhangpeng 2025-02-25 Adjust the format for failure ID
    global GenIndex, GenLock
    GenLock.acquire()
    if fail_loc and dup_carrier: # Duplicate
        ret='UNKNOWNDUP-{}-{}-{:04d}'.format(dup_carrier, fail_loc, GenIndex) # e.g. UNKNOWNDUP-CARRIER456-E1P1-0000
    elif fail_loc: # ReadFail
        ret='UNKNOWN-{}-{:04d}'.format(fail_loc, GenIndex) # e.g. UNKNOWN-E1P1-0000
    else:
        ret='FAILURE{:04d}'.format(GenIndex)
    GenIndex=(GenIndex+1) % 10000
    GenLock.release()
    return ret


AlarmTable={
    20001: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode],'text':'SC internal error, code exception'},
    

    20002: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName, SV_CarrierLoc],'text':'Base read rfid error'},
    20003: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName, SV_CarrierLoc],'text':'E84 error'},
    20004: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName],'text':'Off line, retry communication with rack timeout'},
    20005: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName, SV_CarrierLoc],'text':'Port in manual mode'},

    20031: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName, SV_CarrierLoc],'text':'Base ID Read Fail'},

    20051: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack off line'},
    20052: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack water level high'},
    20053: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack water level full'},
    20054: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack water level low'},
    20055: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack water level empty'},

    30001: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack Rack connect fail'},
    30002: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'receive null string from socket'},
    30003: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'linking timeout'},
    30004: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'receive format error from socket'},
    30005: {'report':[SV_ALTX, SV_ALSV, SV_UnitType, SV_UnitID, SV_Level, SV_SubCode, SV_ZoneName], 'text':'Erack syntax error'},
}


class E88MirleEquipment(secsgem.GemEquipmentHandler):
    def __init__(self, address, port, active, session_id, name='Gyro Agvc', log_name="E88_hsms_communication", mdln='STKC_v1.1', T3=45, T5=10, T6=5, T7=10, T8=5, custom_connection_handler=None, initial_control_state="ONLINE", initial_online_control_state="REMOTE"):

        SOFTREV='' # Mike: 2021/11/12
        try:
            f=open('version.txt','r')
            SOFTREV=f.readline()
            f.close()
        except:
            pass

        secsgem.GemEquipmentHandler.__init__(self, address, port, active, session_id, name, custom_connection_handler, initial_control_state, initial_online_control_state)
        buddha = u'''
                            _oo0oo_
                            o8888888o
                            88" . "88
                            (| -_- |)
                            0\\  =  /0
                            ___/`---'\\___
                        .' \\\\|     |// '.
                        / \\\\|||  :  |||// \\
                        / _||||| -:- |||||_ \\
                    |   | \\\\\\  -  /// |   |
                    | \\_|  ''\\---/''  |_/ |
                    \\  .-\\__  '-'  ___/-. /
                    ___'. .'  /--.--\\  `. .'___
                ."" '<  `.___\\_<|>_/___.' >' "".
                | | :  `- \\`.;`\\ _ /`;.`/ - ` : | |
                \\  \\ `_.   \\_ __\\ /__ _/   .-` /  /
            =====`-.____`.___ \\_____/___.-`___.-'=====
                            `=---='

                     not BUG
        '''
        print(buddha)
        self.connection.T3=T3
        self.connection.T5=T5
        self.connection.T6=T6
        self.connection.T7=T7
        self.connection.T8=T8

        self.MDLN=mdln
        self.SOFTREV=SOFTREV
        self.EqpName=name
        self.communicationLogger=logging.getLogger(log_name)
        self.communicationLogger.setLevel(logging.DEBUG)
        self.logger=self.communicationLogger
        self.connection.logger=self.communicationLogger

        # Set handler reference for report_event calls
        self.h = self

        self._spool_enable=0

        self.rcmd_auto_reply=False

        self.ERROR_MSG=''

        self.active_alarms=[] # Mike: 2021/05/17

        self.ERROR_MSG=''

        self.active_alarms=[] # Mike: 2021/05/17
        self.UnitAlarmInfo={}
        self.UnitAlarmList={}


        self.failure_map={}

        self.remote_commands_callback=None

        ### example: ActiveCarriers={
        ###              "123456": {"CarrierID": "123456", "CarrierLoc": "aaaa"},
        ###              "654321": {"CarrierID": "654321", "CarrierLoc": "bbbb"}
        ###          }
        self.ActiveCarriers={} # CarrierInfo*n

        ### example: self.ActiveTransfers={
        ###              "cmd1": {
        ###                  "CommandInfo": {"CommandID":"cmd1", "Priority":1},
        ###                  "TransferInfo": {"CarrierID": "123456", "CarrierLoc": "aaaa", "Dest": "LP1"},
        ###              "cmd2": {
        ###                  "CommandInfo": {"CommandID":"cmd2", "Priority":2},
        ###                  "TransferInfo": {"CarrierID": "111111", "CarrierLoc": "cccc", "Dest": "STORAGE"}}
        ###          }
        self.ActiveTransfers={} # TransferCommand*n

        ### example: ActiveZones={
        ###              "STORAGE": {"ZoneName": "STORAGE", "ZoneCapacity": 30},
        ###              "STORAGE2": {"ZoneName": "STORAGE2", "ZoneCapacity": 50}
        ###          }
        self.ActiveZones={} # ZoneData*n

        ### example: EnhancedCarriers={
        ###              "123456": {"CarrierID": "123456", "CarrierLoc": "aaaa", "CarrierZoneName": "STORAGE", "InstallTime": "2021042210132233", "CarrierState": 1},
        ###              "654321": {"CarrierID": "654321", "CarrierLoc": "bbbb", "CarrierZoneName": "STORAGE", "InstallTime": "2021042210151842", "CarrierState": 2}
        ###          }
        self.EnhancedCarriers={} # EnhancedCarrierInfo*n

        ### example: EnhancedTransfers={
        ###              "cmd1": {
        ###                  "TransferState": ,
        ###                  "CommandInfo": {"CommandID":"cmd1", "Priority":1},
        ###                  "TransferInfo": {"CarrierID": "123456", "CarrierLoc": "aaaa", "Dest": "LP1"}},
        ###              "cmd2": {
        ###                  "TransferState": ,
        ###                  "CommandInfo": {"CommandID":"cmd2", "Priority":2},
        ###                  "TransferInfo": {"CarrierID": "111111", "CarrierLoc": "cccc", "Dest": "STORAGE"}}
        ###          }
        self.EnhancedTransfers={} # EnhancedTranferCommand*n

        ### example: EnhancedActiveZones={
        ###              "STORAGE": {"ZoneName": "STORAGE", "ZoneCapacity": 30, "ZoneSize": 80, "ZoneType": 1},
        ###              "STORAGE2": {"ZoneName": "STORAGE2", "ZoneCapacity": 50, "ZoneSize": 80, "ZoneType": 2}
        ###          }
        self.EnhancedActiveZones={} # EnhancedZoneData*n

        self.Carriers=Carriers(self)
        self.Transfers=Transfers(self)
        self.Zones=Zones(self)

        ''' tmp sv, for events, not available '''
        self.CarrierID='' # A
        self.CarrierLoc='' # A
        self.CarrierState=0 # U2: wait_in=1, transfer=2, wait_out=3, completed=4, alternate=5
        self.CarrierZoneName='' # A
        self.CommandName='' # A
        self.CommandID='' # A
        self.CommandType='' # A
        self.Dest='' # A
        self.EmptyCarrier=0 # U2: empty=0, not empty=1
        self.ErrorID='' # A
        self.HandoffType=0 # U2: man=1, auto=2
        self.IDReadStatus=0 # U2: succ=0, fail=1, duplicate=2, mismatch=3
        self.InstallTime='' # A: TIME
        self.PortType='' # A: OP=output, BP=buffer, LP=loading
        self.Priority=0 # U2
        self.RecoveryOptions='' # A: blank, RETRY, ABORT
        self.ResultCode=0 # U2: succ=0, cancel=1, abort=2
        self.Source='' # A
        self.SCState=1 # U2: SC_init=1, paused=2, auto=3, pausing=4
        self.StockerCraneID='' # A
        self.StockerUnitID='' # A
        self.ShelfUnitID='' # A
        self.ShelfUnitState=0 # U2: AVAIL=1, PROHIBIT=2, PICKUP(Manual)=3, RESERVED(Manual)=4, RESERVED(AUTO)=5
        self.StockerUnitState=0 # U2
        self.TransferState=0 # U2: queued=1, transfering=2, paused=3, canceling=4, aborting=5
        self.ZoneCapacity=0 # U2
        self.LightGateState=0
        self.ZoneCarrierLoc=""
        self.ZoneCarrierID=""
        self.ZoneName='' # A
        self.ZoneSize=0 # U2
        self.ZoneType=0 # U2: shelf=1, port=2, other=3
        self.DeviceID=''
        self.ShelfState=1 # U2: AVAIL=1, PROHIBIT=2, PICKUP(Manual)=3, RESERVED(Manual)=4, RESERVED(AUTO)=5
        self.Remark=''
        self.ALTX=''
        self.ALID=''
        self.ALSV=''
        self.UnitType=''
        self.UnitID=''
        self.Level=''
        self.SubCode=''
        
        # Initialize UnitInfo for alarm reporting
        self.UnitInfo={'UnitID':'', 'UnitState':0}  # VID 72 - Unit Info

        # 儲位狀態映射
        self.shelf_state_mapping = {
            'Available': 1,
            'AVAIL': 1,
            'Prohibit': 2,
            'PROHIBIT': 2,
            'PickupManual': 3,
            'PICKUP': 3,
            'ReservedManual': 4,
            'RESERVED_MANUAL': 4,
            'ReservedAuto': 5,
            'RESERVED': 5,
            'RESERVED_AUTO': 5,
            'RESERVED(AUTO)':5,
            # 數值映射（以防傳入數值字串）
            '1': 1,
            '2': 2,
            '3': 3,
            '4': 4,
            '5': 5,
            1:1,
            2:2,
            3:3,
            4:4,
            5:5
        }

        self.CarrierInfo={'CarrierID':'', 'CarrierLoc':''} # CarrierID, CarrierLoc
        self.CommandInfo={'CommandID':'', 'Priority':0} # CommandID, Priority
        self.ShelfUnitInfo={'ShelfUnitID':self.ShelfUnitID, 'ShelfUnitState':self.ShelfUnitState} # ShelfUnitID, ShelfUnitState, CarrierID
        self.StockerUnitInfo={'StockerUnitID':self.StockerUnitID, 'StockerUnitState':self.StockerUnitState} # StockerUnitID, StockerUnitState
        self.TransferInfo={'CarrierID':self.CarrierID, 'CarrierLoc':self.CarrierLoc, 'Dest':self.Dest} # CarrierID, CarrierLoc, Dest
        self.ZoneData={'ZoneName':self.ZoneName, 'ZoneCapacity':self.ZoneCapacity, 'ZoneTotalSize':self.ZoneSize, 'ZoneType':self.ZoneType,'ZoneCarrierLoc':self.ZoneCarrierLoc,'ZoneCarrierID':self.ZoneCarrierID} # ZoneName, ZoneCapacity, ZoneTotalSize, ZoneType
        self.TransferCommand={'CommandInfo':self.CommandInfo, 'TransferInfo':self.TransferInfo} # CommandInfo, TransferInfo
        self.EnhancedCarrierInfo={'CarrierID':self.CarrierID, 'CarrierLoc':self.CarrierLoc, 'CarrierZoneName':self.CarrierZoneName, 'InstallTime':self.InstallTime, 'CarrierState':self.CarrierState} # CarrierID, CarrierLoc, CarrierZoneName, InstallTime, CarrierState
        self.EnhancedTransferCommand={'TransferState':self.TransferState, 'CommandInfo':self.CommandInfo, 'TransferInfo':self.TransferInfo} # TransferState, CommandInfo, TransferInfo
        self.EnhancedZoneData={'ZoneName':self.ZoneName, 'ZoneCapacity':self.ZoneCapacity, 'ZoneSize':self.ZoneSize, 'ZoneType':self.ZoneType} # ZoneName, ZoneCapacity, ZoneSize, ZoneType


        #####################################
        #     Status Variable Declaration
        #####################################
        ''' SV initial '''
        self.status_variables.update({
            GEM_MDLN: secsgem.StatusVariable(GEM_MDLN, "GEM_MDLN", "", secsgem.SecsVarString, False),
            GEM_SOFTREV: secsgem.StatusVariable(GEM_SOFTREV, "GEM_SOFTREV", "", secsgem.SecsVarString, False),
            SV_EqpName: secsgem.StatusVariable(SV_EqpName, "SV_EqpName", "", secsgem.SecsVarString, True),
            SV_SCState: secsgem.StatusVariable(SV_SCState, "SV_SCState", "", secsgem.SecsVarU2, True),
            SV_ActiveCarriers: secsgem.StatusVariable(SV_ActiveCarriers, "SV_ActiveCarriers", "", secsgem.SecsVarArray, True),
            SV_ActiveTransfers: secsgem.StatusVariable(SV_ActiveTransfers, "SV_ActiveTransfers", "", secsgem.SecsVarArray, True),
            SV_ActiveZones: secsgem.StatusVariable(SV_ActiveZones, "SV_ActiveZones", "", secsgem.SecsVarArray, True),
            SV_EnhancedCarriers: secsgem.StatusVariable(SV_EnhancedCarriers, "SV_EnhancedCarriers", "", secsgem.SecsVarArray, True),
            SV_EnhancedTransfers: secsgem.StatusVariable(SV_EnhancedTransfers, "SV_EnhancedTransfers", "", secsgem.SecsVarArray, True),
            SV_EnhancedActiveZones: secsgem.StatusVariable(SV_EnhancedActiveZones, "SV_EnhancedActiveZones", "", secsgem.SecsVarArray, True),
            SV_CarrierID: secsgem.StatusVariable(SV_CarrierID, "SV_CarrierID", "", secsgem.SecsVarString, True),
            SV_CarrierInfo: secsgem.StatusVariable(SV_CarrierInfo, "SV_CarrierInfo", "", secsgem.SecsVarList, True),
            SV_CarrierLoc: secsgem.StatusVariable(SV_CarrierLoc, "SV_CarrierLoc", "", secsgem.SecsVarString, True),
            SV_CarrierZoneName: secsgem.StatusVariable(SV_CarrierZoneName, "SV_CarrierZoneName", "", secsgem.SecsVarString, True),
            # SV_CommandName: secsgem.StatusVariable(SV_CommandName, "SV_CommandName", "", secsgem.SecsVarString, True),
            SV_CommandID: secsgem.StatusVariable(SV_CommandID, "SV_CommandID", "", secsgem.SecsVarString, True),
            SV_CommandInfo: secsgem.StatusVariable(SV_CommandInfo, "SV_CommandInfo", "", secsgem.SecsVarList, True),
            SV_CommandType: secsgem.StatusVariable(SV_CommandType, "SV_CommandType", "", secsgem.SecsVarString, True),
            SV_Dest: secsgem.StatusVariable(SV_Dest, "SV_Dest", "", secsgem.SecsVarString, True),
            SV_EmptyCarrier: secsgem.StatusVariable(SV_EmptyCarrier, "SV_EmptyCarrier", "", secsgem.SecsVarU2, True),
            SV_EnhancedCarrierInfo: secsgem.StatusVariable(SV_EnhancedCarrierInfo, "SV_EnhancedCarrierInfo", "", secsgem.SecsVarList, True),
            SV_EnhancedTransferCommand: secsgem.StatusVariable(SV_EnhancedTransferCommand, "SV_EnhancedTransferCommand", "", secsgem.SecsVarList, True),
            SV_EnhancedZoneData: secsgem.StatusVariable(SV_EnhancedZoneData, "SV_EnhancedZoneData", "", secsgem.SecsVarList, True),
            SV_ErrorID: secsgem.StatusVariable(SV_ErrorID, "SV_ErrorID", "", secsgem.SecsVarString, True),
            SV_HandoffType: secsgem.StatusVariable(SV_HandoffType, "SV_HandoffType", "", secsgem.SecsVarU2, True),
            SV_IDReadStatus: secsgem.StatusVariable(SV_IDReadStatus, "SV_IDReadStatus", "", secsgem.SecsVarU2, True),
            SV_InstallTime: secsgem.StatusVariable(SV_InstallTime, "SV_InstallTime", "", secsgem.SecsVarString, True),
            SV_PortType: secsgem.StatusVariable(SV_PortType, "SV_PortType", "", secsgem.SecsVarString, True),
            SV_Priority: secsgem.StatusVariable(SV_Priority, "SV_Priority", "", secsgem.SecsVarU2, True),
            SV_RecoveryOptions: secsgem.StatusVariable(SV_RecoveryOptions, "SV_RecoveryOptions", "", secsgem.SecsVarString, True),
            SV_ResultCode: secsgem.StatusVariable(SV_ResultCode, "SV_ResultCode", "", secsgem.SecsVarU2, True),
            SV_Source: secsgem.StatusVariable(SV_Source, "SV_Source", "", secsgem.SecsVarString, True),
            SV_StockerCraneID: secsgem.StatusVariable(SV_StockerCraneID, "SV_StockerCraneID", "", secsgem.SecsVarString, True),
            SV_StockerUnitID: secsgem.StatusVariable(SV_StockerUnitID, "SV_StockerUnitID", "", secsgem.SecsVarString, True),
            SV_ShelfUnitID: secsgem.StatusVariable(SV_ShelfUnitID, "SV_ShelfUnitID", "", secsgem.SecsVarString, True),
                
            SV_StockerUnitInfo: secsgem.StatusVariable(SV_StockerUnitInfo, "SV_StockerUnitInfo", "", secsgem.SecsVarList, True),
            SV_ShelfUnitInfo: secsgem.StatusVariable(SV_ShelfUnitInfo, "SV_ShelfUnitInfo", "", secsgem.SecsVarList, True),
            SV_StockerUnitState: secsgem.StatusVariable(SV_StockerUnitState, "SV_StockerUnitState", "", secsgem.SecsVarU2, True),
            SV_TransferCommand: secsgem.StatusVariable(SV_TransferCommand, "SV_TransferCommand", "", secsgem.SecsVarList, True),
            SV_TransferInfo: secsgem.StatusVariable(SV_TransferInfo, "SV_TransferInfo", "", secsgem.SecsVarList, True),
            SV_TransferState: secsgem.StatusVariable(SV_TransferState, "SV_TransferState", "", secsgem.SecsVarU2, True),
            SV_ZoneCapacity: secsgem.StatusVariable(SV_ZoneCapacity, "SV_ZoneCapacity", "", secsgem.SecsVarU2, True),
            SV_ZoneData: secsgem.StatusVariable(SV_ZoneData, "SV_ZoneData", "", secsgem.SecsVarList, True),
            SV_ZoneName: secsgem.StatusVariable(SV_ZoneName, "SV_ZoneName", "", secsgem.SecsVarString, True),
            SV_ZoneSize: secsgem.StatusVariable(SV_ZoneSize, "SV_ZoneSize", "", secsgem.SecsVarU2, True),
            SV_ZoneType: secsgem.StatusVariable(SV_ZoneType, "SV_ZoneType", "", secsgem.SecsVarU2, True),
            SV_CarrierLocations: secsgem.StatusVariable(SV_CarrierLocations, "SV_CarrierLocations", "", secsgem.SecsVarList, True),
            SV_CarrierLocation: secsgem.StatusVariable(SV_CarrierLocation, "SV_CarrierLocation", "", secsgem.SecsVarList, True),
            SV_DeviceID: secsgem.StatusVariable(SV_DeviceID, "SV_DeviceID", "", secsgem.SecsVarString, True),
            SV_ALID: secsgem.StatusVariable(SV_ALID, "SV_ALID", "", secsgem.SecsVarString, True),
            SV_ALTX: secsgem.StatusVariable(SV_ALTX, "SV_ALTX", "", secsgem.SecsVarString, True), # Mike: 2021/11/08
            SV_ALSV: secsgem.StatusVariable(SV_ALSV, "SV_ALSV", "", secsgem.SecsVarString, True), # Mike: 2021/11/08
            SV_AlarmsSetDescription: secsgem.StatusVariable(SV_AlarmsSetDescription, "SV_AlarmsSetDescription", "", secsgem.SecsVarList, True),
            SV_UnitType: secsgem.StatusVariable(SV_UnitType, "SV_UnitType", "", secsgem.SecsVarString, True), # Mike: 2021/11/29
            SV_UnitID: secsgem.StatusVariable(SV_UnitID, "SV_UnitID", "", secsgem.SecsVarString, True), # Mike: 2021/11/29
            SV_Level: secsgem.StatusVariable(SV_Level, "SV_Level", "", secsgem.SecsVarString, True), # Mike: 2021/12/01
            SV_SubCode: secsgem.StatusVariable(SV_SubCode, "SV_SubCode", "", secsgem.SecsVarString, True), #Chi 2022/06/17
            SV_UnitAlarmList: secsgem.StatusVariable(SV_UnitAlarmList, "SV_UnitAlarmList", "", secsgem.SecsVarArray, True),
            SV_UnitAlarmInfo: secsgem.StatusVariable(SV_UnitAlarmInfo, "SV_UnitAlarmInfo", "", secsgem.SecsVarList, True),
            SV_UnitInfo: secsgem.StatusVariable(SV_UnitInfo, "SV_UnitInfo", "", secsgem.SecsVarList, True),
            SV_ShelfState: secsgem.StatusVariable(SV_ShelfState, "SV_ShelfState", "", secsgem.SecsVarU2, True),
            SV_LightGateState: secsgem.StatusVariable(SV_LightGateState, "SV_LightGateState", "", secsgem.SecsVarU2, True),  # VID 207: Light Gate State per specification
            
        })
        self.status_variables[GEM_MDLN].value=self.MDLN
        self.status_variables[GEM_SOFTREV].value=self.SOFTREV

        #####################################
        #  Equipment Constants Declaration
        #####################################
        ''' EC initial '''
        self.equipment_constants.update({
            61: secsgem.EquipmentConstant(61, "Equipment_Name", "Erack", "", "Erack", "", secsgem.SecsVarString, False),
        })

        #####################################
        #       Report Declaration
        #####################################
        ''' Report initial '''
        for ALID, DATA in AlarmTable.items():
            if DATA['report']:
                self.registered_reports.update({
                    ALID+500000: secsgem.CollectionEventReport(ALID+500000, DATA['report']),
                })

        self.registered_reports.update({
            GEM_EQP_OFFLINE+5000: secsgem.CollectionEventReport(GEM_EQP_OFFLINE+5000, [SV_EqpName]),#OffLineModeChange Report
            GEM_CONTROL_STATE_LOCAL+5000: secsgem.CollectionEventReport(GEM_CONTROL_STATE_LOCAL+5000,[GEM_CONTROL_STATE]),#OnLineLocal ModeChange Report
            GEM_CONTROL_STATE_REMOTE+5000: secsgem.CollectionEventReport(GEM_CONTROL_STATE_REMOTE+5000, [SV_EqpName]), # OnLineRemoteModeChange Report
            # Common Report ID 2 for SC events according to specification
            # 2: secsgem.CollectionEventReport(2, [SV_EqpName]),  # Common Report for SC events - 修正為 SV_EqpName
                # OnLineRemoteModeChange
            # SC STATE TRANSITION EVENTS - 修正為使用 SV_EqpName
            SCAutoCompleted+5000: secsgem.CollectionEventReport(SCAutoCompleted+5000, [SV_EqpName]),#SCAutoCompleted Report
            SCAutoInitiated+5000: secsgem.CollectionEventReport(SCAutoInitiated+5000, [SV_EqpName]),#SCAutoInitiated Report
            SCPauseCompleted+5000: secsgem.CollectionEventReport(SCPauseCompleted+5000, [SV_EqpName]),#SCPauseCompleted Report
            SCPaused+5000: secsgem.CollectionEventReport(SCPaused+5000, [SV_EqpName]),#SCPaused Report 
            SCPauseInitiated+5000: secsgem.CollectionEventReport(SCPauseInitiated+5000, [SV_EqpName]),#SCPauseInitiated Report
            
           
            # TRANSFER COMMAND STATE TRANSITION EVENTS
            TransferAbortCompleted+5000: secsgem.CollectionEventReport(TransferAbortCompleted+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferAbortFailed+5000: secsgem.CollectionEventReport(TransferAbortFailed+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferAbortInitiated+5000: secsgem.CollectionEventReport(TransferAbortInitiated+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferCancelCompleted+5000: secsgem.CollectionEventReport(TransferCancelCompleted+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferCancelFailed+5000: secsgem.CollectionEventReport(TransferCancelFailed+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferCancelInitiated+5000: secsgem.CollectionEventReport(TransferCancelInitiated+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferCompleted+5000: secsgem.CollectionEventReport(TransferCompleted+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_ResultCode, SV_CarrierZoneName]),
            TransferInitiated+5000: secsgem.CollectionEventReport(TransferInitiated+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_Dest]),
            TransferPaused+5000: secsgem.CollectionEventReport(TransferPaused+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            TransferResumed+5000: secsgem.CollectionEventReport(TransferResumed+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            # STOCKER CARRIER STATE TRANSITION EVENTS
            CarrierInstallCompleted+5000: secsgem.CollectionEventReport(CarrierInstallCompleted+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            CarrierRemoveCompleted+5000: secsgem.CollectionEventReport(CarrierRemoveCompleted+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            CarrierRemoved+5000: secsgem.CollectionEventReport(CarrierRemoved+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_HandoffType, SV_PortType]),
            CarrierResumed+5000: secsgem.CollectionEventReport(CarrierResumed+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_Dest]),
            CarrierStored+5000: secsgem.CollectionEventReport(CarrierStored+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_HandoffType, SV_PortType]),
            CarrierStoredAlt+5000: secsgem.CollectionEventReport(CarrierStoredAlt+5000, [SV_CommandID, SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_Dest]),
            CarrierTransferring+5000: secsgem.CollectionEventReport(CarrierTransferring+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            CarrierWaitIn+5000: secsgem.CollectionEventReport(CarrierWaitIn+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            CarrierWaitOut+5000: secsgem.CollectionEventReport(CarrierWaitOut+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName, SV_PortType]),
            ZoneCapacityChange+5000: secsgem.CollectionEventReport(ZoneCapacityChange+5000, [SV_ZoneData]),
            # STOCKER CRANE STATE TRANSITION EVENTS
            CraneActive+5000: secsgem.CollectionEventReport(CraneActive+5000, [SV_CommandID, SV_StockerCraneID]),
            CraneIdle+5000: secsgem.CollectionEventReport(CraneIdle+5000, [SV_CommandID, SV_StockerCraneID]),
            # NON-TRANSITION EVENTS
            CarrierIDRead+5000: secsgem.CollectionEventReport(CarrierIDRead+5000, [SV_CarrierID, SV_CarrierLoc, SV_IDReadStatus]),
            QueryLotID+5000: secsgem.CollectionEventReport(QueryLotID+5000, [SV_CarrierID]),
            CarrierLocateCompleted+5000: secsgem.CollectionEventReport(CarrierLocateCompleted+5000, [SV_CarrierID, SV_CarrierLoc, SV_CarrierZoneName]),
            IDReadError+5000: secsgem.CollectionEventReport(IDReadError+5000, [SV_CarrierID, SV_CarrierLoc, SV_IDReadStatus]),
            OperatorInitiatedAction+5000: secsgem.CollectionEventReport(OperatorInitiatedAction+5000, [SV_CommandID, SV_CommandType, SV_CarrierID, SV_Source, SV_Dest, SV_Priority]),
            DeviceOnline+5000: secsgem.CollectionEventReport(DeviceOnline+5000, [SV_DeviceID]),
            DeviceOffline+5000: secsgem.CollectionEventReport(DeviceOffline+5000, [SV_DeviceID]),
            
            # ALARM SET/CLEARED REPORTS - Based on requirement document
            # AlarmSet Report: CEID 52, RPTID 200, VID: 54 (Carrier ID), 56 (Carrier Loc), 81 (AlarmID), 82 (AlarmText), 72 (Unit Info)
            AlarmSet+5000: secsgem.CollectionEventReport(AlarmSet+5000, [SV_CarrierID, SV_CarrierLoc, SV_ALID, SV_ALTX, SV_UnitInfo]),
            # AlarmCleared Report: CEID 51, RPTID 201, VID: 54 (Carrier ID), 56 (Carrier Loc), 81 (AlarmID), 82 (AlarmText), 72 (Unit Info)
            AlarmCleared+5000: secsgem.CollectionEventReport(AlarmCleared+5000, [SV_CarrierID, SV_CarrierLoc, SV_ALID, SV_ALTX, SV_UnitInfo]),
            
            # UNIT ALARM SET/CLEARED REPORTS - Based on requirement document
            # UnitAlarmSet Report: CEID 503, RPTID 31, VID: 83 (Unit ID), 81 (Alarm ID), 82 (Alarm Text)
            UnitAlarmSet+5000: secsgem.CollectionEventReport(UnitAlarmSet+5000, [SV_UnitID, SV_ALID, SV_ALTX]),
            UnitAlarmCleared+5000: secsgem.CollectionEventReport(UnitAlarmCleared+5000, [SV_UnitID, SV_ALID, SV_ALTX]),
            # UnitAlarmCleared Report: CEID 504, RPTID 31, VID: 83 (Unit ID), 81 (Alarm ID), 82 (Alarm Text)
            # Note: Both UnitAlarmSet and UnitAlarmCleared use the same RPTID 31
            
            # ShelfStatusChange Report: CEID 4, RPTID 205, VID: 172 (ZoneData)SV_CarrierLocation
            # ShelfStatusChange+5000: secsgem.CollectionEventReport(ShelfStatusChange+5000, [SV_CarrierLoc,SV_CarrierID,SV_ShelfState]),
            ShelfStatusChange+5000: secsgem.CollectionEventReport(ShelfStatusChange+5000, [SV_CarrierLocation]),
            # Light Gate Event Reports
            LightGateStateChanged+5000: secsgem.CollectionEventReport(LightGateStateChanged+5000, [SV_CarrierZoneName,SV_LightGateState]),
        })


        #####################################
        #       Event Declaration/Link
        #####################################
        ''' Report link initial'''
        for ALID, DATA in AlarmTable.items():
            if DATA['report']:
                self.registered_collection_events.update({
                    ALID+100000: secsgem.CollectionEventLink(ALID+100000, [ALID+500000]),
                    ALID+200000: secsgem.CollectionEventLink(ALID+200000, [ALID+500000]),
                })
                self.registered_collection_events[ALID+100000].enabled=True
                self.registered_collection_events[ALID+200000].enabled=True
            else:
                self.registered_collection_events.update({
                    ALID+100000: secsgem.CollectionEventLink(ALID+100000, [ALID+500000]),
                    ALID+200000: secsgem.CollectionEventLink(ALID+200000, [ALID+500000]),
                })
                self.registered_collection_events[ALID+100000].enabled=True
                self.registered_collection_events[ALID+200000].enabled=True

        self.registered_collection_events.update({
            GEM_EQP_OFFLINE: secsgem.CollectionEventLink(GEM_EQP_OFFLINE, [GEM_EQP_OFFLINE+5000]),
            GEM_CONTROL_STATE_REMOTE: secsgem.CollectionEventLink(GEM_CONTROL_STATE_REMOTE, [GEM_CONTROL_STATE_REMOTE+5000]),
            GEM_CONTROL_STATE_LOCAL:secsgem.CollectionEventLink(GEM_CONTROL_STATE_LOCAL, [GEM_CONTROL_STATE_LOCAL+5000]),
            # SC STATE TRANSITION EVENTS - Use RPTID 2 according to specification
            SCAutoCompleted: secsgem.CollectionEventLink(SCAutoCompleted, [SCAutoCompleted+5000]),
            SCAutoInitiated: secsgem.CollectionEventLink(SCAutoInitiated, [SCAutoInitiated+5000]),
            SCPauseCompleted: secsgem.CollectionEventLink(SCPauseCompleted, [SCPauseCompleted+5000]),
            SCPaused: secsgem.CollectionEventLink(SCPaused, [SCPaused+5000]),
            SCPauseInitiated: secsgem.CollectionEventLink(SCPauseInitiated, [SCPauseInitiated+5000]),

            # TRANSFER COMMAND STATE TRANSITION EVENTS
            TransferAbortCompleted: secsgem.CollectionEventLink(TransferAbortCompleted, [TransferAbortCompleted+5000]),
            TransferAbortFailed: secsgem.CollectionEventLink(TransferAbortFailed, [TransferAbortFailed+5000]),
            TransferAbortInitiated: secsgem.CollectionEventLink(TransferAbortInitiated, [TransferAbortInitiated+5000]),
            TransferCancelCompleted: secsgem.CollectionEventLink(TransferCancelCompleted, [TransferCancelCompleted+5000]),
            TransferCancelFailed: secsgem.CollectionEventLink(TransferCancelFailed, [TransferCancelFailed+5000]),
            TransferCancelInitiated: secsgem.CollectionEventLink(TransferCancelInitiated, [TransferCancelInitiated+5000]),
            TransferCompleted: secsgem.CollectionEventLink(TransferCompleted, [TransferCompleted+5000]),
            TransferInitiated: secsgem.CollectionEventLink(TransferInitiated, [TransferInitiated+5000]),
            TransferPaused: secsgem.CollectionEventLink(TransferPaused, [TransferPaused+5000]),
            TransferResumed: secsgem.CollectionEventLink(TransferResumed, [TransferResumed+5000]),

            # STOCKER CARRIER STATE TRANSITION EVENTS
            CarrierInstallCompleted: secsgem.CollectionEventLink(CarrierInstallCompleted, [CarrierInstallCompleted+5000]),
            CarrierRemoveCompleted: secsgem.CollectionEventLink(CarrierRemoveCompleted, [CarrierRemoveCompleted+5000]),
            CarrierRemoved: secsgem.CollectionEventLink(CarrierRemoved, [CarrierRemoved+5000]),
            CarrierResumed: secsgem.CollectionEventLink(CarrierResumed, [CarrierResumed+5000]),
            CarrierStored: secsgem.CollectionEventLink(CarrierStored, [CarrierStored+5000]),
            CarrierStoredAlt: secsgem.CollectionEventLink(CarrierStoredAlt, [CarrierStoredAlt+5000]),
            CarrierTransferring: secsgem.CollectionEventLink(CarrierTransferring, [CarrierTransferring+5000]),
            CarrierWaitIn: secsgem.CollectionEventLink(CarrierWaitIn, [CarrierWaitIn+5000]),
            CarrierWaitOut: secsgem.CollectionEventLink(CarrierWaitOut, [CarrierWaitOut+5000]),
            ZoneCapacityChange: secsgem.CollectionEventLink(ZoneCapacityChange, [ZoneCapacityChange+5000]),

            # STOCKER CRANE STATE TRANSITION EVENTS
            CraneActive: secsgem.CollectionEventLink(CraneActive, [CraneActive+5000]),
            CraneIdle: secsgem.CollectionEventLink(CraneIdle, [CraneIdle+5000]),

            # NON-TRANSITION EVENTS
            CarrierIDRead: secsgem.CollectionEventLink(CarrierIDRead, [CarrierIDRead+5000]),
            QueryLotID: secsgem.CollectionEventLink(QueryLotID, [QueryLotID+5000]),
            CarrierLocateCompleted: secsgem.CollectionEventLink(CarrierLocateCompleted, [CarrierLocateCompleted+5000]),
            IDReadError: secsgem.CollectionEventLink(IDReadError, [IDReadError+5000]),
            OperatorInitiatedAction: secsgem.CollectionEventLink(OperatorInitiatedAction, [OperatorInitiatedAction+5000]),
            DeviceOnline: secsgem.CollectionEventLink(DeviceOnline, [DeviceOnline+5000]),
            DeviceOffline: secsgem.CollectionEventLink(DeviceOffline, [DeviceOffline+5000]),
            
            # ALARM SET/CLEARED EVENT LINKS - Based on requirement document
            # AlarmSet uses CEID 52, AlarmCleared uses CEID 51, linked to their respective reports
            AlarmSet: secsgem.CollectionEventLink(AlarmSet, [AlarmSet+5000]),  # CEID 52 -> RPTID 200
            AlarmCleared: secsgem.CollectionEventLink(AlarmCleared, [AlarmCleared+5000]),  # CEID 51 -> RPTID 201
            
            # UNIT ALARM SET/CLEARED EVENT LINKS - Based on requirement document
            # UnitAlarmSet uses CEID 503, UnitAlarmCleared uses CEID 504, both linked to RPTID 31
            UnitAlarmSet: secsgem.CollectionEventLink(UnitAlarmSet, [UnitAlarmSet+5000]),  # CEID 503 -> RPTID 31
            UnitAlarmCleared: secsgem.CollectionEventLink(UnitAlarmCleared, [UnitAlarmCleared+5000]),  # CEID 504 -> RPTID 31
            
            # ShelfStatusChange EVENT LINK - Based on requirement document
            # ShelfStatusChange uses CEID 4, linked to RPTID 205
            ShelfStatusChange: secsgem.CollectionEventLink(ShelfStatusChange, [ShelfStatusChange+5000]),  # CEID 4 -> RPTID 205
             # Light Gate Event Links
            LightGateStateChanged: secsgem.CollectionEventLink(LightGateStateChanged, [LightGateStateChanged+5000]),
        })

        self.registered_collection_events[GEM_EQP_OFFLINE].enabled = True
        self.registered_collection_events[GEM_CONTROL_STATE_REMOTE].enabled = True
        self.registered_collection_events[GEM_CONTROL_STATE_LOCAL].enabled = True
        self.registered_collection_events[SCAutoCompleted].enabled=True
        self.registered_collection_events[SCAutoInitiated].enabled=True
        self.registered_collection_events[SCPauseCompleted].enabled=True
        self.registered_collection_events[SCPaused].enabled=True
        self.registered_collection_events[SCPauseInitiated].enabled=True
        
        self.registered_collection_events[TransferAbortCompleted].enabled=True
        self.registered_collection_events[TransferAbortFailed].enabled=True
        self.registered_collection_events[TransferAbortInitiated].enabled=True
        self.registered_collection_events[TransferCancelCompleted].enabled=True
        self.registered_collection_events[TransferCancelFailed].enabled=True
        self.registered_collection_events[TransferCancelInitiated].enabled=True
        self.registered_collection_events[TransferCompleted].enabled=True
        self.registered_collection_events[TransferInitiated].enabled=True
        self.registered_collection_events[TransferPaused].enabled=True
        self.registered_collection_events[TransferResumed].enabled=True

        self.registered_collection_events[CarrierInstallCompleted].enabled=True
        self.registered_collection_events[CarrierRemoveCompleted].enabled=True
        self.registered_collection_events[CarrierRemoved].enabled=True
        self.registered_collection_events[CarrierResumed].enabled=True
        self.registered_collection_events[CarrierStored].enabled=True
        self.registered_collection_events[CarrierStoredAlt].enabled=True
        self.registered_collection_events[CarrierTransferring].enabled=True
        self.registered_collection_events[CarrierWaitIn].enabled=True
        self.registered_collection_events[CarrierWaitOut].enabled=True
        self.registered_collection_events[ZoneCapacityChange].enabled=True

        self.registered_collection_events[CraneActive].enabled=True
        self.registered_collection_events[CraneIdle].enabled=True

        self.registered_collection_events[CarrierIDRead].enabled=True
        self.registered_collection_events[QueryLotID].enabled=True
        self.registered_collection_events[CarrierLocateCompleted].enabled=True
        self.registered_collection_events[IDReadError].enabled=True
        self.registered_collection_events[OperatorInitiatedAction].enabled=True
        self.registered_collection_events[DeviceOnline].enabled=True
        self.registered_collection_events[DeviceOffline].enabled=True

        self.registered_collection_events[DeviceOnline].enabled=True
        self.registered_collection_events[DeviceOffline].enabled=True
        
        # Enable AlarmSet and AlarmCleared events
        self.registered_collection_events[AlarmSet].enabled=True
        self.registered_collection_events[AlarmCleared].enabled=True
        
        # Enable UnitAlarmSet and UnitAlarmCleared events
        self.registered_collection_events[UnitAlarmSet].enabled=True
        self.registered_collection_events[UnitAlarmCleared].enabled=True
        
        # Enable ShelfStatusChange event
        self.registered_collection_events[ShelfStatusChange].enabled=True

         # Enable Light Gate Events
        # self.registered_collection_events[LightGateTriggered].enabled=True
        # self.registered_collection_events[LightGateReleased].enabled=True
        self.registered_collection_events[LightGateStateChanged].enabled=True

        #####################################
        #    Stream Function Registration
        #####################################
        # Register  Terminal Display function
        self.register_stream_function(10, 3, self._on_s10f3)


        #####################################
        #         Alarm Declaration
        #####################################
        ''' Alarm initial '''
        for ALID, DATA in AlarmTable.items():
            self.alarms.update({
                #alid: secsgem.Alarm((alid), "name", "text", secsgem.ALCD.PERSONAL_SAFETY | secsgem.ALCD.EQUIPMENT_SAFETY, set_ce, clear_ce),
                ALID: secsgem.Alarm((ALID), DATA['text'], DATA['text'], secsgem.ALCD.PERSONAL_SAFETY | secsgem.ALCD.EQUIPMENT_SAFETY, ALID+100000, ALID+200000,UnitID=""),
            })
            self.alarms[ALID].enabled=True


        #####################################
        #     Remote Command Declaration
        #####################################
        ''' Remote command '''
        self.remote_commands.clear()

        ## 
        self.remote_commands.update({
            "ABORT": secsgem.RemoteCommand("ABORT", "abort command", ["COMMANDID"], None),
            "ASSOCIATE": secsgem.RemoteCommand("ASSOCIATE", "associate command", ["CARRIERID", "CARRIERLOC", "ASSOCIATEDATA"], None), # Mike: 2020/05/27
            "BINDING": secsgem.RemoteCommand("BINDING", "binding command", ["CARRIERID", "LOTID", "NEXTSTEP", "EQLIST", "PRIORITY"], None), # Mike: 2020/05/27
            "CANCEL": secsgem.RemoteCommand("CANCEL", "cancel command", ["COMMANDID"], None),
            "INSTALL_CST": secsgem.RemoteCommand("INSTALL_CST", "install command", ["CARRIERID", "CARRIERLOC","SHELFSTATE","TEXT"], None),
            "INSTALL": secsgem.RemoteCommand("INSTALL", "install command", ["CARRIERID", "CARRIERLOC"], None),
            "SCAN": secsgem.RemoteCommand("SCAN", "scan command", ["CARRIERID","CARRIERLOC"],None),
            "INFOUPDATE": secsgem.RemoteCommand("INFOUPDATE", "in foup date command", ["CARRIERID"], None, ["*"]), # Mike: 2021/08/11
            "INFOUPDATEBYRACK": secsgem.RemoteCommand("INFOUPDATEBYRACK", "in foup date command", ["ERACKID"], None, ["*"]), # 2024/04/18 For sj by erack update info
            "LOCATE": secsgem.RemoteCommand("LOCATE", "locate command", ["CARRIERID"], None),
            "LOCSTATECHG": secsgem.RemoteCommand("LOCSTATECHG", "shelf state change command", ["SHELFID", "SHELFSTATE","REMARK"], None),
            "PAUSE": secsgem.RemoteCommand("PAUSE", "pause command", [], None),
            "REMOVE": secsgem.RemoteCommand("REMOVE", "remove command", ["CARRIERID"], None),
            "RESUME": secsgem.RemoteCommand("RESUME", "resume command", [], None),
            "RETRY": secsgem.RemoteCommand("RETRY", "retry command", ["ERRORID"], None),
            "PICKUPAUTH": secsgem.RemoteCommand("PICKUPAUTH", "pickup auth command", ["SHELFID"], None),
            "RESERVED": secsgem.RemoteCommand("RESERVED", "reserved command", ["SHELFID"], None),
            "DISABLESHELF": secsgem.RemoteCommand("DISABLESHELF", "disableshelf command", ["SHELFID"], None),
            "ENABLESHELF": secsgem.RemoteCommand("ENABLESHELF", "enableshelf command", ["SHELFID"], None),
            "CARRIERUPDATE":secsgem.RemoteCommand("CARRIERUPDATE", "carrierupdate command", ["CARRIERID","LOT_ID"], None),
            "GRATINGCMD":secsgem.RemoteCommand("GRATINGCMD", "gratingcmd command", ["ZONEID"], None,["*"])
        })


        #####################################
        # Enhanced Remote Command Declaration
        #####################################
        ''' Enhance Remote command '''
        self.enhance_remote_commands.clear()

        self.enhance_remote_commands.update({
            "TRANSFER": secsgem.RemoteCommand("TRANSFER", "transfer command", {"COMMANDINFO":["COMMANDID", "PRIORITY"], "TRANSFERINFO":["CARRIERID", "SOURCE", "DEST"]}, None),
        })

        #####################################
        # Force Override RPTID 2 Definition
        #####################################
        # Ensure RPTID 2 contains GEM_MDLN for SCPauseCompleted according to specification
        # self.registered_reports[2] = secsgem.CollectionEventReport(2, [GEM_MDLN])
        
        #####################################
        #          Control State 
        #####################################
        ''' SCState '''
        self.State=Fysom({
            'initial': "none",
            'events': [
                {'name': 'initial_done', 'src': 'SC_INIT', 'dst': 'PAUSED'},  # 2
                {'name': 'resume', 'src': ['PAUSED', 'PAUSING'], 'dst': 'AUTO'},  # 3, 6
                {'name': 'pause', 'src': 'AUTO', 'dst': 'PAUSING'},  # 4
                {'name': 'pause_completed', 'src': 'PAUSING', 'dst': 'PAUSED'},  # 5
            ],
            'callbacks': {
                'onSC_INIT': self._on_SC_state_SC_INIT,  # 
                'onPAUSED': self._on_SC_state_PAUSED,  # 
                'onAUTO': self._on_SC_state_AUTO,  # 
                'onPAUSING': self._on_SC_state_PAUSING,  # 
                'onbeforeinitial_done': self._on_SC_state_initial_done,  # 2, send collection event (SCPaused)
                'onbeforeresume': self._on_SC_state_resume,  # 3, 6, send collection event (SCAutoCompleted)
                'onbeforepause': self._on_SC_state_pause,  # 4, send collection event (SCPauseInitiated)
                'onbeforepause_completed': self._on_SC_state_pause_completed,  # 5, send collection event (SCPauseCompleted)
            },
            'autoforward': [
                {'src': 'none', 'dst': 'SC_INIT'},  # 1
            ]
        })


    #####################################
    #       Variable Callback
    #####################################
    def on_sv_value_request(self, svid, sv):
        if sv.svid == SV_SCState:
            value=self.SCState
            return sv.value_type(value)
        elif sv.svid == SV_EqpName:
            value=self.MDLN
            return sv.value_type(value)
        elif sv.svid == SV_EnhancedCarriers:
            L_EnhancedCarriers=[]
            for key, EnhancedCarrier in self.Carriers.Data.items():
                # Ensure all values are converted to appropriate SECS data types
                carrier_id = str(EnhancedCarrier.CarrierID) if EnhancedCarrier.CarrierID else ""
                carrier_loc = str(EnhancedCarrier.CarrierLoc) if EnhancedCarrier.CarrierLoc else ""
                # Handle CarrierZoneName properly - it might be an object or string
                if EnhancedCarrier.CarrierZoneName:
                    if hasattr(EnhancedCarrier.CarrierZoneName, 'ZoneName'):
                        carrier_zone_name = str(EnhancedCarrier.CarrierZoneName.ZoneName)
                    else:
                        carrier_zone_name = str(EnhancedCarrier.CarrierZoneName)
                else:
                    carrier_zone_name = ""
                install_time = str(EnhancedCarrier.InstallTime) if EnhancedCarrier.InstallTime else ""
                carrier_state = int(EnhancedCarrier.CarrierState) if EnhancedCarrier.CarrierState is not None else 0
                
                EnhancedCarrierInfo_n=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.CARRIERZONENAME, DI.INSTALLTIME, DI.CARRIERSTATE], [carrier_id, carrier_loc, carrier_zone_name, install_time, carrier_state])
                L_EnhancedCarriers.append(EnhancedCarrierInfo_n)
            ret=secsgem.SecsVarArray(DI.ENHANCEDCARRIERSUNIT, L_EnhancedCarriers)
            return ret
        elif sv.svid == SV_EnhancedTransfers:
            L_EnhancedTransfers=[]
            for key, EnhancedTransfer in self.Transfers.Data.items():
                # Ensure all transfer data are converted to appropriate SECS data types
                command_id = str(EnhancedTransfer.CommandID) if EnhancedTransfer.CommandID else ""
                priority = int(EnhancedTransfer.Priority) if EnhancedTransfer.Priority is not None else 0
                CommandInfo=secsgem.SecsVarList([DI.COMMANDID, DI.PRIORITY], [command_id, priority])
                
                carrier_id = str(EnhancedTransfer.CarrierID) if EnhancedTransfer.CarrierID else ""
                carrier_loc = str(EnhancedTransfer.CarrierLoc) if EnhancedTransfer.CarrierLoc else ""
                dest = str(EnhancedTransfer.Dest) if EnhancedTransfer.Dest else ""
                TransferInfo=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.DEST], [carrier_id, carrier_loc, dest])
                
                transfer_state = int(EnhancedTransfer.TransferState) if EnhancedTransfer.TransferState is not None else 0
                EnhancedTransferCommand_n=secsgem.SecsVarList([DI.TRANSFERSTATE, DI.COMMANDINFO, DI.TRANSFERINFO], [transfer_state, CommandInfo, TransferInfo])
                L_EnhancedTransfers.append(EnhancedTransferCommand_n)
            ret=secsgem.SecsVarArray(DI.ENHANCEDTRANSFERSUNIT, L_EnhancedTransfers)
            return ret
        elif sv.svid == SV_EnhancedActiveZones:
            L_EnhancedActiveZones=[]
            for key, EnhancedActiveZone in self.Zones.Data.items():
                L_StockerUnitInfo=[]
                for key,ShelfUnitInfo in EnhancedActiveZone.ShelfUnit.items():
                    # Ensure all shelf unit data are converted to appropriate SECS data types
                    shelf_unit_id = str(ShelfUnitInfo['ShelfUnitID']) if ShelfUnitInfo.get('ShelfUnitID') else ""
                    shelf_unit_state = int(ShelfUnitInfo['ShelfUnitState']) if ShelfUnitInfo.get('ShelfUnitState') is not None else 0
                    shelf_carrier_id = str(ShelfUnitInfo['CarrierID']) if ShelfUnitInfo.get('CarrierID') else ""
                    StokerUnitInfo_n=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE, DI.CARRIERID], [shelf_unit_id, shelf_unit_state, shelf_carrier_id])
                    L_StockerUnitInfo.append(StokerUnitInfo_n)
                # for key, StockerUnitInfo in EnhancedActiveZone.StockerUnit.items():
                #     StokerUnitInfo_n=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE, DI.CARRIERID], [StockerUnitInfo['StockerUnitID'], StockerUnitInfo['StockerUnitState'], StockerUnitInfo['CarrierID']])
                #     L_StockerUnitInfo.append(StokerUnitInfo_n)
                A_StockerUnitInfo=secsgem.SecsVarArray(DI.STOCKERUNITINFO, L_StockerUnitInfo)
                
                # Ensure all zone data are converted to appropriate SECS data types  
                zone_name = str(EnhancedActiveZone.ZoneName) if EnhancedActiveZone.ZoneName else ""
                zone_capacity = int(EnhancedActiveZone.ZoneCapacity) if EnhancedActiveZone.ZoneCapacity is not None else 0
                zone_size = int(EnhancedActiveZone.ZoneSize) if EnhancedActiveZone.ZoneSize is not None else 0
                zone_type = int(EnhancedActiveZone.ZoneType) if EnhancedActiveZone.ZoneType is not None else 0
                EnhancedZoneData_n=secsgem.SecsVarList([DI.ZONENAME, DI.ZONECAPACITY, DI.ZONESIZE, DI.ZONETYPE,DI.STOCKERUNIT], [zone_name, zone_capacity, zone_size, zone_type, A_StockerUnitInfo])
                L_EnhancedActiveZones.append(EnhancedZoneData_n)
            ret=secsgem.SecsVarArray(DI.ENHANCEDACTIVEZONESUNIT, L_EnhancedActiveZones)
            return ret
        
        elif sv.svid == SV_ActiveCarriers:
            L_ActiveCarriers=[]
            for key, ActiveCarrier in self.Carriers.Data.items():
                # Ensure all carrier data are converted to appropriate SECS data types
                carrier_id = str(ActiveCarrier.CarrierID) if ActiveCarrier.CarrierID else ""
                carrier_loc = str(ActiveCarrier.CarrierLoc) if ActiveCarrier.CarrierLoc else ""
                CarrierInfo_n=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC], [carrier_id, carrier_loc])
                L_ActiveCarriers.append(CarrierInfo_n)
            ret=secsgem.SecsVarArray(DI.ACTIVECARRIERSUNIT, L_ActiveCarriers)
            return ret
        elif sv.svid == SV_ActiveTransfers:
            L_ActiveTransfers=[]
            for key, ActiveTransfer in self.Transfers.Data.items():
                # Ensure all transfer data are converted to appropriate SECS data types
                command_id = str(ActiveTransfer.CommandID) if ActiveTransfer.CommandID else ""
                priority = int(ActiveTransfer.Priority) if ActiveTransfer.Priority is not None else 0
                CommandInfo=secsgem.SecsVarList([DI.COMMANDID, DI.PRIORITY], [command_id, priority])
                
                carrier_id = str(ActiveTransfer.CarrierID) if ActiveTransfer.CarrierID else ""
                carrier_loc = str(ActiveTransfer.CarrierLoc) if ActiveTransfer.CarrierLoc else ""
                dest = str(ActiveTransfer.Dest) if ActiveTransfer.Dest else ""
                TransferInfo=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.DEST], [carrier_id, carrier_loc, dest])
                TransferCommand_n=secsgem.SecsVarList([DI.COMMANDINFO, DI.TRANSFERINFO], [CommandInfo, TransferInfo])
                L_ActiveTransfers.append(TransferCommand_n)
            ret=secsgem.SecsVarArray(DI.ACTIVETRANSFERSUNIT, L_ActiveTransfers)
            return ret
        elif sv.svid == SV_ActiveZones:
            L_ActiveZones=[]
            for key, ActiveZone in self.Zones.Data.items():
                # Ensure all zone data are converted to appropriate SECS data types
                zone_name = str(ActiveZone.ZoneName) if ActiveZone.ZoneName else ""
                zone_capacity = int(ActiveZone.ZoneCapacity) if ActiveZone.ZoneCapacity is not None else 0
                ZoneData_n=secsgem.SecsVarList([DI.ZONENAME, DI.ZONECAPACITY], [zone_name, zone_capacity])
                L_ActiveZones.append(ZoneData_n)
            ret=secsgem.SecsVarArray(DI.ACTIVEZONESUNIT, L_ActiveZones)
            return ret
        elif sv.svid == SV_AlarmsSetDescription:####kelvinng 20250626 01f13
            # Return all active Alarm state (MAINSTATE=3) alarms - both warning and error alarms with valid UnitID but exclude cleared alarms
            L_AlarmsSetDescription=[]
            e88equipmen_logger.debug("SV_AlarmsSetDescription requested - returning active alarms with UnitID")
            e88equipmen_logger.debug(self.alarms.items())
            for alid, alarm in self.alarms.items():
                e88equipmen_logger.debug(alarm.UnitID)
                if hasattr(alarm, 'UnitID') and alarm.UnitID and hasattr(alarm, 'set') and alarm.set:  # All active alarms with valid UnitID (both warning and error, but exclude cleared alarms)
                    UnitInfo=secsgem.SecsVarList([DI.STOCKERUNITID,DI.STOCKERUNITSTATE], [alarm.UnitID,3])  # MAINSTATE=3 for all alarms
                    EnhancedALID_n=secsgem.SecsVarList([DI.ALID,DI.UNITINFO, DI.ALTX], [alid,UnitInfo,alarm.text])
                    L_AlarmsSetDescription.append(EnhancedALID_n)
                    e88equipmen_logger.debug("Added alarm to EnhancedALID: ALID={}, UnitID={}, Text={}, Set={}".format(alid, alarm.UnitID, alarm.text, alarm.set))
            ret=secsgem.SecsVarArray(DI.ALARMINFO, L_AlarmsSetDescription)  # Keep original array type to avoid AttributeError
            return ret
        # For inner use
        elif sv.svid == SV_CarrierLocation:
            ret=secsgem.SecsVarList([DI.CARRIERLOC,DI.CARRIERID,DI.STOCKERUNITID,DI.REMARK], [self.CarrierLoc,self.CarrierID,self.ShelfState,self.Remark])
            return ret
        elif sv.svid == SV_EnhancedCarrierInfo:
            ret=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.CARRIERZONENAME, DI.INSTALLTIME, DI.CARRIERSTATE], [self.EnhancedCarrierInfo['CarrierID'], self.EnhancedCarrierInfo['CarrierLoc'], self.EnhancedCarrierInfo['CarrierZoneName'], self.EnhancedCarrierInfo['InstallTime'], self.EnhancedCarrierInfo['CarrierState']])
            return ret
        elif sv.svid == SV_EnhancedTransferCommand:
            CommandInfo=secsgem.SecsVarList([DI.COMMANDID, DI.PRIORITY], [self.EnhancedTransferCommand['CommandInfo']['CommandID'], self.EnhancedTransferCommand['CommandInfo']['Priority']])
            TransferInfo=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.DEST], [self.EnhancedTransferCommand['TransferInfo']['CarrierID'], self.EnhancedTransferCommand['TransferInfo']['CarrierLoc'], self.EnhancedTransferCommand['TransferInfo']['Dest']])
            ret=secsgem.SecsVarList([DI.TRANSFERSTATE, DI.COMMANDINFO, DI.TRANSFERINFO], [self.EnhancedTransferCommand['TransferState'], CommandInfo, TransferInfo])
            return ret
        elif sv.svid == SV_EnhancedZoneData:
            ret=secsgem.SecsVarList([DI.ZONENAME, DI.ZONECAPACITY, DI.ZONESIZE, DI.ZONETYPE], [self.EnhancedZoneData['ZoneName'], self.EnhancedZoneData['ZoneCapacity'], self.EnhancedZoneData['ZoneSize'], self.EnhancedZoneData['ZoneType']])
            return ret
        elif sv.svid == SV_TransferCommand:
            CommandInfo=secsgem.SecsVarList([DI.COMMANDID, DI.PRIORITY], [self.TransferCommand['CommandInfo']['CommandID'], self.TransferCommand['CommandInfo']['Priority']])
            TransferInfo=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.DEST], [self.TransferCommand['TransferInfo']['CarrierID'], self.TransferCommand['TransferInfo']['CarrierLoc'], self.TransferCommand['TransferInfo']['Dest']])
            ret=secsgem.SecsVarList([DI.COMMANDINFO, DI.TRANSFERINFO], [CommandInfo, TransferInfo])
            return ret
        elif sv.svid == SV_CarrierInfo:
            ret=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC], [self.CarrierInfo['CarrierID'], self.CarrierInfo['CarrierLoc']])
            return ret
        elif sv.svid == SV_CommandInfo:
            ret=secsgem.SecsVarList([DI.COMMANDID, DI.PRIORITY], [self.CommandInfo['CommandID'], self.CommandInfo['Priority']])
            return ret
        elif sv.svid == SV_ShelfUnitInfo:
            ret=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE], [self.ShelfUnitInfo['StockerUnitID'], self.ShelfUnitInfo['StockerUnitState']])
            return ret
        elif sv.svid == SV_StockerUnitInfo:
            ret=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE], [self.StockerUnitInfo['StockerUnitID'], self.StockerUnitInfo['StockerUnitState']])
            return ret
        elif sv.svid == SV_TransferInfo:
            ret=secsgem.SecsVarList([DI.CARRIERID, DI.CARRIERLOC, DI.DEST], [self.TransferInfo['CarrierID'], self.TransferInfo['CarrierLoc'], self.TransferInfo['Dest']])
            return ret
        elif sv.svid == SV_ZoneData:
            L_EnhancedActiveZones=[]
            for key, EnhancedActiveZone in self.Zones.Data.items():
                L_StockerUnitInfo=[]
                for key,ShelfUnitInfo in EnhancedActiveZone.ShelfUnit.items():
                    # Ensure all shelf unit data are converted to appropriate SECS data types
                    shelf_unit_id = str(ShelfUnitInfo['ShelfUnitID']) if ShelfUnitInfo.get('ShelfUnitID') else ""
                    shelf_unit_state = int(ShelfUnitInfo['ShelfUnitState']) if ShelfUnitInfo.get('ShelfUnitState') is not None else 0
                    shelf_carrier_id = str(ShelfUnitInfo['CarrierID']) if ShelfUnitInfo.get('CarrierID') else ""
                    StokerUnitInfo_n=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE, DI.CARRIERID], [shelf_unit_id, shelf_unit_state, shelf_carrier_id])
                    L_StockerUnitInfo.append(StokerUnitInfo_n)
                # for key, StockerUnitInfo in EnhancedActiveZone.StockerUnit.items():
                #     StokerUnitInfo_n=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE, DI.CARRIERID], [StockerUnitInfo['StockerUnitID'], StockerUnitInfo['StockerUnitState'], StockerUnitInfo['CarrierID']])
                #     L_StockerUnitInfo.append(StokerUnitInfo_n)
                A_StockerUnitInfo=secsgem.SecsVarArray(DI.STOCKERUNITINFO, L_StockerUnitInfo)
                
                # Ensure all zone data are converted to appropriate SECS data types
                zone_name = str(EnhancedActiveZone.ZoneName) if EnhancedActiveZone.ZoneName else ""
                zone_capacity = int(EnhancedActiveZone.ZoneCapacity) if EnhancedActiveZone.ZoneCapacity is not None else 0
                zone_size = int(EnhancedActiveZone.ZoneSize) if EnhancedActiveZone.ZoneSize is not None else 0
                zone_type = int(EnhancedActiveZone.ZoneType) if EnhancedActiveZone.ZoneType is not None else 0
                EnhancedZoneData_n=secsgem.SecsVarList([DI.ZONENAME, DI.ZONECAPACITY, DI.ZONESIZE, DI.ZONETYPE,DI.STOCKERUNIT], [zone_name, zone_capacity, zone_size, zone_type, A_StockerUnitInfo])
                L_EnhancedActiveZones.append(EnhancedZoneData_n)
            ret=secsgem.SecsVarArray(DI.ENHANCEDACTIVEZONESUNIT, L_EnhancedActiveZones)
            return ret
            
            
        elif sv.svid == SV_CarrierID:
            value=self.CarrierID
            return sv.value_type(value)
        elif sv.svid == SV_CarrierLoc:
            value=self.CarrierLoc
            return sv.value_type(value)
        elif sv.svid == SV_CarrierState:
            value=self.CarrierState
            return sv.value_type(value)
        elif sv.svid == SV_CarrierZoneName:
            value=self.CarrierZoneName
            erack_logger.debug("===self.CarrierZoneName:{}".format(SV_CarrierZoneName))
            return sv.value_type(value)
        elif sv.svid == SV_CommandID:
            value=self.CommandID
            return sv.value_type(value)
        elif sv.svid == SV_CommandType:
            value=self.CommandType
            return sv.value_type(value)
        elif sv.svid == SV_Dest:
            value=self.Dest
            return sv.value_type(value)
        elif sv.svid == SV_EmptyCarrier:
            value=self.EmptyCarrier
            return sv.value_type(value)
        elif sv.svid == SV_DeviceID:
            value=self.DeviceID
            return sv.value_type(value)
        elif sv.svid == SV_ErrorID:
            value=self.ErrorID
            return sv.value_type(value)
        elif sv.svid == SV_HandoffType:
            value=self.HandoffType
            return sv.value_type(value)
        elif sv.svid == SV_IDReadStatus:
            value=self.IDReadStatus
            return sv.value_type(value)
        elif sv.svid == SV_InstallTime:
            value=self.InstallTime
            return sv.value_type(value)
        elif sv.svid == SV_PortType:
            value=self.PortType
            return sv.value_type(value)
        elif sv.svid == SV_Priority:
            value=self.Priority
            return sv.value_type(value)
        elif sv.svid == SV_RecoveryOptions:
            value=self.RecoveryOptions
            return sv.value_type(value)
        elif sv.svid == SV_ResultCode: # U2
            value=self.ResultCode
            return sv.value_type(value)
        elif sv.svid == SV_Source:
            value=self.Source
            return sv.value_type(value)
        elif sv.svid == SV_StockerCraneID:
            value=self.StockerCraneID
            return sv.value_type(value)
        elif sv.svid == SV_StockerUnitID:
            value=self.StockerUnitID
            return sv.value_type(value)
        elif sv.svid == SV_StockerUnitState:
            value=self.StockerUnitState
            return sv.value_type(value)
        elif sv.svid == SV_TransferState:
            value=self.TransferState
            return sv.value_type(value)
        elif sv.svid == SV_ZoneCapacity:
            value=self.ZoneCapacity
            return sv.value_type(value)
        elif sv.svid == SV_ZoneName:
            value=self.ZoneName
            return sv.value_type(value)
        elif sv.svid == SV_ZoneSize:
            value=self.ZoneSize
            return sv.value_type(value)
        elif sv.svid == SV_ZoneType:
            value=self.ZoneType
            return sv.value_type(value)
        elif sv.svid == SV_ALTX: # Mike: 2021/11/08
            value=self.ALTX
            return sv.value_type(value)
        elif sv.svid == SV_ALID:
            value=self.ALID
            return sv.value_type(value)
        elif sv.svid == SV_UnitInfo:
            ret=secsgem.SecsVarList([DI.STOCKERUNITID, DI.STOCKERUNITSTATE], [self.UnitInfo['UnitID'], self.UnitInfo['UnitState']])
            return ret
        elif sv.svid == SV_ALSV: # Mike: 2021/11/08
            value=self.ALSV
            return sv.value_type(value)
        elif sv.svid == SV_UnitType: # Mike: 2021/11/29
            value=self.UnitType
            return sv.value_type(value)
        elif sv.svid == SV_UnitID: # Mike: 2021/29
            value=self.UnitID
            return sv.value_type(value)
        elif sv.svid == SV_Level: # Mike: 2021/12/01
            value=self.Level
            return sv.value_type(value)
        elif sv.svid == SV_SubCode: # Chi: 2022/06/17
            value=self.SubCode
            return sv.value_type(value)
        elif sv.svid == SV_UnitAlarmList:
            # Return all active alarms (MAINSTATE=2) - both warning and error alarms that are currently set
            L_UnitAlarms=[]
            e88equipmen_logger.debug("SV_UnitAlarmList requested - returning all active alarms")
            for alid, alarm in self.alarms.items():
                # Check if alarm has UnitID and is currently active (set=True)
                if hasattr(alarm, 'UnitID') and alarm.UnitID and hasattr(alarm, 'set') and alarm.set:
                    # Include all active alarms (both warning and error) with MAINSTATE=2
                    unit_alarm=secsgem.SecsVarList([
                        DI.STOCKERUNITID, DI.ALID, DI.ALTX, DI.MAINSTATE
                    ], [
                        alarm.UnitID,
                        alid,
                        alarm.text,
                        2  # MAINSTATE=2 fixed value
                    ])
                    L_UnitAlarms.append(unit_alarm)
                    e88equipmen_logger.debug("Added active alarm to UnitAlarmList: ALID={}, UnitID={}, Text={}, Set={}".format(alid, alarm.UnitID, alarm.text, alarm.set))
            ret=secsgem.SecsVarArray(DI.UNITALARMLIST, L_UnitAlarms)
            return ret
        elif sv.svid == SV_UnitAlarmInfo:
            info=self.UnitAlarmInfo if self.UnitAlarmInfo else {}
            ret=secsgem.SecsVarList([
                DI.STOCKERUNITID, DI.ALID, DI.ALTX, DI.MAINSTATE
            ], [
                info.get('UNITID', ''),
                info.get('ALID', 0),
                info.get('ALTX', ''),
                info.get('MIANSTATE', 0)
            ])
            return ret
        elif sv.svid == SV_CarrierID:
            value=self.CarrierID
            return sv.value_type(value)
        elif sv.svid == SV_ShelfState:
            value=self.ShelfState
            return sv.value_type(value)
        elif sv.svid == SV_LightGateState:
            value=self.LightGateState
            return sv.value_type(value)
        '''
        def on_dv_value_request(self, dvid, dv):
        if dv.dvid=1:
            dv_list=secsgem.SecsVarList([
                secsgem.AAA,
            ])
            dv_list.AAA=AAA
            return dv_list
        '''

    #####################################
    #      Stream Function Callback
    #####################################
    def _on_s02f15(self, handler, packet):
        return self.stream_function(9, 5)() # Function Disable (New EC)

    def _on_s06f23(self, handler, packet):
        return self.stream_function(6, 0)() # Function Disable (spool)

    def _on_s02f17(self, handler, packet):
        """Callback handler for Stream 2, Function 17, Request online

        :param handler: handler the message was received on
        :type handler: :class:`self.secsgem_e82_hsms.handler.HsmsHandler`
        :param packet: complete message received
        :type packet: :class:`self.secsgem_e82_hsms.packets.HsmsPacket`
        """
        if self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"]:
            return self.stream_function(2, 0)()

        del handler, packet  # unused parameters

        TIME=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]

        return self.stream_function(2, 18)(TIME)

    def _on_s02f31(self, handler, packet):
        """Callback handler for Stream 2, Function 31, Request online

        :param handler: handler the message was received on
        :type handler: :class:`self.secsgem_e82_hsms.handler.HsmsHandler`
        :param packet: complete message received
        :type packet: :class:`self.secsgem_e82_hsms.packets.HsmsPacket`
        """
        if self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"]:
            return self.stream_function(2, 0)()

        del handler  # unused parameters

        message=self.secs_decode(packet)
        time_str=message.get() # time_str='YYYYmmddHHMMSSXX'

        # set system date
        if len(time_str) not in [14, 16]:
            return self.stream_function(2, 32)(secsgem.TIACK.ERROR)

        year=time_str[0:4]
        month=time_str[4:6]
        day=time_str[6:8]
        hour=time_str[8:10]
        minute=time_str[10:12]
        second=time_str[12:14]

        # Create ISO format time string for date command
        formatted_time="{}-{}-{} {}:{}:{}".format(year, month, day, hour, minute, second)

        e88equipmen_logger.debug("set time: {}".format(formatted_time))
        
        def set_system_time(time_string):
            import threading
            import time
            
            def run_command_with_timeout(cmd, timeout_sec):
                """Run command with timeout using threading"""
                result=[None, None, False]  # [stdout, stderr, completed]
                
                def run_cmd():
                    try:
                        p=subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        p.stdin.write((password + '\n').encode())
                        out, err=p.communicate()
                        result[0]=out
                        result[1]=err
                        result[2]=True
                    except Exception as e:
                        result[1]=str(e)
                        result[2]=False
                
                thread=threading.Thread(target=run_cmd)
                thread.daemon=True
                thread.start()
                thread.join(timeout_sec)
                
                if thread.is_alive():
                    # Timeout occurred
                    return None, "Command timeout", False
                else:
                    return result[0], result[1], result[2]
            
            try:
                password='gsi5613686'
                
                # Disable NTP first
                command=['sudo', '-S', 'timedatectl', 'set-ntp', 'false']
                stdout, stderr, success=run_command_with_timeout(command, 10)
                if not success:
                    raise Exception("Failed to disable NTP: {}".format(stderr))
                
                # Set system time
                command=['sudo', '-S', 'date', '-s', time_string]
                stdout, stderr, success=run_command_with_timeout(command, 10)
                if not success:
                    raise Exception("Failed to set time: {}".format(stderr))
                
                e88equipmen_logger.debug("Time set successfully: {}".format(time_string))
                
            except Exception as e:
                error_msg=str(e)
                if "timeout" in error_msg.lower():
                    e88equipmen_logger.error("Time setting timeout")
                else:
                    e88equipmen_logger.error("Time setting failed: {}".format(error_msg))
                
                # Re-enable NTP on error
                try:
                    command=['sudo', '-S', 'timedatectl', 'set-ntp', 'true']
                    run_command_with_timeout(command, 5)
                except:
                    pass
                
                if "timeout" not in error_msg.lower():
                    traceback.print_exc()

        time_thread=threading.Thread(target=set_system_time, args=(formatted_time,))
        time_thread.start()
        return self.stream_function(2, 32)(secsgem.TIACK.OK)

    def _on_s10f3(self, handler, packet):
        """Callback handler for Stream 10, Function 3, Terminal Display Single

        :param handler: handler the message was received on
        :type handler: :class:`self.secsgem_e82_hsms.handler.HsmsHandler`
        :param packet: complete message received
        :type packet: :class:`self.secsgem_e82_hsms.packets.HsmsPacket`
        """
        if self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"]:
            return self.stream_function(10, 4)(secsgem.ACKC10.NOT_DISPLAYED)

        del handler  # unused parameters

        try:
            action_logger.info("S10F3 message received")
            # Decode S10F3 message
            s10f3_message = self.secs_decode(packet)
            
            action_logger.debug("s10f3_message: {}".format(s10f3_message))
            action_logger.debug("type s10f3_message: {}".format(type(s10f3_message)))
            
            # Parse S10F3 message
            # S10F3 format: <L [2] <B TID> <A TEXT>>
            TID = 0
            TEXT = ""
            
            if hasattr(s10f3_message, '__len__') and len(s10f3_message) >= 2:
                # Extract Terminal ID (first element - Binary)
                if hasattr(s10f3_message[0], 'get'):
                    TID = s10f3_message[0].get()
                else:
                    TID = s10f3_message[0]
                
                # Extract Text (second element - ASCII)
                if hasattr(s10f3_message[1], 'get'):
                    TEXT = s10f3_message[1].get()
                else:
                    TEXT = s10f3_message[1]
            elif hasattr(s10f3_message, 'get'):
                # If it's a single object, try to get the value
                parsed_data = s10f3_message.get()
                if isinstance(parsed_data, (list, tuple)) and len(parsed_data) >= 2:
                    TID = parsed_data[0] if parsed_data[0] is not None else 0
                    TEXT = parsed_data[1] if parsed_data[1] is not None else ""
            
            # Convert TID to integer if it's not already
            if isinstance(TID, bytes):
                TID = int.from_bytes(TID, byteorder='big') if TID else 0
            elif not isinstance(TID, int):
                TID = int(TID) if str(TID).isdigit() else 0
            
            # Ensure TEXT is a string
            if isinstance(TEXT, bytes):
                TEXT = TEXT.decode('utf-8', errors='ignore')
            elif TEXT is None:
                TEXT = ""
            else:
                TEXT = str(TEXT)

            obj={}
            obj['remote_cmd']='termianl_display'
            obj['message']=TEXT
            
            # Log the parsed terminal display message
            action_logger.info("Terminal Display - TID: {}, TEXT: '{}'".format(TID, TEXT))
            
            # Display the message on terminal/console
            terminal_msg = "[Terminal Display] TID: {} - {}".format(TID, TEXT)
            print(terminal_msg)
            
            # Send to remote_commands_callback for processing
            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)
            
            # Return S10F4 acknowledgment with OK status
            return self.stream_function(10, 4)(secsgem.ACKC10.ACCEPTED)
            
        except Exception as e:
            self.communicationLogger.error("Error processing S10F3 message: {}".format(e))
            traceback.print_exc()
            return self.stream_function(10, 4)(secsgem.ACKC10.NOT_DISPLAYED)
    
    

    def set_alarm(self, alid, UnitID =''): # Mike: 2021/11/26
        e88equipmen_logger.debug("set alarm,UnitID:{}".format(UnitID))
        """The list of the alarms

        :param alid: Alarm id
        :type alid: str/int
        """
        if alid not in self.alarms:
            raise ValueError("Unknown alarm id {}".format(alid))

        '''if not self.alarms[alid].set:
            return'''

        if self.alarms[alid].enabled:
            if not self._spool_enable and (self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"] or not self.communicationState.isstate("COMMUNICATING")):
                pass
            else:
                try:

                    self.send_prime_message(self.stream_function(5, 1)({"ALCD": self.alarms[alid].code | secsgem.ALCD.ALARM_SET , \
                        "ALID": alid, "ALTX": self.alarms[alid].text}))
                except Exception as err:
                    self.send_stream_function(self.stream_function(9, 9)())
                    raise Exception(err)
        self.alarms[alid].UnitID=UnitID
        
        self.alarms[alid].set=True
        alarm_info={
            'UNITID': UnitID,
            'ALID': alid,
            'ALTX': self.alarms[alid].text,
            'MIANSTATE': 2
        }
        self.UnitAlarmInfo=alarm_info
        self.UnitAlarmList[alid]=alarm_info

        # self.trigger_collection_events([self.alarms[alid].ce_on])
        
        # Trigger AlarmSet event (CEID 51) with required variables
        # Set variables for AlarmSet Report according to requirement document
        self.ALID = str(alid)  # VID 81 - AlarmID
        self.ALTX = self.alarms[alid].text  # VID 82 - AlarmText
        self.UnitInfo = {'UnitID': UnitID, 'UnitState': 3}  # VID 72 - Unit Info (UnitState 3 = Error Unit)
        # CarrierID and CarrierLoc should be set by the caller if needed
        self.trigger_collection_events([AlarmSet])  # CEID 51 for AlarmSet

    def clear_alarm(self, alid, alarmlevel =''): # Mike: 2021/11/26
        """The list of the alarms

        :param alid: Alarm id
        :type alid: str/int
        """
        if alid not in self.alarms:
            raise ValueError("Unknown alarm id {}".format(alid))

        '''if not self.alarms[alid].set:
            return'''

        if self.alarms[alid].enabled:
            if not self._spool_enable and (self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"] or not self.communicationState.isstate("COMMUNICATING")):
                pass
            else:
                try:
                    self.send_prime_message(self.stream_function(5, 1)({"ALCD": self.alarms[alid].code , "ALID": alid, "ALTX": self.alarms[alid].text}))
                except Exception as err:
                    self.send_stream_function(self.stream_function(9, 9)())
                    raise Exception(err)

        self.alarms[alid].set=False

        if alid in self.UnitAlarmList:
            del self.UnitAlarmList[alid]
        if self.UnitAlarmInfo.get('ALID')==alid:
            self.UnitAlarmInfo={}

        # self.trigger_collection_events([self.alarms[alid].ce_off])
        
        # Trigger AlarmCleared event (CEID 51) with required variables
        # Set variables for AlarmCleared Report according to requirement document
        self.ALID = str(alid)  # VID 81 - AlarmID
        self.ALTX = self.alarms[alid].text  # VID 82 - AlarmText
        self.UnitInfo = {'UnitID': self.alarms[alid].UnitID, 'UnitState': 0}  # VID 72 - Unit Info (UnitState 0 = Normal)
        # CarrierID and CarrierLoc should be set by the caller if needed
        self.trigger_collection_events([AlarmCleared])  # CEID 51 for AlarmCleared

    def alarm_set_with_context(self, alid, carrier_id='', carrier_loc='', unit_id=''):
        """Set alarm with context information for AlarmSet event reporting
        
        :param alid: Alarm ID
        :type alid: int
        :param carrier_id: Carrier ID
        :type carrier_id: str
        :param carrier_loc: Carrier Location
        :type carrier_loc: str
        :param unit_id: Unit ID
        :type unit_id: str
        """
        # Set context variables before triggering the alarm
        self.CarrierID = carrier_id
        self.CarrierLoc = carrier_loc
        
        # Set the alarm
        self.set_alarm(alid, unit_id)
        
    def alarm_clear_with_context(self, alid, carrier_id='', carrier_loc=''):
        """Clear alarm with context information for AlarmCleared event reporting
        
        :param alid: Alarm ID
        :type alid: int
        :param carrier_id: Carrier ID
        :type carrier_id: str
        :param carrier_loc: Carrier Location
        :type carrier_loc: str
        """
        # Set context variables before clearing the alarm
        self.CarrierID = carrier_id
        self.CarrierLoc = carrier_loc
        
        # Clear the alarm
        self.clear_alarm(alid)
    
    def lightgate_set(self,zoneid,light_gate_state):
        e88equipmen_logger.debug("lightgate_set,zoneid:{},light_gate_state:{}".format(zoneid,light_gate_state))
        self.LightGateState=light_gate_state
        self.ZoneName=zoneid
        
        # Send event with specific zoneid data to avoid data duplication
        dataset = {
            'CarrierZoneName': zoneid,
            'LightGateState': light_gate_state
        }
        report_event(self.h, LightGateStateChanged, dataset)


    def unit_alarm_set(self, alid, unit_id, alarm_text=''):
        """Set unit alarm and trigger UnitAlarmSet event (CEID 503)
        
        :param alid: Alarm ID
        :type alid: int
        :param unit_id: Unit ID
        :type unit_id: str
        :param alarm_text: Alarm Text (optional, will use alarm table text if not provided)
        :type alarm_text: str
        """
        e88equipmen_logger.debug("unit_alarm_set: alid={}, unit_id={}".format(alid, unit_id))
        
        if alid not in self.alarms:
            raise ValueError("Unknown alarm id {}".format(alid))

        # Set alarm state without triggering AlarmSet event
        # (Only the alarm state management part from set_alarm, without the AlarmSet event)
        if self.alarms[alid].enabled:
            if not self._spool_enable and (self.controlState.current not in ["ONLINE", "ONLINE_LOCAL", "ONLINE_REMOTE"] or not self.communicationState.isstate("COMMUNICATING")):
                pass
            else:
                try:
                    self.send_prime_message(self.stream_function(5, 1)({"ALCD": self.alarms[alid].code | secsgem.ALCD.ALARM_SET , \
                        "ALID": alid, "ALTX": self.alarms[alid].text}))
                except Exception as err:
                    self.send_stream_function(self.stream_function(9, 9)())
                    raise Exception(err)
        
        # Set alarm internal state
        self.alarms[alid].UnitID = unit_id
        self.alarms[alid].set = True
        
        # Set alarm info for tracking
        alarm_info = {
            'UNITID': unit_id,
            'ALID': alid,
            'ALTX': alarm_text if alarm_text else self.alarms[alid].text,
            'MIANSTATE': 2
        }
        self.UnitAlarmInfo = alarm_info
        self.UnitAlarmList[alid] = alarm_info
        
        # Set variables for UnitAlarmSet Report according to requirement document
        self.UnitID = unit_id  # VID 83 - Unit ID
        self.ALID = str(alid)  # VID 81 - Alarm ID
        self.ALTX = alarm_text if alarm_text else self.alarms[alid].text  # VID 82 - Alarm Text
        
        # Trigger UnitAlarmSet event (CEID 503) ONLY - no AlarmSet event
        self.trigger_collection_events([UnitAlarmSet])
        
        e88equipmen_logger.info("UnitAlarmSet event triggered: alid={}, unit_id={}".format(alid, unit_id))

    def unit_alarm_clear(self, alid, unit_id='', alarm_text=''):
        """Clear unit alarm and trigger UnitAlarmCleared event (CEID 504)
        
        :param alid: Alarm ID
        :type alid: int
        :param unit_id: Unit ID (optional, will use alarm's UnitID if not provided)
        :type unit_id: str
        :param alarm_text: Alarm Text (optional, will use alarm table text if not provided)
        :type alarm_text: str
        """
        e88equipmen_logger.debug("unit_alarm_clear: alid={}, unit_id={}".format(alid, unit_id))
        
        if alid not in self.alarms:
            raise ValueError("Unknown alarm id {}".format(alid))

        # Use the alarm's UnitID if unit_id is not provided
        if not unit_id:
            unit_id = self.alarms[alid].UnitID

        # Clear the alarm using the existing clear_alarm method
        self.clear_alarm(alid)
        
        # Set variables for UnitAlarmCleared Report according to requirement document
        self.UnitID = unit_id  # VID 83 - Unit ID
        self.ALID = str(alid)  # VID 81 - Alarm ID
        self.ALTX = alarm_text if alarm_text else self.alarms[alid].text  # VID 82 - Alarm Text
        
        # Trigger UnitAlarmCleared event (CEID 504)
        self.trigger_collection_events([UnitAlarmCleared])
        
        e88equipmen_logger.info("UnitAlarmCleared event triggered: alid={}, unit_id={}".format(alid, unit_id))

    #####################################
    #      Remote Command Callback
    #####################################
    def _on_rcmd_ABORT(self, COMMANDID, system, ack_params):
        print("\nget abort cmd, param:{}".format([COMMANDID]))
        print("get abort cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if COMMANDID not in self.Transfers.Data:
            ack_params.append(['COMMANDID', 2])
            print("\nCommandID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif False and self.SCState in [3, 2, 4] and self.Transfers.Data[COMMANDID].TransferState in [3, 2] and self.Carriers.Data[self.Transfers.Data[COMMANDID].CarrierID].CarrierState in [5, 2, 1, 3]:
            obj={}
            obj['remote_cmd']='abort'
            obj['CommandID']=COMMANDID
            obj['system']=system
            obj['ack_params']=ack_params
            self.COMMANDID=COMMANDID
            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.ResultCode=2
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            self.transfer_abort(COMMANDID)
        else:
            print("\nabort cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
    
    def _on_rcmd_ASSOCIATE(self, CARRIERID, CARRIERLOC, ASSOCIATEDATA, system, ack_params): # Mike: 2021/05/27
        print("\nget associate cmd, param:{}, {}, {}".format(CARRIERID, CARRIERLOC, ASSOCIATEDATA))
        print("get associate cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\nCarrierID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='associate'
            obj['CarrierID']=CARRIERID
            obj['CarrierLoc']=CARRIERLOC
            obj['AssociateData']=ASSOCIATEDATA
            obj['system']=system
            obj['ack_params']=ack_params
            self.send_response(self.stream_function(2,42)([0]), system)
            
            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            if self.Carriers.Data[CARRIERID].CarrierLoc == CARRIERLOC:
                datasets={}
                datasets['AssociateData']=ASSOCIATEDATA
                self.Carriers.set(CARRIERID, datasets)
        else:
            print("\ninstall cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_AUTO(self, ZONENAME, system, ack_params):
        print("\nget auto cmd, param:{}".format([]))
        print("get auto cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='auto'
            obj['ZoneName']=ZONENAME
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

        else:
            print("\nauto cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_BINDING(self, CARRIERID, LOTID, NEXTSTEP, EQLIST, PRIORITY, system, ack_params): # Mike: 2021/05/27
        print("\nget binding cmd, param:{}, {}, {}, {}, {}".format(CARRIERID, LOTID, NEXTSTEP, EQLIST, PRIORITY))
        print("get binding cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\nCarrierID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='binding'
            obj['CarrierID']=CARRIERID
            obj['LotID']=LOTID
            obj['NextStep']=NEXTSTEP
            obj['EQList']=EQLIST
            obj['Priority']=PRIORITY
            obj['system']=system
            obj['ack_params']=ack_params
            self.send_response(self.stream_function(2,42)([0]), system)

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            if self.Carriers.Data[CARRIERID].CarrierLoc == CARRIERLOC:
                datasets={}
                datasets['LotID']=LOTID
                datasets['NextStep']=NEXTSTEP
                datasets['EQList']=EQLIST
                datasets['Priority']=PRIORITY
                self.Carriers.set(CARRIERID, datasets)
        else:
            print("\ninstall cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_BOOK(self, ZONENAME, system, ack_params):
        print("\nget book cmd, param:{}".format([]))
        print("get book cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if ZONENAME not in self.Zones.Data:
            ack_params.append(['ZONENAME', 2])
            print("\nZonename not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='book'
            obj['ZoneName']=ZONENAME
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

        else:
            print("\nbook cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_CANCEL(self, COMMANDID, system, ack_params):
        print("\nget cancel cmd, param:{}".format([COMMANDID]))
        print("get cancel cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if COMMANDID not in self.Transfers.Data:
            ack_params.append(['COMMANDID', 2])
            print("\nCommandID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif False and self.SCState in [3, 2, 4] and self.Transfers.Data[COMMANDID].TransferState in [1]:
            obj={}
            obj['remote_cmd']='cancel'
            obj['CommandID']=COMMANDID
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            self.transfer_cancel(COMMANDID)
        else:
            print("\ncancel cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_INSTALL_CST(self, CARRIERID, CARRIERLOC, SHELFSTATE,TEXT,system, ack_params):
        
        erack_logger.debug("\\nget install cmd, param:{}".format([CARRIERID, CARRIERLOC,SHELFSTATE,TEXT]))
        erack_logger.debug("get install cmd, system:{}, ack_parmas:{}\\n".format(system, ack_params))

        if self.SCState in [3, 2, 4]:
            # Check if the carrier location is already occupied
            existing_carrier = self.check_location_occupied(CARRIERLOC)
            
            if  not existing_carrier:
                
                # Location is empty - accept INSTALL and clear port status to ERROR
                erack_logger.debug("INSTALL accepted: Location {} has not carrier ID, will clear port to new status".format(
                    CARRIERLOC))
                
                # Send success response to HOST first
                if self.rcmd_auto_reply:
                    self.send_response(self.stream_function(2,42)([4, ack_params]), system)
                
                # Send install_clear command to downstream to clear port and set ERROR status
                obj={}
                obj['remote_cmd']='install_clear'
                obj['CarrierLoc']=CARRIERLOC
                obj['CarrierID']=CARRIERID
                obj['system']=system
                obj['ack_params']=ack_params

                if self.remote_commands_callback:
                    th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                    th.setDaemon(True)
                    th.start()
                else:
                    remotecmd_queue.append(obj)
            else:
                # Location has existing carrierID - reject the INSTALL command
                erack_logger.warning("INSTALL rejected: Location {} has carrierID: {}".format(
                    CARRIERLOC, existing_carrier))
                
                # Send rejection response to HOST
                if self.rcmd_auto_reply:
                    self.send_response(self.stream_function(2,42)([2, ack_params]), system)
                
                return  # Exit without further processing

        else:
            erack_logger.error("\\ninstall cmd can not perform now.\\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_INSTALL(self, CARRIERID, CARRIERLOC,system, ack_params):
        
        erack_logger.debug("\\nget install cmd, param:{}".format([CARRIERID, CARRIERLOC]))
        erack_logger.debug("get install cmd, system:{}, ack_parmas:{}\\n".format(system, ack_params))

        if self.SCState in [3, 2, 4]:
            # Check if the carrier location is already occupied
            existing_carrier = self.check_location_occupied(CARRIERLOC)
            
            if  not existing_carrier:
                
                # Location is empty - accept INSTALL and clear port status to ERROR
                erack_logger.debug("INSTALL accepted: Location {} has not carrier ID, will clear port to new status".format(
                    CARRIERLOC))
                
                # Send success response to HOST first
                if self.rcmd_auto_reply:
                    self.send_response(self.stream_function(2,42)([4, ack_params]), system)
                
                # Send install_clear command to downstream to clear port and set ERROR status
                obj={}
                obj['remote_cmd']='install_clear'
                obj['CarrierLoc']=CARRIERLOC
                obj['CarrierID']=CARRIERID
                obj['system']=system
                obj['ack_params']=ack_params

                if self.remote_commands_callback:
                    th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                    th.setDaemon(True)
                    th.start()
                else:
                    remotecmd_queue.append(obj)
            else:
                # Location has existing carrierID - reject the INSTALL command
                erack_logger.warning("INSTALL rejected: Location {} has carrierID: {}".format(
                    CARRIERLOC, existing_carrier))
                
                # Send rejection response to HOST
                if self.rcmd_auto_reply:
                    self.send_response(self.stream_function(2,42)([2, ack_params]), system)
                
                return  # Exit without further processing

        else:
            erack_logger.error("\\ninstall cmd can not perform now.\\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_INFOUPDATE(self, CARRIERID, system, ack_params, **kwargs): # Mike: 2021/08/11
        print("\nget infoupedate cmd, param:{}".format([CARRIERID, kwargs]))
        print("get infoupedate cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))
        if CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\nCarrierID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='infoupdate'
            obj['CarrierID']=CARRIERID
            obj['Data']={}
            for key, value in kwargs.items():
                obj['Data'][key]=value
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0]), system)
        else:
            print("\nlocate cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
            
    def _on_rcmd_INFOUPDATEBYRACK(self, ERACKID, system, ack_params, **kwargs): # 2024/04/18
        print("\nget infoupdatebyrack cmd, param:{}".format([ERACKID, kwargs]))
        print("get infoupdatebyrack cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))
        if ERACKID not in self.Zones.Data:
            ack_params.append(['ERACKID', 2])
            print("\ERACKID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='infoupdatebyrack'
            obj['ErackID']=ERACKID
            obj['Data']={}
            for key, value in kwargs.items():
                obj['Data'][key]=value
            obj['system']=system
            obj['ack_params']=ack_params
            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0]), system)
        else:
            print("\nlocate cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_LOCATE(self, CARRIERID, system, ack_params): # Mike: 2020/08/18
        print("\nget locate cmd, param:{}".format([CARRIERID]))
        print("get locate cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if CARRIERID and CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIER', 2])
            print("\nCarrierID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='locate'
            obj['CarrierID']=CARRIERID
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            if CARRIERID:
                self.carrier_locate(CARRIERID)
                for key, value in self.failure_map:
                    if value == CARRIERID:
                        self.carrier_locate(key)
            else:
                for carrier in self.Carriers.Data:
                    self.carrier_locate(carrier)
        else:
            print("\nlocate cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def check_carrier_location(self, CARRIERID, CARRIERLOC):
        """Check if the specified CARRIERID is at the specified CARRIERLOC location"""
        if CARRIERID in self.Carriers.Data:
            return self.Carriers.Data[CARRIERID].CarrierLoc == CARRIERLOC
        return False

    def find_carrier_by_location(self, CARRIERLOC):
        """Find carrier ID at the specified location"""
        if not CARRIERLOC:
            return None

        for carrier_id, carrier in self.Carriers.Data.items():
            if carrier.CarrierLoc == CARRIERLOC:
                action_logger.info("Found carrier {} at location {}".format(carrier_id, CARRIERLOC))
                return carrier_id

        action_logger.warning("No carrier found at location {}".format(CARRIERLOC))
        return None

    def find_location_by_carrier(self, CARRIERID):
        """Find location of the specified carrier ID"""
        if not CARRIERID:
            return ""

        if CARRIERID in self.Carriers.Data:
            location = self.Carriers.Data[CARRIERID].CarrierLoc
            action_logger.info("Found carrier {} at location {}".format(CARRIERID, location))
            return location

        action_logger.warning("Carrier {} not found in system".format(CARRIERID))
        return ""

    def _on_rcmd_SCAN(self, CARRIERID, CARRIERLOC, system, ack_params):
        CarrierID_before_scanning=""
        action_logger.warning("get scan cmd, param:{}".format([CARRIERID, CARRIERLOC, system, ack_params]))

        if self.SCState not in [3, 2, 4]:
            print("\nscan cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
            return

        original_CARRIERID = CARRIERID
        original_CARRIERLOC = CARRIERLOC
        need_manual_scan = False

        # Case 1: CARRIERID provided but CARRIERLOC empty - find carrier location
        if CARRIERID and CARRIERLOC=="":
            CARRIERLOC = self.find_location_by_carrier(CARRIERID)
            if CARRIERLOC:
                print("\n[SCAN] Found carrier {} at location {}.\n".format(CARRIERID, CARRIERLOC))
                # Inventory matches - No action needed
                self.send_response(self.stream_function(2,42)([3, [['CARRIERID', 2]]]), system)
                return
            else:
                print("\n[SCAN] Carrier {} not found in system, need manual scan.\n".format(CARRIERID))
                need_manual_scan = True

        # Case 2: CARRIERLOC provided but CARRIERID empty - find carrier at location
        elif CARRIERLOC and CARRIERID=="":
            CARRIERID = self.find_carrier_by_location(CARRIERLOC)
            if CARRIERID:
                need_manual_scan = True
                CarrierID_before_scanning=CARRIERID
                e88equipmen_logger.warning("[SCAN] Found carrier {} at location {}".format(CARRIERID, CARRIERLOC))
                
                
            else:
                e88equipmen_logger.warning("\n[SCAN] No carrier found at location {}, need manual scan.\n".format(CARRIERLOC))
                self.send_response(self.stream_function(2,42)([3, [['CARRIERID', 2]]]), system)
                return
                
                

        # Case 3: Both CARRIERID and CARRIERLOC provided - verify consistency
        elif CARRIERID and CARRIERLOC:
            if self.check_carrier_location(CARRIERID, CARRIERLOC):
                # Inventory matches - No action needed
                print("\n[SCAN] Inventory matches: CarrierID {} at location {} is correct.\n".format(CARRIERID, CARRIERLOC))
                self.send_response(self.stream_function(2,42)([3, [['CARRIERID', 2]]]), system)
                return
            else:
                # Inventory mismatch - need manual scan processing
                print("\n[SCAN] Inventory mismatch: CarrierID {} not at location {}, need manual scan.\n".format(CARRIERID, CARRIERLOC))
                need_manual_scan = True

        # Case 4: Both CARRIERID and CARRIERLOC empty - error case
        else:
            print("\n[SCAN] Error: Both CARRIERID and CARRIERLOC are empty.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
            return

        # If we reach here, manual scan is needed
        if need_manual_scan:
            # Send ACK first to indicate command received
            self.send_response(self.stream_function(2,42)([4, ack_params]), system)

            # Create manual scan command object using original parameters
            obj={}
            obj['remote_cmd']='install_clear'
            obj['CarrierLoc']=original_CARRIERLOC or CARRIERLOC  # Use found location if original was empty
            obj['CarrierID']=CarrierID_before_scanning
            obj['CarrierID_before_scanning']=CarrierID_before_scanning    # Use found carrier if original was empty
            obj['scan_request']=True
            obj['system']=system
            obj['ack_params']=ack_params

            e88equipmen_logger.debug("install_scan:{}".format(obj))

            # Send to remote_commands_callback for processing
            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

    def process_scan_result(self, CARRIERLOC, expected_carrier_id, actual_carrier_id, IDREADSTATUS=0):
        """Process scan result and send corresponding events"""
        action_logger.info("process_scan_result:carrierloc={}, expected_carrier_id={}, actual_carrier_id={}, IDREADSTATUS={}".format(CARRIERLOC, expected_carrier_id, actual_carrier_id, IDREADSTATUS))
        # print("\n[SCAN] Processing scan result: location={}, expected={}, actual={}, status={}".format(
            # CARRIERLOC, expected_carrier_id, actual_carrier_id, IDREADSTATUS))
        
        # 1. Send CarrierIDRead event
        if actual_carrier_id:
            self.carrier_id_read(actual_carrier_id, CARRIERLOC, IDREADSTATUS)
        else:
            # If no CarrierID is read, use failure status
            self.carrier_id_read('', CARRIERLOC, 1)
        
        # 2. If there is expected CarrierID and it doesn't match actual, need to perform remove and install operations
        if expected_carrier_id and expected_carrier_id != actual_carrier_id:
            # Send CarrierRemoveCompleted event (remove original CarrierID)
            if expected_carrier_id in self.Carriers.Data:
                print("\n[SCAN] Remove original CarrierID: {}".format(expected_carrier_id))
                self.carrier_kill(expected_carrier_id)
            
            # Send CarrierInstallCompleted event (install read CarrierID)
            if actual_carrier_id:
                print("\n[SCAN] Install read CarrierID: {}".format(actual_carrier_id))
                carrier_zone = self.Zones.ZoneMap.get(CARRIERLOC, '')
                # self.carrier_add(actual_carrier_id, CARRIERLOC, carrier_zone)

    def _on_rcmd_MANUAL(self, ZONENAME, system, ack_params):
        print("\nget manual cmd, param:{}".format([]))
        print("get manual cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='manual'
            obj['ZoneName']=ZONENAME
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

        else:
            print("\nmanual cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_PAUSE(self, system, ack_params):
        print("\nget pause cmd, param:{}".format([]))
        print("get pause cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if self.SCState in [3]:
            obj={}
            obj['remote_cmd']='sc_pause' #2022/08/09 Chi 
            obj['system']=system
            obj['ack_params']=ack_params
            
            action_logger.warning("self.remote_commands_callback:{}".format(self.remote_commands_callback))
            if self.remote_commands_callback:
                action_logger.error("78778")
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                action_logger.error("99999")
                remotecmd_queue.append(obj)

            action_logger.warning("self.rcmd_auto_reply:{}".format(self.rcmd_auto_reply))
            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            self.pause()
        else:
            print("\npause cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_REMOVE(self, CARRIERID, system, ack_params):
        print("\\nget remove cmd, param:{}".format([]))
        print("get remove cmd, system:{}, ack_parmas:{}\\n".format(system, ack_params))

        if CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\\nCarrierID not found.\\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4] and self.Carriers.Data[CARRIERID].CarrierState in [5, 6, 1, 3]:
            # Get CarrierLoc from the carrier data
            carrier_loc = self.Carriers.Data[CARRIERID].CarrierLoc
            print("Found CarrierLoc for CarrierID {}: {}".format(CARRIERID, carrier_loc))
            
            obj={}
            obj['remote_cmd']='install_clear'
            obj['CarrierLoc']=carrier_loc
            obj['CarrierID']=CARRIERID
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([4, ack_params]), system)

            # self.carrier_kill(CARRIERID)
        else:
            print("\\nremove cmd can not perform now.\\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_RESUME(self, system, ack_params):
        print("\nget resume cmd, param:{}".format([]))
        print("get resume cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if self.SCState in [2, 4]:
            obj={}
            obj['remote_cmd']='sc_resume'  #2022/08/09 Chi 
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            self.resume()
        else:
            print("\nresume cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_RETRY(self, ERRORID, system, ack_params):
        print("\nget retry cmd, param:{}".format([ERRORID]))
        print("get retry cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if False and self.active_alarms and self.SCState in [3, 2, 4] and self.Transfers.Data[self.active_alarms[ERRORID]['CommandID']].TransferState in [3]:
            obj={}
            obj['remote_cmd']='retry'
            obj['ErrorID']=ERRORID
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([0, ack_params]), system)
        else:
            print("\nretry cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_DISABLESHELF(self, SHELFID, system, ack_params):
        """
        Handle DISABLESHELF
        """

        print("\nget DISABLESHELF cmd, param:{}".format([SHELFID]))
        print("get DISABLESHELF cmd, system:{}, ack_params:{}\n".format(system, ack_params))

        try:
            # 檢查 SHELFID 格式與存在性
            if not SHELFID:
                ack_params.append(['SHELFID', 2])
                print("\nSHELFID is empty.\n")
                
                self.send_response(self.stream_function(2,42)([3, ack_params]), system)
                return
                
            # 檢查系統狀態
            if self.SCState not in [3, 2, 4]:  # AUTO, PAUSED, PAUSING
                print("\nDISABLESHELF cmd can not perform now.\n")
                self.send_response(self.stream_function(2,42)([2, ack_params]), system)
                return
                
            # 建立命令物件
            obj = {
                'remote_cmd': 'disableshelf',
                'ShelfID': SHELFID,
                'system': system,
                'ack_params': ack_params
            }
            
            # 先回應 HCACK=4 (非同步接受)
            
            self.send_response(self.stream_function(2,42)([4, ack_params]), system)            
            
            # 呼叫 callback 處理
            if self.remote_commands_callback:
                th = threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)
                
        except Exception as e:
            self.communicationLogger.error("Error processing DISABLESHELF command: {}".format(e))
            traceback.print_exc()
            self.send_response(self.stream_function(2,42)([1, ack_params]), system)

    def _on_rcmd_ENABLESHELF(self, SHELFID, system, ack_params):
        """
        Handle ENABLESHELF
        """

        print("\nget ENABLESHELF cmd, param:{}".format([SHELFID]))
        print("get ENABLESHELF cmd, system:{}, ack_params:{}\n".format(system, ack_params))

        try:
            # 檢查 SHELFID 格式與存在性
            if not SHELFID:
                ack_params.append(['SHELFID', 2])
                print("\nSHELFID is empty.\n")
                
                self.send_response(self.stream_function(2,42)([3, ack_params]), system)
                return
                
            # 檢查系統狀態
            if self.SCState not in [3, 2, 4]:  # AUTO, PAUSED, PAUSING
                print("\nENABLESHELF cmd can not perform now.\n")
                self.send_response(self.stream_function(2,42)([2, ack_params]), system)
                return
                
            # 建立命令物件
            obj = {
                'remote_cmd': 'enableshelf',
                'ShelfID': SHELFID,
                'system': system,
                'ack_params': ack_params
            }
            
            # 先回應 HCACK=4 (非同步接受)
            
            self.send_response(self.stream_function(2,42)([4, ack_params]), system)            
            
            # 呼叫 callback 處理
            if self.remote_commands_callback:
                th = threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)
                
        except Exception as e:
            self.communicationLogger.error("Error processing ENABLESHELF command: {}".format(e))
            traceback.print_exc()
            self.send_response(self.stream_function(2,42)([1, ack_params]), system)

    def _on_rcmd_RESERVED(self, SHELFID, system, ack_params):
        erack_logger.debug("======================================")
        """
        Handle RESERVED remote command
        Set shelf state to RESERVED (state=5)
        """
        print("\nget RESERVED cmd, param:{}".format([SHELFID]))
        print("get RESERVED cmd, system:{}, ack_params:{}\n".format(system, ack_params))
        
        try:
            # 檢查 SHELFID 格式與存在性
            if not SHELFID:
                ack_params.append(['SHELFID', 2])
                print("\nSHELFID is empty.\n")
                
                self.send_response(self.stream_function(2,42)([3, ack_params]), system)
                return
                
            # 檢查系統狀態
            if self.SCState not in [3, 2, 4]:  # AUTO, PAUSED, PAUSING
                print("\nRESERVED cmd can not perform now.\n")
                self.send_response(self.stream_function(2,42)([2, ack_params]), system)
                return
                
            # 建立命令物件
            obj = {
                'remote_cmd': 'reserved',
                'ShelfID': SHELFID,
                'system': system,
                'ack_params': ack_params
            }
            
            # 先回應 HCACK=4 (非同步接受)
            
            self.send_response(self.stream_function(2,42)([4, ack_params]), system)            
            
            # 呼叫 callback 處理
            if self.remote_commands_callback:
                th = threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)
                
        except Exception as e:
            self.communicationLogger.error("Error processing RESERVED command: {}".format(e))
            traceback.print_exc()
            self.send_response(self.stream_function(2,42)([1, ack_params]), system)

    def _on_rcmd_PICKUPAUTH(self, SHELFID, system, ack_params):
        erack_logger.debug("_on_rcmd_PICKUPAUTH")
        print("\nget pickupauth cmd, param:{}".format([SHELFID]))
        print("get pickupauth cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        if self.SCState in [3, 2, 4]:
            obj={}
            obj['remote_cmd']='pickupauth'
            obj['ShelfID']=SHELFID
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2,42)([4, ack_params]), system)
        else:
            print("\npickupauth cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_ercmd_TRANSFER(self, COMMANDINFO, TRANSFERINFO, system, ack_params):
        print("\nget transfer cmd, param:{}".format([COMMANDINFO, TRANSFERINFO]))
        print("get transfer cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        CommandID=COMMANDINFO[0][0][1]
        Priority=COMMANDINFO[0][1][1]
        CarrierID=TRANSFERINFO[0][0][1]
        Source=TRANSFERINFO[0][1][1]
        Dest=TRANSFERINFO[0][2][1]

        if CommandID in self.Transfers.Data:
            ack_params.append(['COMMANDID', 2])
            print("\nCommandID already exists.\n")
            self.send_response(self.stream_function(2,50)([3, ack_params]), system)
        elif CarrierID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\CARRIERID not found.\n")
            self.send_response(self.stream_function(2,50)([3, ack_params]), system)
        elif Priority > 99:
            ack_params.append(['PRIORITY', 2])
            print("\PRIORITY error.\n")
            self.send_response(self.stream_function(2,50)([3, ack_params]), system)
            return
        elif self.SCState in [3, 2, 4] and CommandID not in self.Transfers.Data and self.Carriers.Data[CarrierID].CarrierState in [1, 4]:

            obj={}
            obj['remote_cmd']='transfer'
            obj['commandinfo']={'CommandID':CommandID, 'Priority':Priority}
            obj['transferinfo']={'CarrierID':CarrierID, 'Source':Source, 'Dest':Dest}
            obj['system']=system
            obj['ack_params']=ack_params

            if self.remote_commands_callback:
                th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)

            if self.rcmd_auto_reply:
                self.send_response(self.stream_function(2, 50)([0, ack_params]), system)

            self.transfer_cmd(CommandID, Priority, CarrierID, Source, Dest)
        else:
            print("\ntransfer cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    #####################################
    #       State Machine Callback
    #####################################
    ''' SCState '''

    def _on_SC_state_SC_INIT(self, _):  # 
        self.SCState=1

    def _on_SC_state_PAUSED(self, _):  # 
        self.SCState=2

    def _on_SC_state_AUTO(self, _):  # 
        self.SCState=3

    def _on_SC_state_PAUSING(self, _):  # 
        self.SCState=4

    def _on_SC_state_initial(self, _):  # 1, send collection event (SCAutoInitiated)
        self.trigger_collection_events([SCAutoInitiated])

    def _on_SC_state_initial_done(self, _):  # 2, send collection event (SCPaused)
        self.trigger_collection_events([SCPaused])

    def _on_SC_state_resume(self, _):  # 3, 6, send collection event (SCAutoCompleted)
        self.trigger_collection_events([SCAutoCompleted])

    def _on_SC_state_pause(self, _):  # 4, send collection event (SCPauseInitiated)
        self.trigger_collection_events([SCPauseInitiated])

    def _on_SC_state_pause_completed(self, _):  # 5, send collection event (SCPauseCompleted)
        self.trigger_collection_events([SCPauseCompleted])
        

    #####################################
    #       Normal Function Define
    #####################################
    def initial(self):
        self.State.initial_done()

    def pause(self):
        # Check if we can pause before attempting state transition
        if self.State.current == 'AUTO':
            self.State.pause()
            th=threading.Thread(target=self.pausing,)
            th.setDaemon(True)
            th.start()
        else:
            # Log the invalid state transition attempt
            action_logger.warning("Cannot pause: current state is {}, expected AUTO".format(self.State.current))
            # Optionally sync the SCState with actual state
            if self.State.current == 'SC_INIT':
                self.SCState = 1
            elif self.State.current == 'PAUSED':
                self.SCState = 2
            elif self.State.current == 'AUTO':
                self.SCState = 3
            elif self.State.current == 'PAUSING':
                self.SCState = 4
    
    def pausing(self):
        check=True
        while check:
            if self.SCState != 4:
                break
            check=False
            for key, TransferCommand in self.Transfers.Data.items():
                if TransferCommand.TransferState not in [0, 1]:
                    check=True
            sleep(0.5)
        else:
            self.State.pause_completed()
            # sleep(1)
            # self.State.initial_done()

    def resume(self):
        # Check if we can resume before attempting state transition
        if self.State.current in ['PAUSED', 'PAUSING']:
            self.State.resume()
        else:
            # Log the invalid state transition attempt
            action_logger.warning("Cannot resume: current state is {}, expected PAUSED or PAUSING".format(self.State.current))
            # Optionally sync the SCState with actual state
            if self.State.current == 'SC_INIT':
                self.SCState = 1
            elif self.State.current == 'PAUSED':
                self.SCState = 2
            elif self.State.current == 'AUTO':
                self.SCState = 3
            elif self.State.current == 'PAUSING':
                self.SCState = 4

    def carrier_wait_in(self, CARRIERID, CARRIERLOC, CARRIERZONENAME, NoIDRead=False):
        if CARRIERID not in self.Carriers.Data:
            self.Carriers.Data[CARRIERID]=Carrier(self, CARRIERID)
            self.Carriers.Data[CARRIERID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
        if not NoIDRead:
            self.Carriers.Data[CARRIERID].CarrierIDRead=CARRIERID
        last_zone=self.Carriers.Data[CARRIERID].CarrierZoneName
        self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
        self.Carriers.Data[CARRIERID].CarrierZoneName=CARRIERZONENAME
        self.Carriers.Data[CARRIERID].State.wait_in()
        
        if last_zone != CARRIERZONENAME:
            e88equipmen_logger.warning("carrier_wait_in1:{}".format(CARRIERZONENAME))
            if last_zone:
                e88equipmen_logger.warning("carrier_wait_in2:{}".format(CARRIERZONENAME))
                self.Zones.Data[last_zone].capacity_increase()
            self.Zones.Data[CARRIERZONENAME].capacity_decrease()

    def carrier_transfer(self, CARRIERID, DEST):
        if CARRIERID in self.Carriers.Data:
            self.Carriers.Data[CARRIERID].Dest=DEST
            if self.Carriers.Data[CARRIERID].State.current == 'ALTERNATE':
                self.Carriers.Data[CARRIERID].State.alternated_transfer()
            else:
                self.Carriers.Data[CARRIERID].State.transfer()
            self.Zones.Data[self.Carriers.Data[CARRIERID].CarrierZoneName].capacity_increase()
            return True
        return False

    def carrier_store(self, CARRIERID, CARRIERLOC, CARRIERZONENAME):
        if CARRIERID in self.Carriers.Data:
            self.Carriers.Data[CARRIERID].Dest=''
            self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
            self.Carriers.Data[CARRIERID].CarrierZoneName=CARRIERZONENAME
            self.Carriers.Data[CARRIERID].State.store()
            self.Zones.Data[CARRIERZONENAME].capacity_decrease()
            return True
        return False

    def carrier_wait_out(self, CARRIERID, CARRIERLOC, CARRIERZONENAME, PORTTYPE):
        if CARRIERID not in self.Carriers.Data:
            self.Carriers.Data[CARRIERID]=Carrier(self, CARRIERID)
            self.Carriers.Data[CARRIERID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
        if self.Carriers.Data[CARRIERID].State.current not in ['none', 'WAIT_OUT', 'WAIT_OUT_2']:
            return False
        last_state=self.Carriers.Data[CARRIERID].State.current
        last_zone=self.Carriers.Data[CARRIERID].CarrierZoneName
        self.Carriers.Data[CARRIERID].Dest=''
        self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
        self.Carriers.Data[CARRIERID].CarrierZoneName=CARRIERZONENAME
        self.Carriers.Data[CARRIERID].PortType=PORTTYPE
        self.Carriers.Data[CARRIERID].State.wait_out()
        if last_zone != CARRIERZONENAME:
            if last_zone:
                self.Zones.Data[last_zone].capacity_increase()
            self.Zones.Data[CARRIERZONENAME].capacity_decrease()
        return True

    def carrier_remove(self, CARRIERID, HANDOFFTYPE):
        if CARRIERID in self.Carriers.Data:
            self.Carriers.Data[CARRIERID].HandoffType=HANDOFFTYPE
            self.Carriers.Data[CARRIERID].State.remove()
            self.Zones.Data[self.Carriers.Data[CARRIERID].CarrierZoneName].capacity_increase()
            # while self.Carriers.Data[CARRIERID].State.current != 'none':
            #     sleep(0.5)
            del self.Carriers.Data[CARRIERID]
            return True
        return False

    def carrier_alternated(self, CARRIERID, COMMANDID, CARRIERLOC, CARRIERZONENAME, DEST):
        if CARRIERID in self.Carriers.Data:
            self.Carriers.Data[CARRIERID].CommandID=COMMANDID
            self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
            self.Carriers.Data[CARRIERID].CarrierZoneName=CARRIERZONENAME
            self.Carriers.Data[CARRIERID].Dest=DEST
            self.Carriers.Data[CARRIERID].State.alternated()
            self.Zones.Data[CARRIERZONENAME].capacity_decrease()
            return True
        return False

    def carrier_resume(self, CARRIERID):
        if CARRIERID in self.Carriers.Data:
            self.Carriers.Data[CARRIERID].State.resume()
            self.Zones.Data[self.Carriers.Data[CARRIERID].CarrierZoneName].capacity_increase()
            return True
        return False

    def carrier_add(self, CARRIERID, CARRIERLOC, CARRIERZONENAME, trigger_capacity_decrease=True):
        erack_logger.info("carrier add:CARRIERID,{},CARRIERLOC:{},CARRIERZONENAME:{},trigger_capacity_decrease:{}".format(
            CARRIERID, CARRIERLOC, CARRIERZONENAME, trigger_capacity_decrease))
        Zone=CARRIERZONENAME
        if not Zone:
            Zone=self.Zones.ZoneMap.get(CARRIERLOC, '')
        if CARRIERID in self.Carriers.Data:
            erack_logger.debug("Zone in add:{}".format(Zone))
            FAILUREID=FailureIDGEN(CARRIERLOC, CARRIERID)
            self.Carriers.Mapping[CARRIERLOC]=FAILUREID
            self.Carriers.mod(CARRIERID, FAILUREID)
            erack_logger.debug("Zone in add:{}".format(Zone))

            # self.Carriers.Data[CARRIERID]=Carrier(self, CARRIERID)
            # self.Carriers.Data[CARRIERID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
            # self.Carriers.Data[CARRIERID].CarrierID=CARRIERID
            # self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
            # self.Carriers.Data[CARRIERID].CarrierZoneName=Zone
            # self.Carriers.Data[CARRIERID].State.add_carrier()
            # Only decrease capacity if trigger_capacity_decrease is True (location was empty)
            if Zone and trigger_capacity_decrease:
                erack_logger.info("Decreasing capacity for zone: {}".format(Zone))
                self.Zones.Data[Zone].capacity_decrease()
            return True
        else:
            pass
            # last_zone=self.Carriers.Data[CARRIERID].CarrierZoneName
            # self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
            # if Zone:
            #     self.Carriers.Data[CARRIERID].CarrierZoneName=Zone
            # self.Carriers.Data[CARRIERID].State.mod_carrier()
            # # For existing carriers, capacity management is handled differently
            # # Only decrease capacity if explicitly requested and zone changed
            # if Zone and trigger_capacity_decrease and Zone != last_zone:
            #     erack_logger.info("Decreasing capacity for zone change: {} -> {}".format(last_zone, Zone))
            #     self.Zones.Data[Zone].capacity_decrease()
            return True
            # if Zone:
            #     if last_zone != Zone:
            #         self.Zones.Data[last_zone].capacity_increase()
            #         self.Zones.Data[Zone].capacity_decrease()

    def check_location_occupied(self, CARRIERLOC):
        """
        Check if a carrier location is already occupied by another carrier
        
        Args:
            CARRIERLOC (str): The carrier location to check
            
        Returns:
            str or None: The carrier ID occupying the location, or None if location is empty
        """
        for carrier_id, carrier in self.Carriers.Data.items():
            if carrier.CarrierLoc == CARRIERLOC:
                return carrier_id
        return None
                

    def carrier_kill(self, CARRIERID):
        e88equipmen_logger.debug("carrier_kill:{}".format(CARRIERID))
        if CARRIERID in self.Carriers.Data:
            self.Zones.Data[self.Carriers.Data[CARRIERID].CarrierZoneName].capacity_increase()
            self.Carriers.Data[CARRIERID].State.kill_carrier()
            while self.Carriers.Data[CARRIERID].State.current != 'none':
                sleep(0.5)
            del self.Carriers.Data[CARRIERID]
            return True
        return False
    
    def carrier_locate(self, CARRIERID):
        if CARRIERID:
            if CARRIERID in self.Carriers.Data:
                self.Carriers.Data[CARRIERID].locate()
                return True
            return False
        else:
            for CarrierID in self.Carriers.Data:
                self.Carriers.Data[CARRIERID].locate()
            return True
    
    def carrier_id_read(self, CARRIERID, CARRIERLOC, IDREADSTATUS):
        if CARRIERID and CARRIERID not in self.Carriers.Data:
            self.Carriers.Data[CARRIERID]=Carrier(self, CARRIERID)
            self.Carriers.Data[CARRIERID].CarrierID=CARRIERID
            self.Carriers.Data[CARRIERID].CarrierLoc=CARRIERLOC
            self.Carriers.Data[CARRIERID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
            self.Carriers.Data[CARRIERID].id_read(CARRIERID, IDREADSTATUS)
            return ''
        else:
            ID=FailureIDGEN(CARRIERLOC, CARRIERID)
            self.Carriers.Data[ID]=Carrier(self, ID)
            self.Carriers.Data[ID].CarrierID=ID
            self.Carriers.Data[ID].InstallTime=datetime.now().strftime('%Y%m%d%H%M%S%f')[:16]
            self.Carriers.Data[ID].id_read(ID, 2)
            return ID
    
    def carrier_rename(self, CARRIERID, NEWCARRIERID):
        return self.Carriers.mod(CARRIERID, NEWCARRIERID)
    
    def zone_capacity_change(self, ZONENAME, CAPACITY):
        self.Zones.Data[ZONENAME].capacity_change(CAPACITY)

    def transfer_cmd(self, COMMANDID, PRIORITY, CARRIERID, CARRIERLOC, DEST):
        if COMMANDID not in self.Transfers.Data:
            self.Transfers.Data[COMMANDID]=TransferCommand(self, COMMANDID)
            self.Transfers.Data[COMMANDID].CarrierID=CARRIERID
            self.Transfers.Data[COMMANDID].CarrierLoc=CARRIERLOC
            if CARRIERID in self.Carriers.Data:
                self.Transfers.Data[COMMANDID].CarrierLoc=self.Carriers.Data[CARRIERID].CarrierLoc
                self.Transfers.Data[COMMANDID].CarrierZoneName=self.Carriers.Data[CARRIERID].CarrierZoneName
            self.Transfers.Data[COMMANDID].Dest=DEST
            self.Transfers.Data[COMMANDID].Priority=PRIORITY
            self.Transfers.Data[COMMANDID].State.queue()

    def transfer_start(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.transfer()
        self.carrier_transfer(self.Transfers.Data[COMMANDID].CarrierID, self.Transfers.Data[COMMANDID].Dest)

    def transfer_pause(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.pause()

    def transfer_resume(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.resume()

    def transfer_complete(self, COMMANDID, DEST=''):
        if DEST:
            self.Transfers.Data[COMMANDID].Dest=DEST
        self.Transfers.Data[COMMANDID].State.complete()
        while self.Transfers.Data[COMMANDID].State.current != 'none':
            sleep(0.5)
        del self.Transfers.Data[COMMANDID]

    def transfer_cancel(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.cancel()

    def transfer_cancel_succ(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.cancel_completed()
        while self.Transfers.Data[COMMANDID].State.current != 'none':
            sleep(0.5)
        del self.Transfers.Data[COMMANDID]

    def transfer_cancel_failed(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.cancel_failed()

    def transfer_abort(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.abort()

    def transfer_abort_succ(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.abort_completed()
        while self.Transfers.Data[COMMANDID].State.current != 'none':
            sleep(0.5)
        del self.Transfers.Data[COMMANDID]

    def transfer_abort_failed(self, COMMANDID):
        self.Transfers.Data[COMMANDID].State.abort_failed()

    def enable_event(self, CEID_list):
        for CEID in CEID_list:
            if CEID in self.registered_collection_events:
                self.registered_collection_events[CEID].enabled=True

    def disable_event(self, CEID_list):
        for CEID in CEID_list:
            if CEID in self.registered_collection_events:
                self.registered_collection_events[CEID].enabled=False

    def set_shelf_state(self, state):
        """Set the shelf state
        
        :param state: Shelf state value
        :type state: int
        
        States:
        1: AVAIL
        2: PROHIBIT  
        3: PICKUP (Manual)
        4: RESERVED (Manual)
        5: RESERVED (AUTO)
        """
        if state in [1, 2, 3, 4, 5]:
            self.ShelfState = state
        else:
            raise ValueError("Invalid shelf state. Must be 1-5 (AVAIL, PROHIBIT, PICKUP(Manual), RESERVED(Manual), RESERVED(AUTO))")
        
    
    
    def process_locstatechg(self, SHELFID, SHELFSTATE_VALUE,REMARK):
        """Process LOCSTATECHG command for specific shelf
        
        :param SHELFID: Shelf identifier (e.g. 'TBD01P01')
        :type SHELFID: str
        :param SHELFSTATE_VALUE: New shelf state value (1-5)
        :type SHELFSTATE_VALUE: int
        :return: Success status
        :rtype: bool
        """
        try:
            # Find the zone containing this shelf
            target_zone = None
            for zonename, zone in self.Zones.Data.items():
                if hasattr(zone, 'ShelfUnit') and SHELFID in zone.ShelfUnit:
                    target_zone = zone
                    break
                elif hasattr(zone, 'StockerUnit') and SHELFID in zone.StockerUnit:
                    target_zone = zone
                    break
            
            if target_zone:
                # Update ShelfState in the zone
                # target_zone.set_shelf_state(SHELFID, SHELFSTATE_VALUE)
                
                # Update ShelfUnit state if it exists
                if hasattr(target_zone, 'ShelfUnit') and SHELFID in target_zone.ShelfUnit:
                    old_state = target_zone.ShelfUnit[SHELFID].get('ShelfUnitState', 1)
                    
                    target_zone.ShelfUnit[SHELFID]['ShelfUnitState']=SHELFSTATE_VALUE
                    e88equipmen_logger.warning(target_zone.ShelfUnit[SHELFID])
                    e88equipmen_logger.warning("self.ShelfState:{}".format(self.ShelfState))
                    
                    self.ShelfState=target_zone.ShelfUnit[SHELFID]['ShelfUnitState']
                    self.CarrierID=target_zone.ShelfUnit[SHELFID]['CarrierID']
                    self.CarrierLoc=target_zone.ShelfUnit[SHELFID]['ShelfUnitID']
                    self.Remark=REMARK
                    #{'CarrierID': u'12-F01', 'ShelfUnitState': 2, 'ShelfUnitID': u'ERACK01-1-1'}
                    #self.CarrierLoc=
                    e88equipmen_logger.warning("self.ShelfState:{}".format(self.ShelfState))
                    e88equipmen_logger.info("LOCSTATECHG: Updated {} from state {} to {}".format(
                        SHELFID, old_state, SHELFSTATE_VALUE))
                    
                    # 觸發ShelfStatusChange事件
                    self.trigger_shelf_status_change()
                    
                return True
            else:
                e88equipmen_logger.warning("LOCSTATECHG: ShelfID {} not found in any zone".format(SHELFID))
                return False
                
        except Exception as e:
            e88equipmen_logger.error("LOCSTATECHG processing error: {}".format(e))
            return False
    
    def _on_rcmd_CARRIERUPDATE(self, CARRIERID, LOT_ID, system, ack_params):
        print("\nget carrierupdate cmd, param:{}".format([CARRIERID, LOT_ID]))
        print("get carrierupdate cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))
        erack_logger.debug("CARRIERID:{}".format(CARRIERID))
        erack_logger.debug("LOT_ID:{}".format(LOT_ID))

        if CARRIERID not in self.Carriers.Data:
            ack_params.append(['CARRIERID', 2])
            print("\nCarrierID not found.\n")
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
        elif self.SCState in [3, 2, 4] and self.Carriers.Data[CARRIERID].CarrierState in [5, 4, 1, 3]:
            obj={}
            obj['remote_cmd']='carrierupdate'
            obj['CarrierID']=CARRIERID
            obj['LotID']=LOT_ID
            obj['system']=system
            obj['ack_params']=ack_params

            
            self.send_response(self.stream_function(2,42)([0, ack_params]), system)

            # if self.remote_commands_callback:
            #     th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
            #     th.setDaemon(True)
            #     th.start()
            # else:
            #     remotecmd_queue.append(obj)

            

            # self.carrier_kill(CARRIERID)
        else:
            print("\nremove cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)

    def _on_rcmd_LOCSTATECHG(self, SHELFID, SHELFSTATE,REMARK,system, ack_params):
        print("\nget locstatechg cmd, param:{}".format([SHELFID, SHELFSTATE]))
        print("get locstatechg cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))

        # 檢查 SC 狀態
        if self.SCState not in [3, 2, 4]:
            print("\nlocstatechg cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
            return

        # 驗證 SHELFSTATE 參數
        if SHELFSTATE not in self.shelf_state_mapping:
            ack_params.append(['SHELFSTATE', 2])
            print("\nInvalid SHELFSTATE: {}.\n".format(SHELFSTATE))
            self.send_response(self.stream_function(2,42)([3, ack_params]), system)
            return

        # 回應 HCACK = 0x04 (非同步已接受指令)
        self.send_response(self.stream_function(2,42)([4, ack_params]), system)

        # 處理指令
        shelf_state_value = self.shelf_state_mapping[SHELFSTATE]
        # success = self.process_locstatechg(SHELFID, shelf_state_value,REMARK)

        # 建立遠端指令物件發送到應用層處理
        obj={}
        obj['remote_cmd']='locstatechg'
        obj['ShelfID']=SHELFID
        obj['ShelfState']=shelf_state_value
        obj['remark']=REMARK
        obj['system']=system
        obj['ack_params']=ack_params
        # obj['success']=success

        # 發送到遠端指令處理
        if self.remote_commands_callback:
            th=threading.Thread(target=self.remote_commands_callback, args=(obj,))
            th.setDaemon(True)
            th.start()
        else:
            remotecmd_queue.append(obj)

        # if success:
        #     print("\nLOCSTATECHG completed successfully for ShelfID: {}\n".format(SHELFID))
        # else:
        #     print("\nLOCSTATECHG failed for ShelfID: {}\n".format(SHELFID))

    def trigger_shelf_status_change(self):
        """Trigger ShelfStatusChange event for a specific zone
        
        :param zone_name: Zone name
        :type zone_name: str
        :param zone_data: Zone data dictionary (optional)
        :type zone_data: dict
        """
        try:
            # # 如果沒有提供zone_data，嘗試從現有的Zone對象獲取
            # if zone_data is None and hasattr(self, 'Zones') and zone_name in self.Zones.Data:
            #     zone = self.Zones.Data[zone_name]
            #     zone_data = {
            #         'ZoneName': zone.ZoneName,
            #         'ZoneCapacity': zone.ZoneCapacity,
            #         'ZoneTotalSize': zone.ZoneSize,
            #         'ZoneType': zone.ZoneType,
            #         'ZoneCarrierLoc': zone.ZoneCarrierLoc,
            #         'ZoneCarrierID': zone.ZoneCarrierID,
            #     }
                
            #     e88equipmen_logger.info("Zone data retrieved from zone object: {}".format(zone_data))
            
            # # 如果還是沒有zone_data，創建一個默認的
            # if zone_data is None:
            #     zone_data = {
            #         'ZoneName': zone_name,
            #         'ZoneCapacity': 0,
            #         'ZoneTotalSize': 0,
            #         'ZoneType': 1,  # 默認為shelf
            #         'ZoneCarrierLoc': '',
            #         'ZoneCarrierID': '',
            #     }
                
            #     e88equipmen_logger.warning("Zone {} not found, using default zone data: {}".format(zone_name, zone_data))
            
            # # 設置ZoneData變量，確保 SV_ZoneData 能正確返回這些資訊
            # self.ZoneData = zone_data
            
            # 觸發ShelfStatusChange事件
            self.trigger_collection_events([ShelfStatusChange])
            
            e88equipmen_logger.info("ShelfStatusChange event triggered")
            
        except Exception as e:
            e88equipmen_logger.error("Error triggering ShelfStatusChange event: {}".format(e))
            traceback.print_exc()

    def on_shelf_state_change(self, shelf_id, carrierID,state, remark):#shelf_id, carrierID,state,remark
        """Handle shelf state change and trigger ShelfStatusChange event
        
        :param zone_name: Zone name
        :type zone_name: str
        :param shelf_id: Shelf ID
        :type shelf_id: str
        :param old_state: Old shelf state
        :type old_state: int
        :param new_state: New shelf state
        :type new_state: int
        """
        try:
            self.CarrierLoc=shelf_id
            self.CarrierID=carrierID
            self.state=state
            self.Remark=remark
            e88equipmen_logger.info("Shelf state change: shelf_id={}, carrierID={},state={},remark -> {}".format(
                shelf_id, carrierID,state, remark))
            
            # 觸發ShelfStatusChange事件
            self.trigger_shelf_status_change()
            
        except Exception as e:
            e88equipmen_logger.error("Error handling shelf state change: {}".format(e))
            traceback.print_exc()

    

    def get_zone_carrier_locations(self, zone_name):
        """Get all carrier locations for a specific zone
        
        :param zone_name: Zone name
        :type zone_name: str
        :return: List of carrier location info dictionaries
        :rtype: list
        """
        carrier_locations = []
        
        try:
            # 遍歷所有 carriers，找到屬於指定 zone 的 carriers
            for carrier_id, carrier_obj in self.Carriers.Data.items():
                if carrier_obj.CarrierZoneName == zone_name:
                    location_info = {
                        'CarrierID': carrier_obj.CarrierID,
                        'CarrierLoc': carrier_obj.CarrierLoc,
                        'CarrierState': carrier_obj.CarrierState,
                        'InstallTime': carrier_obj.InstallTime,
                        'CarrierZoneName': carrier_obj.CarrierZoneName
                    }
                    carrier_locations.append(location_info)
            
            e88equipmen_logger.debug("Zone {} has {} carriers: {}".format(
                zone_name, len(carrier_locations), carrier_locations))
                
        except Exception as e:
            e88equipmen_logger.error("Error getting carrier locations for zone {}: {}".format(zone_name, e))
            traceback.print_exc()
            
        return carrier_locations

    def get_all_zones_carrier_locations(self):
        """Get all carrier locations for all zones
        
        :return: Dictionary with zone names as keys and carrier location lists as values
        :rtype: dict
        """
        all_zones_carriers = {}
        
        try:
            for zone_name in self.Zones.Data.keys():
                all_zones_carriers[zone_name] = self.get_zone_carrier_locations(zone_name)
                
            e88equipmen_logger.debug("All zones carrier locations: {}".format(all_zones_carriers))
                
        except Exception as e:
            e88equipmen_logger.error("Error getting all zones carrier locations: {}".format(e))
            traceback.print_exc()
            
        return all_zones_carriers

    def _on_rcmd_GRATINGCMD(self, ZONEID, system, ack_params, **kwargs):
        """Handle GRATINGCMD remote command for grating sensor control
        
        Args:
            CPNAME1 (str): Command name (GRATINGREST, GRATINGPASS, GRATINSTS)
            CPVAL1 (str): Command value (0 or 1 for RST/PASS, ignored for STS)
            ZONEID (str): Zone identifier
            system: SECS system reference
            ack_params: Acknowledgment parameters
        """
        # self.send_response(self.stream_function(2,42)([4, ack_params]), system)
        e88equipmen_logger.debug("ZONEID:{}".format(ZONEID))
        print("\nget gratingcmd cmd, param:{}".format([kwargs,ZONEID]))
        CPNAME1=""
        CPVAL1=""
        for key, value in kwargs.items():
            e88equipmen_logger.debug("key:{},value:{}".format(key,value))
            CPNAME1=key
            CPVAL1=value
            
        print("get gratingcmd cmd, system:{}, ack_parmas:{}\n".format(system, ack_params))
        
        # # Check SC state
        if self.SCState not in [3, 2, 4]:
            print("\ngratingcmd cmd can not perform now.\n")
            self.send_response(self.stream_function(2,42)([2, ack_params]), system)
            return

        
        
        # Validate CPNAME1 parameter
        valid_commands = ['GRATINGREST', 'GRATINGPASS', 'GRATINGSTS']
        if CPNAME1 not in valid_commands:
            print("\nInvalid CPNAME1: {}. Valid commands: {}\n".format(CPNAME1, valid_commands))
            self.send_response(self.stream_function(2,42)([5, ack_params]), system)  # HCACK = 0x05 (Invalid command)
            return
        
        # Validate CPVAL1 parameter for RST and PASS commands
        if CPNAME1 in ['GRATINGREST', 'GRATINGPASS']:
            if CPVAL1 not in ['0', '1']:
                print("\nInvalid CPVAL1: {} for command: {}. Valid values: 0, 1\n".format(CPVAL1, CPNAME1))
                self.send_response(self.stream_function(2,42)([5, ack_params]), system)  # HCACK = 0x05 (Invalid command)
                return
        
        # Validate ZONEID (this will be checked by erack_mgr)
        if not ZONEID or len(ZONEID.strip()) == 0:
            print("\nInvalid or empty ZONEID: {}\n".format(ZONEID))
            self.send_response(self.stream_function(2,42)([6, ack_params]), system)  # HCACK = 0x06 (Cannot execute)
            return
        
        # Send immediate acknowledgment (HCACK = 0x04: Asynchronous execution in progress)
        self.send_response(self.stream_function(2,42)([4, ack_params]), system)
        
        # Create remote command object for processing
        obj = {}
        obj['remote_cmd'] = 'gratingcmd'
        obj['CPNAME1'] = CPNAME1
        obj['CPVAL1'] = CPVAL1 
        obj['ZONEID'] = ZONEID
        obj['system'] = system
        obj['ack_params'] = ack_params
        
        # Send to remote command processing
        try:
            if self.remote_commands_callback:
                th = threading.Thread(target=self.remote_commands_callback, args=(obj,))
                th.setDaemon(True)
                th.start()
            else:
                remotecmd_queue.append(obj)
                
            print("\nGRATINGCMD {} queued for processing on zone: {}\n".format(CPNAME1, ZONEID))
            
        except Exception as e:
            print("\nError processing GRATINGCMD: {}\n".format(str(e)))
            traceback.print_exc()

