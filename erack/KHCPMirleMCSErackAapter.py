# -*- coding: utf-8 -*-
import collections
import traceback
import threading
import time
import socket
import re
import os
import logging.handlers as log_handler
import logging
import argparse
import semi.e88_mirle_equipment as E88 #can use singleton
import global_variables
from global_variables import Vehicle
from global_variables import output
from global_variables import remotecmd_queue
import tools
from web_service_log import erack_logger
import json
import copy
from pprint import pformat

import queue
import alarms
from web_service_log import *
#from workstation.order_mgr import OrderMgr
from workstation.eq_mgr import EqMgr

'''
| Mirle ShelfStatus | 載具狀態    | status_no | 顏色代碼    | 顏色名稱 | 使用情境       |
|-------------------|------------|-----------|---------|------|------------|
| 1                 | 有貨        | 99        | #D3D3D3 | 灰色   | 載具已安裝，忙碌狀態 |
| 1                 | 無貨        | 0         | #90EE90 | 淺綠色  | 空位，等待載具放入  |
| 1                 | 有Remark    | 1         | #FFFF00 | 黃色   | 有備註的可用狀態   |
| 1                 | 有Remark    | 9         | #930093 | 紫色   | 有備註的特殊可用狀態 |
| 2                 | 有貨/無貨   | 6         | #0000FF | 藍色   | 儲位被禁用      |
| 3                 | 有貨        | 7         | #FFFFFF | 白色   | 人員預約取貨     |
| 4                 | 無貨        | 8         | #FFA500 | 橙色   | 人員預約放貨     |
| 5                 | 有貨       | 2         | #FF00FF | 洋紅色  | 機器預約有載具    |
| 5                 | 無貨       | 3         | #FF00FF | 洋紅色  | 機器預約無載具    
'''


class GetSocketNullString():
    pass

class KHCPMirleMCSErackAapter(threading.Thread):
    def update_params(self, setting):
        self.idx=setting['idx']
        self.device_id=setting['eRackID']
        self.mac=setting['mac']
        self.groupID=setting['groupID'] if setting['groupID'] else setting['eRackID'] #9/26
        self.zone=setting['zone']
        self.link_zone=setting.get('link', '') #v8.24F for SJ
        if not self.link_zone: self.link_zone=self.zone #v8.24F for SJ
        
        
        self.ip=setting['ip']
        self.resert_reseved_time=30
        self.port=int(setting.get('port', 5000))
        #self.func=setting.get('func', '')
        try:
            self.func=json.loads(setting.get('func', {})) #chocp 2023/9/11
        except:
            self.func={}
        self.loc=setting.get('location', '')
        self.type=setting.get('type', '3x4')
        self.zonesize=int(setting.get('zonesize', 12))
        
        res=re.match(r'(\d+)x(\d+)', self.type)  #fix2
        self.rows=int(res.group(1))
        self.columns=int(res.group(2))
        self.slot_num=self.rows*self.columns

        def format_parse(validSlotType, slot_num): #2023/12/26 chocp
            config={}
            if validSlotType:
                slot_type_list=validSlotType.split(',')
                for desc in slot_type_list:
                    key=desc.split(':')[0].strip()
                    config[key]=[]
                    try:
                        value=desc.split(':')[1]
                        for port in value.split('|'):
                            config[key].append(int(port.strip()))
                    except:
                        for port_no in range(1, slot_num+1): #
                            config[key].append(port_no) 
                        pass
            return config #{'8S':[1,2,3], '12S':[7,8,15], '12C':[1,2,3,4,5,6,7,8,9,10,11,12]}

        self.validSlotType=format_parse(setting.get('validCarrierType', ''), self.slot_num) 
        
        #for auto dispatch
        self.autodispatch=setting.get('AutoDispatch', False) #3/17 chi
        self.waterlevelhigh=int(setting.get('WaterLevelHigh', 80)) #3/17 chi
        self.waterlevellow=int(setting.get('WaterLevelLow', 20)) #3/17 chi
        self.returnto=setting.get('ReturnTo', 'None' ) #3/17 chi
        self.batchsize=int(setting.get('BatchSize', 4)) #3/17 chi
        self.water_level_table={} # Mike: 2022/06/14
        if setting.get('alarmEmptyEnable', False):
            self.water_level_table['empty']=alarms.ErackLevelEmptyWarning
        if setting.get('alarmLowEnable', False):
            self.water_level_table['low']=alarms.ErackLevelLowWarning
        if setting.get('alarmHighEnable', False):
            self.water_level_table['high']=alarms.ErackLevelHighWarning
        if setting.get('alarmFullEnable', False):
            self.water_level_table['full']=alarms.ErackLevelFullWarning

    def get_alarm_unitid(self, alarm_code, carrier_loc):
        """Get UnitID based on alarm code configuration
        
        Args:
            alarm_code: The alarm code number
            carrier_loc: The carrier location string
            
        Returns:
            str: UnitID - either carrier_loc (port-level) or self.device_id (zone-level)
        """
        unitid_type=self.alarm_unitid_config.get(alarm_code, 'zone')
        if unitid_type == 'port':
            return carrier_loc
        else:
            return self.device_id
 
    def __init__(self, secsgem_e88_h, setting, Transfers, Carriers, Zones):
        print("*****KHCPMirleMCSErackAapter**************")
        erack_logger.info("*****KHCPMirleMCSErackAapter**************")
        self.model='Shelf'
        self.zonetype=1
        self.secsgem_e88_h=secsgem_e88_h
        
        self.E88_Transfers=Transfers
        self.E88_Carriers=Carriers
        self.E88_Zones=Zones
        self.zonestate='auto'

        self.available=0 #9/26 chocp
        self.water_level=''
        self.last_water_level=''

        self.update_params(setting)
        print(self.device_id, self.rows, self.columns, self.slot_num)

        self.thread_stop=False
        self.sock=0
        self.alarm_table={20002:[], 20003:[], 20051:0, 20005:[]}
        # UnitID type mapping for different alarm codes
        self.alarm_unitid_config={
            20002: 'port',      # Use CarrierLoc for port-level identification
            20003: 'zone',      # Use self.device_id for zone-level
            20051: 'zone',      # Use self.device_id for zone-level
            20005: 'zone',      # Use self.device_id for zone-level
            # Default: 'zone' for unlisted alarm codes
        }
        # Dictionary to record scan requests: {port_idx: {'carrierID': 'xx-xx', 'scan': True, 'timestamp': 'yyyy-mm-dd hh:mm:ss'}}
        self.scan_records={}
        self.associate_queue=collections.deque()
        self.last_erack_status='None'
        self.connected=False
        self.sync=False
        self.syncing_time=0
        self.erack_status='DOWN'
        self.grating_status=""
        self.sendby=[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
        #chocp fix 2021/119
        self.read_carriers=[]
        self.last_carriers=[]
        self.carriers=[]
        self.lots=[]
        self.background_color={
            0:"#90EE90",
            1:"#FFFF00",
            2:"#FF00FF",
            3:"#FF00FF",
            5:"#FF0000",
            6:"#0000FF",
            7:"#FFFFFF",
            8:"#FFA500",
            9:"#930093",
            99:"#D3D3D3",
        }

        for i in range(self.rows):
            for j in range(self.columns):
                self.read_carriers.append({'carrierID':''})
                self.lots.append({'lotID':'', 'stage':'', 'product':'', 'machine':'', 'desc':'',"lpt":"", "qty":"", 'booked':0, 'booked_for':'','recipe':'', 'installed_time':'', 'status_no':0, 'status_name':'Idle','schedule_no':'','background_color':self.background_color.get(0,""),'carrierID_before_scanning':'','scan_request':False})
                self.last_carriers.append({'box_color':'', 'area_id':'', 'checked':1, 'carrierID':'', 'status':'down', 'idx':self.columns*i+j, 'rack_row':i+1, 'rack_col':j+1, 'errorCode':'', 'create_time':0,'direction':'', 'direction_target':'','transfering':False})
                self.carriers.append({'box_color':'', 'area_id':'', 'checked':1, 'carrierID':'', 'status':'down', 'idx':self.columns*i+j, 'rack_row':i+1, 'rack_col':j+1, 'errorCode':'', 'create_time':0,'direction':'', 'direction_target':'','transfering':False})

        try:
            sector=json.loads(setting.get('sector', '{}'))
            for area_id, slots_string in sector.items():
                #print(area_id, slots_string)
                for slot_no_str in slots_string.split(','):
                    slot_no=int(slot_no_str)
                    self.carriers[slot_no-1]['area_id']=area_id
                    self.carriers[slot_no-1]['box_color']=global_variables.color_sectors.get(area_id)
                    self.last_carriers[slot_no-1]['area_id']=area_id
                    self.last_carriers[slot_no-1]['box_color']=global_variables.color_sectors.get(area_id)
        except:
            traceback.print_exc()
            pass

        self.zone_list={}
        self.turn=0 #every 3 echo, update 1 relative lot info
        self.begin=0
        self.end=0

        self.raw_logger=logging.getLogger(self.device_id+'_raw') # Mike: 2021/05/17
        for h in self.raw_logger.handlers[:]: # Mike: 2021/09/22
            self.raw_logger.removeHandler(h)
            h.close()
        self.raw_logger.setLevel(logging.DEBUG)

        fileHandler=log_handler.TimedRotatingFileHandler(os.path.join("log", "Gyro_{}_raw.log".format(self.device_id)), when='midnight', interval=1, backupCount=7)
        fileHandler.setLevel(logging.INFO)
        fileHandler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s]: %(message)s"))
        self.raw_logger.addHandler(fileHandler)

        self.heart_beat=0
        threading.Thread.__init__(self)
        self.lock=threading.Lock()

    def trigger_alarm_by_type(self, alarm_class, *args, **kwargs):
        """根據報警類型觸發相應的報警處理方式並返回報警實例
        
        Warning 類型的報警使用 UnitAlarmSet 上報
        非 Warning 類型的報警使用 AlarmSet 上報
        
        :param alarm_class: 報警類別
        :param args: 位置參數
        :param kwargs: 關鍵字參數
        :return: 報警實例（用於 raise）
        """
        try:
            # 查看已知的 Warning 類型報警
            warning_alarms = [
                alarms.ErackLevelEmptyWarning,
                alarms.ErackLevelLowWarning,
                alarms.ErackLevelHighWarning,
                alarms.ErackLevelFullWarning,
                alarms.ConnectWarning,
                alarms.SocketFormatWarning,
                alarms.SocketNullStringWarning,
                alarms.LinkLostWarning,
            ]
            
            # 定義報警碼映射
            alarm_codes = {
                alarms.ErackLevelEmptyWarning: 20055,
                alarms.ErackLevelLowWarning: 20054,
                alarms.ErackLevelHighWarning: 20052,
                alarms.ErackLevelFullWarning: 20053,
                alarms.ConnectWarning: 30001,
                alarms.SocketFormatWarning: 30004,
                alarms.SocketNullStringWarning: 30002,
                alarms.LinkLostWarning: 30003,
                alarms.ErackOffLineWarning: 20051,
                alarms.SCSyntaxWarning: 30005,
            }
            
            # 定義報警文本映射
            alarm_texts = {
                alarms.ErackLevelEmptyWarning: 'Erack water level empty',
                alarms.ErackLevelLowWarning: 'Erack water level low',
                alarms.ErackLevelHighWarning: 'Erack water level high',
                alarms.ErackLevelFullWarning: 'Erack water level full',
                alarms.ConnectWarning: 'Rack connect fail',
                alarms.SocketFormatWarning: 'receive format error from socket',
                alarms.SocketNullStringWarning: 'receive null string from socket',
                alarms.LinkLostWarning: 'linking timeout',
                alarms.ErackOffLineWarning: 'Erack offline',
                alarms.SCSyntaxWarning: 'Erack syntax error',
            }
            
            # 根據報警級別選擇處理方式
            if alarm_class in warning_alarms:
                # Warning 類型使用 UnitAlarmSet
                erack_logger.info("Triggering Warning alarm {} via UnitAlarmSet".format(alarm_class.__name__))
                
                # 提取必要的參數
                unit_id = args[0] if args else 'Unknown'
                alid = alarm_codes.get(alarm_class, 0)
                altx = alarm_texts.get(alarm_class, 'Unknown alarm')
                
                # 直接調用 unit_alarm_set 方法
                if hasattr(self.secsgem_e88_h, 'unit_alarm_set'):
                    self.secsgem_e88_h.unit_alarm_set(alid, unit_id, altx)
                else:
                    erack_logger.warning("Handler does not have unit_alarm_set method")
                
                # 創建報警實例但不觸發 notify（因為已經通過 unit_alarm_set 觸發了）
                alarm_instance = alarm_class.__new__(alarm_class)
                alarm_instance.level = 'Warning'
                alarm_instance.code = alid
                alarm_instance.txt = altx
                return alarm_instance
                    
            else:
                # 非 Warning 類型創建實例並觸發 AlarmSet（通過 notify 方法）
                erack_logger.info("Triggering non-Warning alarm {} via AlarmSet".format(alarm_class.__name__))
                
                # 創建並返回報警實例（構造函數會自動調用 notify）
                return alarm_class(*args, **kwargs)
                
        except Exception as e:
            erack_logger.error("Failed to trigger alarm: {}".format(e))
            traceback.print_exc()
            
            # 如果出錯，回退到原有的處理方式
            try:
                return alarm_class(*args, **kwargs)
            except:
                # 如果完全失敗，創建一個基本的異常實例
                return alarm_class.__new__(alarm_class)

    def zone_capacity_change(self, zonename, change): # Mike: 2022/06/14
        if change == 'Inc':
            self.E88_Zones.Data[zonename].capacity_increase()
        elif change == 'Dec':
            self.E88_Zones.Data[zonename].capacity_decrease()
        elif isinstance(change, int):
            self.E88_Zones.Data[zonename].zone_capacity_change(change)
        else:
            pass

        try:
            if zonename in global_variables.SectorSettings:
                size=self.E88_Zones.Data[zonename].ZoneSize
                high=size * global_variables.SectorSettings[zonename]['waterLevelHigh'] / 100
                low=size * global_variables.SectorSettings[zonename]['waterLevelLow'] / 100
                valid=size - self.E88_Zones.Data[zonename].ZoneCapacity
                level=None
                if valid == 0:
                    level='empty'
                elif valid < low:
                    level='low'
                elif valid < high:
                    level='normal'
                elif valid < size:
                    level='high'
                else:
                    level='full'
                # print(zonename, size, high, low, valid, level, self.E88_Zones.Data[zonename].WaterLevel)
                if self.E88_Zones.Data[zonename].WaterLevel != level:
                    if level in global_variables.SectorSettings[zonename]['water_level_table']:
                        # 使用新的報警觸發方法
                        self.trigger_alarm_by_type(
                            global_variables.SectorSettings[zonename]['water_level_table'][level],
                            zonename, 
                            handler=self.secsgem_e88_h
                        )
                    self.E88_Zones.set(zonename, {'WaterLevel': level})
        except:
            traceback.print_exc()

    def notify_panel(self, force=False):
        try:
            n=0
            m=0
            mCarriers=[]
            check=True
            for idx, carrier in enumerate(self.carriers):
                #mCarriers.append(carrier) #big bug: 2021/2/21 chocp
                
                # carrier['state'] = self.lots[idx]['state']
                mCarriers.append(copy.deepcopy(carrier))
                
                mCarriers[idx]['lot']=self.lots[idx]
                #print(carrier['status'], carrier['carrierID'], self.lots[idx]['booked'])
                if carrier['status'] == 'up' and carrier['carrierID'] == '': #9/26 chocp
                    m+=1   #chi 2022/09/19 for water level warning without booking 
                    if not self.lots[idx]['booked']:
                        n+=1

            if self.erack_status == 'DOWN':
                self.available=0
            else:
                self.available=n

            if global_variables.filter =='erack':
                check=False if not force else True

            if check:
                # Add error handling for socket communication
                try:
                    # erack_logger.info("eRackStatusUpdate: {}".format(mCarriers))
                    
                    output('eRackStatusUpdate', {
                            'idx':self.idx,
                            'DeviceID':self.device_id,
                            'MAC':self.mac,
                            'IP':self.ip,
                            'Status':self.erack_status,
                            'carriers':mCarriers,
                            'SlotNum':self.slot_num,
                            'StockNum':self.slot_num-self.available
                            })
                except Exception as e:
                    erack_logger.debug("Error sending status update: {}".format(e))
                    # Don't raise exception, just log and continue

            if m == 0:
                self.water_level='full'

            elif m < self.slot_num-self.slot_num*self.waterlevelhigh/100:
                self.water_level='high'

            elif m < self.slot_num-self.slot_num*self.waterlevellow/100:
                self.water_level='medium'

            elif m<self.slot_num:
                self.water_level='low'

            elif m == self.slot_num:
                self.water_level='empty'
            else:
                pass

            if self.last_water_level != self.water_level:
                if self.water_level in self.water_level_table:
                    # 使用新的報警觸發方法
                    self.trigger_alarm_by_type(
                        self.water_level_table[self.water_level],
                        self.device_id,
                        handler=self.secsgem_e88_h
                    )
                self.last_water_level=self.water_level
            pass

        except Exception as e:
            erack_logger.error('notify_panel_fail: {}'.format(e))

    def set_machine_info(self, port_no, dest, vehicle_id=''): #chocp add 9/24
        print('set_machine_info', port_no, dest)

        
        
        if global_variables.erack_version == "KHCP":
            if dest != "": 
                erack_logger.warning("=dest=:{}".format(dest))
                port_carrier_ID=self.carriers[port_no-1].get('carrierID',"")
                erack_logger.warning("port_carrier_ID:{}".format(port_carrier_ID))
                # self.lots[port_no-1]['machine']=dest + ' by {}'.format(vehicle_id) 
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']=vehicle_id
                self.lots[port_no-1]['desc']="{} Waiting transfer,{} 等待運送".format(port_carrier_ID,port_carrier_ID)
                self.lots[port_no-1]['status_no']=2
                self.lots[port_no-1]['background_color']=self.background_color.get(2,"")
                self.lots[port_no-1]['status_name']='Busy(Waiting Pick)'
            else:

                erack_logger.warning("=dest=:{}".format(dest))
                port_carrier_ID=self.carriers[port_no-1].get('carrierID',"")
                erack_logger.warning("port_carrier_ID:{}".format(port_carrier_ID))
                self.lots[port_no-1]['booked']=0
                self.lots[port_no-1]['booked_for']=""
                if port_carrier_ID != "":
                    
                    self.lots[port_no-1]['desc']="{} Installed,{} 放置".format(port_carrier_ID,port_carrier_ID)
                    self.lots[port_no-1]['status_no']=99
                    self.lots[port_no-1]['background_color']=self.background_color.get(99,"")
                    self.lots[port_no-1]['status_name']='Busy'
                else:
                    self.lots[port_no-1]['desc']="Waiting FOUP Move In,請放FOUP"
                    self.lots[port_no-1]['status_no']=0
                    self.lots[port_no-1]['background_color']=self.background_color.get(0,"")
                    self.lots[port_no-1]['status_name']='Idle'

            
            
        else:
            if vehicle_id:
                    self.lots[port_no-1]['machine']=dest + ' by {}'.format(vehicle_id) 
            else:
                self.lots[port_no-1]['machine']=dest
        
        self.notify_panel()

    def set_booked_flag(self, port_no, flag=False, vehicle_id='', source='',directionBy='',carrierID='',byWeb=False): #2022/3/18 #Booked
        print('set_booked_flag', port_no, flag)

        if global_variables.erack_version == "KHCP":
            erack_logger.warning("byWe:{}".format(byWeb))
            if flag:
                erack_logger.warning("port_no:{}".format(port_no))
                erack_logger.warning("from book carrierID:{}".format(carrierID))
                port_carrier_ID=self.carriers[port_no-1].get('carrierID',"")
                erack_logger.warning("port_carrier_ID:{}".format(port_carrier_ID))
                erack_logger.warning("==========directionBy == '////////////source'==========")
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']=vehicle_id
                if byWeb:
                    if port_carrier_ID != "":
                        shelf_state=3
                        desc_message="{} Waiting OP transfer,{} 等待OP運送".format(port_carrier_ID,port_carrier_ID)
                        status_name="Busy(Waiting OP Transfer)"
                        self.lots[port_no-1]['status_no']=7
                        self.lots[port_no-1]['background_color']=self.background_color.get(7,"")
                    else:
                        shelf_state=4
                        desc_message="Waiting OP Drop,請放FOUP,Waiting FOUP Move In,等待OP放貨"
                        status_name="Busy(Waiting OP Drop)"
                        self.lots[port_no-1]['status_no']=8
                        self.lots[port_no-1]['background_color']=self.background_color.get(8,"")
                    self.lots[port_no-1]['desc']=desc_message
                else:
                    if port_carrier_ID != "":
                        shelf_state=5
                        desc_message="{} Waiting transfer,{} 等待運送".format(port_carrier_ID,port_carrier_ID)
                        status_name="Busy(Waiting Pick)"
                        self.lots[port_no-1]['status_no']=2
                        self.lots[port_no-1]['background_color']=self.background_color.get(2,"")
                    else:
                        shelf_state=5
                        desc_message="per {} Waiting transfer,per {} 等待運送".format(carrierID,carrierID)
                        status_name="Busy(Waiting Drop)"
                        self.lots[port_no-1]['status_no']=3
                        self.lots[port_no-1]['background_color']=self.background_color.get(3,"")
                    self.lots[port_no-1]['desc']=desc_message
                
                
                self.lots[port_no-1]['status_name']=status_name
                res, CarrierLoc=tools.print_rackport_format(self.device_id, port_no, self.rows, self.columns)
                self.locstatechg_update(CarrierLoc,port_carrier_ID,shelf_state,"")
            else:
                self.lots[port_no-1]['booked']=0
                self.lots[port_no-1]['booked_for']=''
                
                    
                
                # Check carrierID exists to determine correct status
                if self.lots[port_no-1]['status_name'] != 'alarm':
                    shelf_state=1
                    port_carrier_ID=self.carriers[port_no-1].get('carrierID',"")
                    if port_carrier_ID != "":
                        
                        self.lots[port_no-1]['status_no']=99
                        self.lots[port_no-1]['desc']='{} Installed,{} 放置'.format(port_carrier_ID,port_carrier_ID)
                        self.lots[port_no-1]['background_color']=self.background_color.get(99,"")
                        self.lots[port_no-1]['status_name']='Busy'
                    else:
                        self.lots[port_no-1]['status_no']=0
                        self.lots[port_no-1]['desc']='Waiting FOUP Move In,請放FOUP'
                        self.lots[port_no-1]['background_color']=self.background_color.get(0,"")
                        self.lots[port_no-1]['status_name']='Idle'
                    res, CarrierLoc=tools.print_rackport_format(self.device_id, port_no, self.rows, self.columns)
                    self.locstatechg_update(CarrierLoc,port_carrier_ID,shelf_state,"")
        else:
            if flag:
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']=vehicle_id
                self.lots[port_no-1]['desc']=vehicle_id + ' from {}'.format(source) if source else ''
                
                
            else:
                self.lots[port_no-1]['booked']=0
                self.lots[port_no-1]['booked_for']=''
                if self.lots[port_no-1]['status_name'] != 'alarm':
                    self.lots[port_no-1]['desc']=''
                
           

        

        self.notify_panel()

    def locstatechg_update(self, shelf_id, carrierID,shelf_state_value,remark):
        """Update shelf state for LOCSTATECHG command
        
        :param shelf_id: Shelf identifier (e.g. 'TBD01P01')
        :type shelf_id: str
        :param shelf_state_value: New shelf state value (1-5)
        :type shelf_state_value: int
        :return: Success status
        :rtype: bool
        """
        try:
            erack_logger.info("LOCSTATECHG: Processing ShelfID={}, ShelfState={}".format(
                shelf_id, shelf_state_value))
            
            # 檢查是否為此設備的儲位
            if not shelf_id.startswith(self.device_id):
                erack_logger.debug("LOCSTATECHG: ShelfID {} does not belong to device {}".format(
                    shelf_id, self.device_id))
                return False
            
            # 查找對應的 zone 並更新 ShelfUnit
            for zonename in self.zone_list:
                if shelf_id in self.zone_list[zonename]:
                    if zonename in self.E88_Zones.Data:
                        # 更新 ShelfUnit 的 ShelfUnitState
                        if shelf_id in self.E88_Zones.Data[zonename].ShelfUnit:
                            old_state = self.E88_Zones.Data[zonename].ShelfUnit[shelf_id].get('ShelfUnitState', 1)
                            self.E88_Zones.Data[zonename].ShelfUnit[shelf_id]['ShelfUnitState'] = shelf_state_value
                            
                            erack_logger.info("LOCSTATECHG: Updated ShelfUnit {}: state {} -> {}".format(
                                shelf_id, old_state, shelf_state_value))
                            
                            if old_state != shelf_state_value:
                                # 同步更新 Zone 的 ShelfState - Thread Safe
                                if hasattr(self.E88_Zones.Data[zonename], 'set_shelf_state'):
                                    self.lock.acquire()
                                    try:
                                        self.E88_Zones.Data[zonename].set_shelf_state(shelf_id,carrierID, shelf_state_value,remark)
                                    finally:
                                        self.lock.release()
                                
                                # 檢查是否需要非阻塞執行 pickupauth (當 shelf_state_value == 3)
                                if shelf_state_value == 3:
                                    try:
                                        # 從 shelf_id 中提取數字部分作為 shelf_no
                                        # shelf_id 格式如: TBD01P01, TBD01P02 等
                                        match = re.search(r'P(\d+)', shelf_id)
                                        if match:
                                            shelf_no = int(match.group(1))
                                        else:
                                            # 備用解析方法：取最後兩位數字
                                            shelf_no = int(shelf_id[-2:]) if shelf_id[-2:].isdigit() else int(shelf_id[-1])
                                        
                                        erack_logger.info("LOCSTATECHG: Parsed shelf_no {} from shelf_id {}".format(
                                            shelf_no, shelf_id))
                                        
                                        # 非阻塞執行 pickupauth
                                        def _execute_pickupauth():
                                            try:
                                                erack_logger.info("LOCSTATECHG: Starting non-blocking pickupauth for shelf_id: {}, shelf_no: {}".format(
                                                    shelf_id, shelf_no))
                                                self.pickupauth(shelf_no)
                                                erack_logger.info("LOCSTATECHG: Non-blocking pickupauth completed for shelf_id: {}, shelf_no: {}".format(
                                                    shelf_id, shelf_no))
                                            except Exception as e:
                                                erack_logger.error("LOCSTATECHG: Error executing pickupauth for shelf_id {}: {}".format(
                                                    shelf_id, e))
                                                traceback.print_exc()
                                        
                                        pickup_thread = threading.Thread(target=_execute_pickupauth)
                                        pickup_thread.setDaemon(True)
                                        pickup_thread.start()
                                        erack_logger.info("LOCSTATECHG: Started non-blocking pickupauth thread for shelf_id: {}".format(shelf_id))
                                        
                                    except Exception as e:
                                        erack_logger.error("LOCSTATECHG: Failed to parse shelf_no from shelf_id {} or start pickupauth thread: {}".format(
                                            shelf_id, e))
                                        traceback.print_exc()
                            else:
                                erack_logger.debug("old_state:{} == new_state:{} no need report".format(old_state,shelf_state_value))
                                return False
                            
                            erack_logger.info("LOCSTATECHG: Successfully updated ShelfID {} to state {}".format(
                                shelf_id, shelf_state_value))
                            return True
                        else:
                            erack_logger.warning("LOCSTATECHG: ShelfUnit {} not found in zone {}".format(
                                shelf_id, zonename))
                            return False
                    break
            else:
                erack_logger.warning("LOCSTATECHG: ShelfID {} not found in device {} zone list".format(
                    shelf_id, self.device_id))
                return False
                
        except Exception as e:
            erack_logger.error("LOCSTATECHG processing error: {}".format(e))
            traceback.print_exc()
            return False

    def eRackStatusUpdate(self):
        carrier_change=False
        states=[]
        for idx, carrier in enumerate(self.carriers):
            #only update to host if carrier status change
            sendby=0
            # 9/19, 9/21
            rack_id=self.device_id
            port_no=idx+1
            # erack_logger.info("port_no: {}".format(port_no))
            zonename=carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id

            res, CarrierLoc=tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
            if not res:
                # 使用新的報警觸發方法，避免重複觸發
                alarm_instance = self.trigger_alarm_by_type(alarms.SCSyntaxWarning, rack_id, handler=self.secsgem_e88_h)
                raise alarm_instance

            h_vehicle=None
            if Vehicle.h != 0:
                for vehicle_id, h_vehicle in Vehicle.h.vehicles.items():
                    if h_vehicle.AgvState in ['Acquiring', 'Depositing'] and h_vehicle.action_in_run['target'] == CarrierLoc: #have bug
                        sendby=1
                        break
                else:
                    h_vehicle=None
                    
            if self.erack_status == 'DOWN':
                carrier['status']='down'
                carrier['carrierID']=''
                carrier['checked']=0

            if carrier['status'] == 'down':
                erack_logger.debug("carrier 1: {}".format(carrier))
                
                erack_logger.info("CarrierLoc: {}".format(CarrierLoc))
                erack_logger.info("idx: {}".format(idx))
                
                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['StockerUnitState']=3
                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                # Synchronize CarrierID of ShelfUnit.
                self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                
                #for rack update
                state={'SlotID': idx+1, 'Status':'Fail'}
                states.append(state)
                #for port update
                if self.last_carriers[idx]!=carrier:
                    carrier_change=True
                    # E82.report_event(self.secsgem_e82_h, E82.PortStatusUpdate, {'RackID':self.device_id , 'SlotID':state['SlotID'], 'SlotStatus':state['Status'], 'SendBy': sendby})
                    #carrier['carrierID'] not in self.E88_Carriers.Data:
                    if carrier['checked'] and CarrierLoc not in self.E88_Carriers.Mapping: #if rfid read error,rfid 讀取失敗,then launch movin event
                        if carrier['carrierID'].startswith(('UNKF', 'UNKD', 'UNKS', 'UNKE','UN')):
                            FAILUREID=carrier['carrierID']
                        else:
                            FAILUREID=E88.FailureIDGEN(CarrierLoc, carrier['carrierID'])
                        self.read_carriers[idx]['carrierID']=FAILUREID
                        self.E88_Carriers.Mapping[CarrierLoc]=self.read_carriers[idx]['carrierID']
                        self.E88_Carriers.add(FAILUREID)
                        datasets={}
                        datasets['CarrierID']=FAILUREID
                        datasets['CarrierLoc']=CarrierLoc
                        datasets['CarrierIDRead']=carrier['carrierID']
                        datasets['CarrierZoneName']=zonename
                        datasets['CarrierDeviceName']=self.device_id
                        datasets['HandoffType']=sendby+1
                        datasets['PortType']=self.type # Mike: 2022/04/15
                        self.E88_Carriers.set(FAILUREID, datasets)
                        if carrier['carrierID'].startswith(('UNKF')):
                            self.E88_Carriers.Data[FAILUREID].id_read(FAILUREID, 1)
                        elif carrier['carrierID'].startswith(('UNKD')):
                            self.E88_Carriers.Data[FAILUREID].id_read(FAILUREID, 2)
                        else:
                            self.E88_Carriers.Data[FAILUREID].id_read(FAILUREID, 1)
                        self.E88_Carriers.Data[FAILUREID].State.wait_in()
                        self.zone_capacity_change(zonename, 'Dec')
                        self.E88_Carriers.Data[FAILUREID].State.transfer()
                        self.E88_Carriers.Data[FAILUREID].State.store()
                        if h_vehicle and global_variables.TSCSettings.get('Safety', {}).get('TrBackReqCheck', 'yes').lower() == 'yes':
                            h_vehicle.adapter.robot_check_control(False)


                    if CarrierLoc not in self.alarm_table[20002]: #if rfid read error,rfid 讀取失敗,then launch movin event
                        datasets={}
                        alarm_info = "Error Message,錯誤信息"
                        if "UNKF" in carrier['carrierID']:
                            alarm_info = "rfid read error,rfid 讀取失敗"#duplicate cst id,cst id 重複
                        elif "UNKD" in carrier['carrierID']:
                            alarm_info = "duplicate cst id,cst id 重複"#duplicate cst id,cst id 重複
                        datasets['UnitType']='Rack'
                        datasets['UnitID']=self.get_alarm_unitid(20002, CarrierLoc)
                        datasets['Level']='Error'
                        datasets['SubCode']=20002
                        datasets['CarrierLoc']=CarrierLoc
                        self.E88_Zones.Data[zonename].zone_alarm_set(20002, True, datasets)
                        self.alarm_table[20002].append(CarrierLoc)
                        # Update corresponding slot alarm status
                        self.handle_slot_alarm_status(20002, idx, alarm_info, True)

            elif carrier['carrierID'] == '':
                # Carrier abnormal removal check logic - check before any status modification
                if self.lots[idx]['scan_request'] == False:
                    if self.last_carriers[idx]['carrierID'] != '' :  # Carrier was actually removed (from having carrier to no carrier)
                        current_status_no = self.lots[idx].get('status_no', -1)
                        erack_logger.warning("current_status_no:{}".format(current_status_no))
                        if current_status_no not in [2,7,1,9,5]:  # Not removed during booking state
                            # Trigger abnormal removal alarm
                            erack_logger.warning("Carrier removed abnormally from {} with status_no {} (should be 2 or 7 for normal removal)".format(CarrierLoc, current_status_no))

                            # Set error status
                            self.lots[idx]['status_no']=5
                            self.lots[idx]['status_name']='alarm'
                            self.lots[idx]['desc']='Carrier removed abnormally,載具異常移除'
                            self.lots[idx]['background_color']=self.background_color.get(5, "")

                            erack_logger.info("Set status_no to 5 for abnormal carrier removal at {} (previous status_no: {})".format(CarrierLoc, current_status_no))
                        else:
                            self.carriers[idx]['create_time']=0 #for auto dispatch
                            self.lots[idx]['installed_time']=""
                            self.lots[idx]['status_no']=0
                            self.lots[idx]['background_color']=self.background_color.get(1, "")#Waiting FOUP Move In,請放FOUP
                            self.lots[idx]['status_name']='Idle'
                            self.lots[idx]['desc']='Waiting FOUP Move In,請放FOUP'
                            self.lots[port_no-1]['booked']=0
                            self.lots[port_no-1]['booked_for']=''

                    # Continue with original carrier removal logic
                    # erack_logger.debug("carrier 2: {}".format(carrier))
                    self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['StockerUnitState']=1
                    self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                    # Synchronize CarrierID of ShelfUnit.
                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                    # Only reset ShelfUnitState to 1 if not in special states (like RESERVED=4)
                    current_state = self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc].get('ShelfUnitState', 1)
                    # if current_state not in [4]:  # Don't override RESERVED state
                    #     self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['ShelfUnitState']=1
                    #     erack_logger.debug("ShelfUnitState reset to 1 for {} (previous state: {})".format(CarrierLoc, current_state))
                    # else:
                    #     erack_logger.debug("Keeping ShelfUnitState {} for {} (RESERVED state preserved)".format(current_state, CarrierLoc))
                    #for rack update
                    state={'SlotID': idx+1, 'Status':'None'}
                    states.append(state)
                    
                    #for port update
                    if self.last_carriers[idx]!=carrier:
                        carrier_change=True
                        # E82.report_event(self.secsgem_e82_h, E82.PortStatusUpdate, {'RackID':self.device_id , 'SlotID':state['SlotID'], 'SlotStatus':state['Status'], 'SendBy': sendby})
                        if CarrierLoc in self.E88_Carriers.Mapping:
                            print(CarrierLoc, self.E88_Carriers.Mapping[CarrierLoc])
                            if self.E88_Carriers.Mapping[CarrierLoc] in self.E88_Carriers.Data:
                                datasets={}
                                datasets['HandoffType']=sendby+1
                                self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                # Check carrier state machine current state to avoid calling kill_carrier in none state
                                current_state = self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.current
                                if self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].CarrierState == 3:
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.remove()
                                elif current_state != 'none':
                                    erack_logger.warning("scan_request:{}".format(self.lots[idx]['scan_request']))
                                    erack_logger.warning("carrierID_before_scanning:{}".format(self.lots[idx]['carrierID_before_scanning']))
                                    # Only call kill_carrier when not in none state
                                    erack_logger.warning("do kill carrier")
                                    self.locstatechg_update(CarrierLoc,"",1,"")
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.kill_carrier()

                                else:
                                    erack_logger.debug("warning: carrier {} in location {} is already in none state, skip kill_carrier".format(self.E88_Carriers.Mapping[CarrierLoc], CarrierLoc))
                                    
                                self.E88_Carriers.delete(self.E88_Carriers.Mapping[CarrierLoc])
                                
                                self.zone_capacity_change(zonename, 'Inc')
                                if CarrierLoc in self.E88_Carriers.Mapping:
                                    del self.E88_Carriers.Mapping[CarrierLoc]
                                self.read_carriers[idx]['carrierID']=''

                        #add cacel order when carrier remove 2023/1/17
                        if global_variables.RackNaming in [13,35] and sendby==0:
                            carrierID=self.last_carriers[idx]['carrierID']
                            if carrierID:
                                WorkID=EqMgr.getInstance().orderMgr.query_work_list_by_carrierID(carrierID)
                                if WorkID:
                                    obj={'remote_cmd':'work_cancel', 'WorkID':WorkID}
                                    remotecmd_queue.append(obj)
                                if global_variables.field_id == 'USG3':
                                    erack_WorkID=EqMgr.getInstance().orderMgr.query_erack_work_list_by_carrierID(carrierID)
                                    if erack_WorkID:
                                        obj={'CommandID':erack_WorkID}
                                        EqMgr.getInstance().orderMgr.cancel_transfer(obj)
                                        # print('>>carrier_removed:{}'.format(obj))
                                        # carrier['cmd_send']=False

                    if CarrierLoc in self.alarm_table[20002]: #if rfid read error,rfid 讀取失敗,then launch movin event
                        datasets={}
                        datasets['UnitType']='Rack'
                        datasets['UnitID']=self.get_alarm_unitid(20002, CarrierLoc)
                        datasets['Level']='Error'
                        datasets['SubCode']=20002
                        datasets['CarrierLoc']=CarrierLoc
                        self.E88_Zones.Data[zonename].zone_alarm_set(20002, False, datasets)
                        self.alarm_table[20002].remove(CarrierLoc)
                        # Clear corresponding slot alarm status
                        self.handle_slot_alarm_status(20002, idx, '', False)

                

            else:

                # erack_logger.debug("carrier 3: {}".format(carrier))
                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['StockerUnitState']=2
                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                # Synchronize CarrierID of ShelfUnit.
                self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID']=carrier['carrierID']
                #for rack update
                state={'SlotID': idx+1, 'Status':carrier['carrierID']}
                states.append(state)

                

                if self.last_carriers[idx]!=carrier:
                    #print('diff', self.last_carriers[idx], carrier)
                    carrier_change=True
                    if carrier['checked']: #if rfid read error,rfid 讀取失敗,then launch movin event
                        
                        if global_variables.TSCSettings.get('Other', {}).get('RTDCarrierLocateCheck','yes') != 'yes': #Sean for UMC 23/12/27
                            for work in EqMgr.getInstance().orderMgr.work_list:
                                if work['CarrierID'] == carrier['carrierID']:
                                    EqMgr.getInstance().orderMgr.update_work_location(work['WorkID'], CarrierLoc)
                                #print(work)
                        if h_vehicle and global_variables.TSCSettings.get('Safety', {}).get('TrBackReqCheck', 'yes').lower() == 'yes':
                            h_vehicle.adapter.robot_check_control(True)

                        if carrier['carrierID'] not in self.E88_Carriers.Data:
                            # erack_logger.debug("carrier 3.1: {}".format(self.E88_Carriers.Data))
                            if CarrierLoc not in self.E88_Carriers.Mapping:
                                erack_logger.debug("carrier 3.1.1: {}".format(self.E88_Carriers.Mapping))

                                if not carrier['carrierID'].startswith('UN'):
                                    current_status_no = self.lots[idx].get('status_no', -1)
                                    erack_logger.warning("current_status_no:{}".format(current_status_no))

                                    if current_status_no in [3,8,5]:
                                        self.carriers[idx]['create_time']=time.time() #for auto dispatch
                                        self.lots[idx]['installed_time']=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.carriers[idx]['create_time']))
                                        self.lots[idx]['status_no']=99
                                        self.lots[idx]['background_color']=self.background_color.get(99,"")
                                        self.lots[idx]['status_name']='Busy'
                                        self.lots[idx]['desc']='{} Installed,{} 放置'.format(carrier['carrierID'],carrier['carrierID'])
                                        self.lots[idx]['booked']=0
                                        res, CarrierLoc=tools.print_rackport_format(rack_id, idx+1, self.rows, self.columns)
                                        self.locstatechg_update(CarrierLoc, carrier['carrierID'], 1, "")
                                    else:
                                        self.carriers[idx]['create_time']=time.time() #for auto dispatch
                                        self.lots[idx]['installed_time']=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.carriers[idx]['create_time']))
                                        self.lots[idx]['status_no']=5
                                        self.lots[idx]['background_color']=self.background_color.get(5,"")
                                        self.lots[idx]['status_name']='alarm'
                                        self.lots[idx]['desc']='Put it up without booking'
                                        self.lots[idx]['booked']=0
                                        res, CarrierLoc=tools.print_rackport_format(rack_id, idx+1, self.rows, self.columns)
                                        # self.locstatechg_update(CarrierLoc, carrier['carrierID'], 1, "")
                                    

                                self.E88_Carriers.Mapping[CarrierLoc]=carrier['carrierID']
                                self.read_carriers[idx]['carrierID']=carrier['carrierID']
                                self.E88_Carriers.add(self.E88_Carriers.Mapping[CarrierLoc])
                                datasets={}
                                datasets['CarrierID']=self.E88_Carriers.Mapping[CarrierLoc]
                                datasets['CarrierLoc']=CarrierLoc
                                datasets['CarrierIDRead']=self.E88_Carriers.Mapping[CarrierLoc]
                                datasets['CarrierZoneName']=zonename
                                datasets['CarrierDeviceName']=self.device_id
                                datasets['HandoffType']=sendby+1
                                datasets['PortType']=self.type # Mike: 2022/04/15
                                self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                erack_logger.debug("self.E88_Carriers.Mapping[{}]: {}".format(CarrierLoc,self.E88_Carriers.Mapping[CarrierLoc]))
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 0)
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.wait_in()
                                
                                self.zone_capacity_change(zonename, 'Dec')
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.transfer()
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.store()

                                


                                if global_variables.field_id == 'USG3':  #for USG3 2023/12/15
                                    global_variables.bridge_h.report({'event':'CarrierStored', 'data':{
                                        'CarrierID':datasets['CarrierID'],
                                        'CarrierLoc':datasets['CarrierLoc'],
                                        'HandoffType':datasets['HandoffType']}})
                            else:
                                
                                
                                erack_logger.warning("self.lots[{}]['scan_request']:{}".format(idx,self.lots[idx]['scan_request']))
                                erack_logger.warning("self.lots[{}]['carrierID_before_scanning']:{}".format(idx,self.lots[idx]['carrierID_before_scanning']))
                                erack_logger.warning("carrier['carrierID']:{}".format(carrier['carrierID']))
                                old_carrier_id=self.E88_Carriers.Mapping[CarrierLoc]
                                
                                erack_logger.debug("carrier 3.1.2: {}".format(self.E88_Carriers.Mapping))

                                current_state = self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.current
                                if current_state != 'none':
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.kill_carrier()
                                else:
                                    erack_logger.debug("warning: carrier {} in location {} is already in none state, skip kill_carrier".format(self.E88_Carriers.Mapping[CarrierLoc], CarrierLoc))
                                
                                
                                self.E88_Carriers.Mapping[CarrierLoc]=carrier['carrierID']
                                self.read_carriers[idx]['carrierID']=carrier['carrierID']
                               
                                    
                                    
                                datasets={}
                                datasets['CarrierID']=self.E88_Carriers.Mapping[CarrierLoc]
                                datasets['CarrierLoc']=CarrierLoc
                                datasets['CarrierIDRead']=self.E88_Carriers.Mapping[CarrierLoc]
                                datasets['CarrierZoneName']=zonename
                                datasets['CarrierDeviceName']=self.device_id
                                datasets['HandoffType']=sendby+1
                                datasets['PortType']=self.type # Mike: 2022/04/15
                                
                                
                                self.E88_Carriers.mod(old_carrier_id, self.E88_Carriers.Mapping[CarrierLoc])
                                
                                self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 0)
                                

                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.wait_in()
                                
                                # self.zone_capacity_change(zonename, 'Dec')
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.transfer()
                                self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.store()

                                
                                self.lots[idx]['scan_request']=False
                                self.lots[idx]['carrierID_before_scanning']=""




                            if CarrierLoc in self.alarm_table[20002]: #if rfid read error,rfid 讀取失敗,then launch movin event
                                datasets={}
                                datasets['UnitType']='Rack'
                                datasets['UnitID']=self.get_alarm_unitid(20002, CarrierLoc)
                                datasets['Level']='Error'
                                datasets['SubCode']=20002
                                datasets['CarrierLoc']=CarrierLoc
                                self.E88_Zones.Data[zonename].zone_alarm_set(20002, False, datasets)
                                self.alarm_table[20002].remove(CarrierLoc)
                                # Clear corresponding slot alarm status
                                self.handle_slot_alarm_status(20002, idx, '', False)
                        else:
                            if CarrierLoc not in self.E88_Carriers.Mapping:
                                tmp=self.E88_Carriers.Data[carrier['carrierID']]
                                if self.E88_Zones.Data[tmp.CarrierZoneName].ZoneUnitState[tmp.CarrierDeviceName] == 1: # Duplicate
                                    if carrier['carrierID'].startswith(('UNKF', 'UNKD', 'UNKS', 'UNKE','UN')):
                                        FAILUREID=carrier['carrierID']
                                    else:
                                        FAILUREID="UNKD{}{}".format(carrier['carrierID'],time.strftime("%Y%m%d%H%M%S"))
                                        #FAILUREID=E88.FailureIDGEN(CarrierLoc, carrier['carrierID'])
                                    self.read_carriers[idx]['carrierID']=FAILUREID
                                    self.E88_Carriers.Mapping[CarrierLoc]=FAILUREID
                                    self.E88_Carriers.add(self.E88_Carriers.Mapping[CarrierLoc])
                                    datasets={}
                                    datasets['CarrierID']=carrier['carrierID']
                                    datasets['CarrierLoc']=CarrierLoc
                                    datasets['CarrierIDRead']=self.E88_Carriers.Mapping[CarrierLoc]
                                    datasets['CarrierZoneName']=zonename
                                    datasets['CarrierDeviceName']=self.device_id
                                    datasets['HandoffType']=sendby+1
                                    datasets['PortType']=self.type # Mike: 2022/04/15
                                    self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                    erack_logger.warning("dupicate in idx:{}".format(idx))
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 2)
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.wait_in()
                                    self.zone_capacity_change(zonename, 'Dec')
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.transfer()
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.store()
                                    if CarrierLoc not in self.alarm_table[20002]: #if rfid read error,rfid 讀取失敗,then launch movin event
                                        datasets={}
                                        alarm_info = "Error Message,錯誤信息"
                                        if "UNKF" in FAILUREID:
                                            alarm_info = "rfid read error,rfid 讀取失敗"#duplicate cst id,cst id 重複
                                        elif "UNKD" in FAILUREID:
                                            alarm_info = "duplicate cst id,cst id 重複"#duplicate cst id,cst id 重複
                                        datasets['UnitType']='Rack'
                                        datasets['UnitID']=self.get_alarm_unitid(20002, CarrierLoc)
                                        datasets['Level']='Error'
                                        datasets['SubCode']=20002
                                        datasets['CarrierLoc']=CarrierLoc
                                        self.E88_Zones.Data[zonename].zone_alarm_set(20002, True, datasets)
                                        self.alarm_table[20002].append(CarrierLoc)
                                        # Update corresponding slot alarm status
                                        self.handle_slot_alarm_status(20002, idx, alarm_info, True)
                                    self.send_install_error_to_simulator(idx,FAILUREID,False)
                                    
                                else:
                                    if carrier['carrierID'].startswith(('UNKF', 'UNKD', 'UNKS', 'UNKE','UN')):
                                        FAILUREID=carrier['carrierID']
                                    else:
                                        FAILUREID=E88.FailureIDGEN(CarrierLoc, carrier['carrierID'])
                                        
                                    old_carrier_loc=self.E88_Carriers.Data[carrier['carrierID']].CarrierLoc
                                    self.E88_Carriers.Mapping[old_carrier_loc]=FAILUREID
                                    self.E88_Carriers.mod(carrier['carrierID'], FAILUREID)
                                    datasets={}
                                    datasets['CarrierID']=FAILUREID
                                    self.E88_Carriers.set(FAILUREID, datasets)
                                    self.E88_Carriers.Data[FAILUREID].State.transfer()
                                    self.E88_Carriers.Data[FAILUREID].State.wait_out()

                                    self.E88_Carriers.Mapping[CarrierLoc]=carrier['carrierID']
                                    self.read_carriers[idx]['carrierID']=carrier['carrierID']
                                    self.E88_Carriers.add(self.E88_Carriers.Mapping[CarrierLoc])
                                    datasets={}
                                    datasets['CarrierID']=self.E88_Carriers.Mapping[CarrierLoc]
                                    datasets['CarrierLoc']=CarrierLoc
                                    datasets['CarrierIDRead']=self.E88_Carriers.Mapping[CarrierLoc]
                                    datasets['CarrierZoneName']=zonename
                                    datasets['CarrierDeviceName']=self.device_id
                                    datasets['HandoffType']=sendby+1
                                    datasets['PortType']=self.type # Mike: 2022/04/15
                                    self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 0)
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.wait_in()
                                    self.zone_capacity_change(zonename, 'Dec')
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.transfer()
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.store()
                                pass
                            else: # Duplicate
                                erack_logger.warning("--------------------------------------------------")
                                need_report_scan=False
                                scan_reseult_match=True
                                old_carrier_id=self.E88_Carriers.Mapping[CarrierLoc]
                                if self.lots[idx]['scan_request']:
                                    #carrierID_before_scanning
                                    erack_logger.debug("carrier['carrierID']:{}".format(carrier['carrierID']))
                                    erack_logger.debug("carrierID_before_scanning:{}".format(self.lots[idx]['carrierID_before_scanning']))
                                    if carrier['carrierID']==self.lots[idx]['carrierID_before_scanning']:
                                        need_report_scan=True
                                        erack_logger.warning("carrierID == carrierID_before_scanning")
                                        FAILUREID=carrier['carrierID']
                                    else:
                                        scan_reseult_match=False
                                        erack_logger.warning("carrierID != carrierID_before_scanning")
                                        FAILUREID=carrier['carrierID']
                                    
                                else:
                                    
                                    if carrier['carrierID'].startswith(('UNKF', 'UNKD', 'UNKS', 'UNKE','UN')):
                                        FAILUREID=carrier['carrierID']
                                    else:
                                        FAILUREID=E88.FailureIDGEN(CarrierLoc, carrier['carrierID'])
                                if scan_reseult_match:
                                    self.read_carriers[idx]['carrierID']=FAILUREID
                                    self.E88_Carriers.Mapping[CarrierLoc]=FAILUREID
                                    datasets={}
                                    datasets['CarrierID']=carrier['carrierID']
                                    datasets['CarrierLoc']=CarrierLoc
                                    datasets['CarrierIDRead']=self.E88_Carriers.Mapping[CarrierLoc]
                                    datasets['CarrierZoneName']=zonename
                                    datasets['CarrierDeviceName']=self.device_id
                                    datasets['HandoffType']=sendby+1
                                    datasets['PortType']=self.type # Mike: 2022/04/15
                                    self.E88_Carriers.mod(old_carrier_id, self.E88_Carriers.Mapping[CarrierLoc])
                                    self.E88_Carriers.set(self.E88_Carriers.Mapping[CarrierLoc], datasets)
                                else:
                                    mismatch_carrierID="UNKT{}{}".format(FAILUREID,time.strftime("%Y%m%d%H%M%S"))
                                    self.send_install_error_to_simulator(idx,mismatch_carrierID,False)
                                if self.lots[idx]['scan_request'] == False:
                                    if CarrierLoc not in self.alarm_table[20002]: #if rfid read error,rfid 讀取失敗,then launch movin event
                                        datasets={}
                                        alarm_info = "Error Message,錯誤信息"
                                        if "UNKF" in carrier['carrierID']:
                                            alarm_info = "rfid read error,rfid 讀取失敗"#duplicate cst id,cst id 重複
                                        elif "UNKD" in carrier['carrierID']:
                                            alarm_info = "duplicate cst id,cst id 重複"#duplicate cst id,cst id 重複
                                        datasets['UnitType']='Rack'
                                        datasets['UnitID']=self.get_alarm_unitid(20002, CarrierLoc)
                                        datasets['Level']='Error'
                                        datasets['SubCode']=20002
                                        datasets['CarrierLoc']=CarrierLoc
                                        self.E88_Zones.Data[zonename].zone_alarm_set(20002, True, datasets)
                                        self.alarm_table[20002].append(CarrierLoc)
                                        # Update corresponding slot alarm status
                                        self.handle_slot_alarm_status(20002, idx, alarm_info, True)
                                if need_report_scan:
                                    self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 0)
                                    self.lots[idx]['scan_request'] = False
                else:
                    if self.lots[idx]['scan_request']:
                        self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].id_read(self.E88_Carriers.Mapping[CarrierLoc], 0)
                        erack_logger.debug("do scan but same carrierID,before scan carrierID:{},after scan carrierID:{}".format(self.lots[idx]['carrierID_before_scanning'],carrier['carrierID']))

                        self.lots[idx]['scan_request'] = False
                if self.last_carriers[idx]['checked']!=carrier['checked']: #only for update panel chocp: 2021/6/22
                    carrier_change=True

        if carrier_change:
            
            self.notify_panel(force=True)   
            #print('eRack Secs and panel Update...')
            self.last_carriers=copy.deepcopy(self.carriers)

        if self.last_erack_status!=self.erack_status:
            
            self.notify_panel(force=True)
            #print('eRack Panel Update...')
            self.last_erack_status=self.erack_status

    def on_notify(self, event, data):
        #print('eRack {} get {}, data {}'.format(self.device_id, event, data))
        if event == 'acquire_start_evt' or event == 'deposit_start_evt':
            #self.sendby[0]=1
            pass
        elif event == 'acquire_complete_evt' or event == 'deposit_complete_evt':
            #self.sendby[0]=1
            pass

    def eRackInfoUpdate(self, info):
        # erack_logger.debug("info:{}".format(info))

        if info['cmd'] == 'scan':
            # Handle manual scan command
            port_idx = info.get('port_idx', 0)
            carrier_loc = info.get('carrier_loc', '')
            expected_carrier_id = info.get('expected_carrier_id', '')
            
            try:
                # Call device scan method
                scan_result = self.scan(port_idx + 1, carrier_loc, expected_carrier_id)  # port_no is 1-based
                # action_logger.debug("do scan: port_idx: {}, carrier_loc: {}, expected_carrier_id: {}, scan_result: {}".format(port_idx + 1, carrier_loc, expected_carrier_id, scan_result))
                
                
                # Get scan results
                actual_carrier_id = scan_result.get('carrier_id', '') if scan_result else ''
                idread_status = scan_result.get('idread_status', 0) if scan_result else 1
                
                # Notify TSC scan results
                # if hasattr(self, 'tsc_handler') and self.tsc_handler:
                #     # action_logger.debug("hihi")
                #     self.tsc_handler.process_scan_result(
                #         carrier_loc, expected_carrier_id, actual_carrier_id, idread_status)
                    
                # action_logger.debug("scan result: actual_scarrier_id: {}, idread_status: {}".format(actual_carrier_id, idread_status))
                
                
                    
            except Exception as e:
                # action_logger.error("sacn error: {}".format(e))
                
                traceback.print_exc()
                
                # Notify TSC scan failure
                if hasattr(self, 'tsc_handler') and self.tsc_handler:
                    self.tsc_handler.process_scan_result(
                        carrier_loc, expected_carrier_id, '', 1)

        elif info['cmd'] == 'install':
            # Handle RCMD INSTALL command through eRackInfoUpdate fallback
            self.handle_install(info)

        elif info['cmd'] == 'install_clear':
            # Handle RCMD INSTALL_CLEAR command
            self.handle_install_clear(info)

        elif info['cmd'] == 'install_scan':
            erack_logger.debug("cmd:{},port_idx:{},carrier_loc:{},CarrierID_before_scanning:{},scan_request:{}".format(info.get("cmd",""),info.get("port_idx",-1),info.get("carrier_loc",""),info.get("CarrierID_before_scanning",""),info.get("scan_request",False)))
            port_index = info.get("port_idx",-1)
            if port_index != -1:

                self.lots[port_index]['carrierID_before_scanning']=info.get("CarrierID_before_scanning","")
                self.lots[port_index]['scan_request']=info.get("scan_request",False)
                erack_logger.warning("self.lots[{}]['carrierID_before_scanning']:{}".format(port_index,self.lots[port_index]['carrierID_before_scanning']))
                erack_logger.warning("self.lots[{}]['scan_request']:{}".format(port_index,self.lots[port_index]['scan_request']))
            

        elif info['cmd'] == 'associate':
            data=info['data']
            print(data)
            try:
                lot_info=data.split(',') #ASECL use ','
                print(lot_info)
                if len(lot_info) == 1: #chi 2022/09/26
                    self.lots[info['port_idx']]['lotID']='{}'.format(lot_info[0])
                else:
                    self.lots[info['port_idx']]['lotID']='{}({})'.format(lot_info[0], len(lot_info)) if lot_info[0] else ''
                self.lots[info['port_idx']]['desc']=info.get('addition', [''])[0] #chocp 9/2
                print(self.lots[info['port_idx']]['lotID'], self.lots[info['port_idx']]['desc'])
            except:
                traceback.print_exc()
                pass

        elif info['cmd'] == 'infoupdate':
            
            self.lots[info['port_idx']]['lotID']=''
            self.lots[info['port_idx']]['stage']=''
            if self.lots[info['port_idx']]['status_name'] != 'alarm':
                self.lots[info['port_idx']]['desc']=''
            self.lots[info['port_idx']]['cust']=''  #chi 2022/10/18 use LowerLevelErack for spil CY
            self.lots[info['port_idx']]['product']=''
            self.lots[info['port_idx']]['lottype']=''
            self.lots[info['port_idx']]['partID']=''
            self.lots[info['port_idx']]['automotive']=''
            self.lots[info['port_idx']]['state']=''
            self.lots[info['port_idx']]['holdcode']=''
            self.lots[info['port_idx']]['turnratio']=0
            self.lots[info['port_idx']]['eotd']=''
            self.lots[info['port_idx']]['holdreas']=''
            self.lots[info['port_idx']]['potd']=''
            self.lots[info['port_idx']]['waferlot']=''
            self.lots[info['port_idx']]['recipe']=''
            self.lots[info['port_idx']]['alarm']=''
            self.lots[info['port_idx']]['device'] = ''
            self.lots[info['port_idx']]['lpt']=''
            self.lots[info['port_idx']]['qty']=''
            self.lots[info['port_idx']]['background_color']=''
            self.lots[info['port_idx']]['buzzer']=''
            

            erack_logger.debug("info['data']:{}".format(info['data']))


            if 'assyLotList' in info['data']:#chipmos use
                
                
                
                lotID=info['data'].get("assyLotList",'')
                self.lots[info['port_idx']]['lotID']=lotID
                
            
            if 'entity' in info['data']:#chipmos use
                
                machine=info['data'].get("entity",'')
                self.lots[info['port_idx']]['machine']=machine

            if 'errorCode' in info['data']:
                
                errcode=info['data'].get("errorCode",'')
                self.lots[info['port_idx']]['errorCode']=errcode

            if 'message' in info['data']:
                
                lotsmessage=info['data'].get("message",'')
                self.lots[info['port_idx']]['desc']=lotsmessage

            if 'result' in info['data']:
                if info['data'].get("result","") == "confirm":
                    self.carriers[info['port_idx']]['state']='PreDispatch'
                    self.lots[info['port_idx']]['state']='PreDispatch'



            if 'send_associated_status' in info['data']:
                result_send_associated_status=info['data'].get("send_associated_status",True)
                if result_send_associated_status:
                    self.carriers[info['port_idx']]['state']='Associated'
                    self.lots[info['port_idx']]['state']='Associated'
                else:
                    self.carriers[info['port_idx']]['state']='Identified'
                    self.lots[info['port_idx']]['state']='Identified'
                if info['data'].get("errorCode",'') != '':
                    if info['data'].get("message",'') != '70005':
                        self.carriers[info['port_idx']]['state']='Error'
                        self.lots[info['port_idx']]['state']='Error'
                    else:
                        self.lots[info['port_idx']]['errorCode']=''
            
        
            if 'lotID' in info['data']:
                #self.lots[info['port_idx']]['lotID']=info['data']['lotID']
                lot_info=info['data']['lotID'].split(',') #ASECL use ','
                #print(lot_info)
                #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                if len(lot_info) == 1: #chi 2022/09/26
                    lotID='{}'.format(lot_info[0])
                else:
                    lotID='{}({})'.format(lot_info[0], len(lot_info))  if lot_info[0] else '' #chocp 2021/12/15 ......

                self.lots[info['port_idx']]['lotID']=lotID
            if 'stage' in info['data']: # Mike: 2022/05/04
                # self.lots[info['port_idx']]['stage']=info['data']['stage']
                stage_info=info['data']['stage'].split(',') #ASECL use ','
                #print(stage_info)
                #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                if len(stage_info) == 1: #chi 2022/09/26
                    stage='{}'.format(stage_info[0])
                else:
                    stage='{}({})'.format(stage_info[0], len(stage_info))  if stage_info[0] else '' #chocp 2021/12/15 ......

                self.lots[info['port_idx']]['stage']=stage
            if 'CustID' in info['data']: # Mike: 2022/05/04
                if global_variables.RackNaming not in [13, 35]:
                    # self.lots[info['port_idx']]['stage']=info['data']['stage']
                    cust_info=info['data']['CustID'].split(',') #ASECL use ','
                    #print(cust_info)
                    #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                    if len(cust_info) == 1: #chi 2022/09/26
                        cust_info='{}'.format(cust_info[0])
                    else:
                        cust_info='{}({})'.format(cust_info[0], len(cust_info))  if cust_info[0] else '' #chocp 2021/12/15 ......

                    self.lots[info['port_idx']]['cust']=cust_info
                else:
                    # print('add_cust_1', info['data']['CustID'])
                    self.lots[info['port_idx']]['cust']=info['data']['CustID']
                    # print('add_cust_2', info['data']['CustID'])

            if 'DeviceID' in info['data']: # Jwo 2024/03/29
                # print('add_device_1', info['data']['DeviceID'])
                self.lots[info['port_idx']]['device']=info['data']['DeviceID']
                # print('add_device_2', info['data']['DeviceID'])
            if 'Product' in info['data']: # Mike: 2022/05/04
                # self.lots[info['port_idx']]['stage']=info['data']['stage']
                product_info=info['data']['Product'].split(',') #ASECL use ','
                #print(product_info)
                #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                if len(product_info) == 1: #chi 2022/09/26
                    product_info='{}'.format(product_info[0])
                else:
                    product_info='{}({})'.format(product_info[0], len(product_info))  if product_info[0] else '' #chocp 2021/12/15 ......

                self.lots[info['port_idx']]['product']=product_info
            if 'LotType' in info['data']: # Mike: 2022/05/04
                # self.lots[info['port_idx']]['stage']=info['data']['stage']
                lottype_info=info['data']['LotType'].split(',') #ASECL use ','
                #print(lottype_info)
                #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                if len(lottype_info) == 1: #chi 2022/09/26
                    lottype_info='{}'.format(lottype_info[0])
                else:
                    lottype_info='{}({})'.format(lottype_info[0], len(lottype_info))  if lottype_info[0] else '' #chocp 2021/12/15 ......

                self.lots[info['port_idx']]['lottype']=lottype_info
            if 'PartID' in info['data']: # Mike: 2022/05/04
                # self.lots[info['port_idx']]['stage']=info['data']['stage']
                part_info=info['data']['PartID'].split(',') #ASECL use ','
                #print(part_info)
                #lotID='{}({})'.format(lot_info[0], len(lot_info)) #chocp 2021/12/15
                if len(part_info) == 1: #chi 2022/09/26
                    part_info='{}'.format(part_info[0])
                else:
                    part_info='{}({})'.format(part_info[0], len(part_info))  if part_info[0] else '' #chocp 2021/12/15 ......

                self.lots[info['port_idx']]['partID']=part_info
            if 'Automotive' in info['data']: # Mike: 2022/05/04
                self.lots[info['port_idx']]['automotive']=info['data']['Automotive']
            if 'State' in info['data']: # Mike: 2022/05/04
                self.lots[info['port_idx']]['state']=info['data']['State']
            if 'HoldCode' in info['data']: # Mike: 2022/05/04
                self.lots[info['port_idx']]['holdcode']=info['data']['HoldCode']
            if 'TurnRatio' in info['data']: # Mike: 2022/05/04
                self.lots[info['port_idx']]['turnratio']=info['data']['TurnRatio']
            if 'EOTD' in info['data']: # Mike: 2022/05/04
                self.lots[info['port_idx']]['eotd']=info['data']['EOTD']
            if 'desc' in info['data']:
                self.lots[info['port_idx']]['desc']=info['data']['desc']
                pattern=r"LPT:(\d+) QTY:(\d+)" #2024/04/18 for TI AT
                lqdata=re.search(pattern, info['data']['desc'])
                matches= lqdata.groups() if lqdata else ["",""]
                self.lots[info['port_idx']]['lpt']=matches[0]
                self.lots[info['port_idx']]['qty']=matches[1]
            if 'HoldReas' in info['data']: # Mike: 2023/05/25
                self.lots[info['port_idx']]['holdreas']=info['data']['HoldReas']
            if 'POTD' in info['data']: # Mike: 2023/05/25
                self.lots[info['port_idx']]['potd']=info['data']['POTD']
            if 'WaferLot' in info['data']: # Mike: 2023/05/25
                self.lots[info['port_idx']]['waferlot']=info['data']['WaferLot']
            if 'queueTime' in info['data']: # Mike: 2023/05/25
                self.lots[info['port_idx']]['queue_time']=info['data']['queueTime']
            if 'recipe' in info['data']: # 8.23A
                self.lots[info['port_idx']]['recipe']=info['data']['recipe']
            if 'alarm' in info['data']: #
                self.lots[info['port_idx']]['alarm']=info['data']['alarm']
            if 'color' in info['data']: #
                self.lots[info['port_idx']]['background_color']=info['data']['color']
            if 'buzzer' in info['data']: #
                self.lots[info['port_idx']]['buzzer']=info['data']['buzzer']

            #chocp add
            if 'carrierType' in info['data']:
                self.lots[info['port_idx']]['carrierType']=info['data']['carrierType']
                print('get infoupdate carrierType:', self.lots[info['port_idx']]['carrierType'])

            if 'priority' in info['data']:
                self.lots[info['port_idx']]['priority']=info['data']['priority']
                print('get infoupdate priority:', self.lots[info['port_idx']]['priority'])
        
        
                
        #     except Exception as e:
        #         erack_logger.error("Manual scan operation error: {}".format(e))
        #         traceback.print_exc()
        
       
        
        erack_logger.info(self.lots)
            
        self.notify_panel()

    def manual(self): # Mike: 2021/07/09
        doc={'head':{'device_name':'E88_interface', 'date':time.strftime("%Y%m%d-%H:%M:%S", time.localtime()), 'service':'request', 'typeName':'command'}, 'data':{'command':'manual'}}
        self.sock.send(bytearray(json.dumps(doc) + '\n', encoding='utf-8'))

    def auto(self): # Mike: 2021/07/09
        doc={'head':{'device_name':'E88_interface', 'date':time.strftime("%Y%m%d-%H:%M:%S", time.localtime()), 'service':'request', 'typeName':'command'}, 'data':{'command':'auto'}}
        self.sock.send(bytearray(json.dumps(doc) + '\n', encoding='utf-8'))

    def book(self, table): # Mike: 2021/07/09
        doc={'head':{'device_name':'E88_interface', 'date':time.strftime("%Y%m%d-%H:%M:%S", time.localtime()), 'service':'request', 'typeName':'booked'}, 'data':{table}}
        self.sock.send(bytearray(json.dumps(doc) + '\n', encoding='utf-8'))
    
    

    

    def handle_gratingcmd(self, grating_data):
        """Handle GRATINGCMD for grating sensor control
        
        Args:
            grating_data (dict): Dictionary containing grating command data
                - cmd: 'gratingcmd'
                - cpname1: Command name (GRATINGREST, GRAINGPASS, GRATINGSTS)
                - cpval1: Command value (0, 1, or empty for status)
                - zoneid: Zone identifier
                
        Returns:
            bool: True if command sent successfully, False otherwise
        """
        try:
            cpname1 = grating_data.get('cpname1', '')
            cpval1 = grating_data.get('cpval1', '')
            zoneid = grating_data.get('zoneid', '')
            
            erack_logger.info("Processing GRATINGCMD: {} {} for zone {}".format(cpname1, cpval1, zoneid))
            
            # Validate command parameters
            valid_commands = ['GRATINGREST', 'GRATINGPASS', 'GRATINGSTS']
            if cpname1 not in valid_commands:
                erack_logger.error("Invalid GRATINGCMD command: {}".format(cpname1))
                return False
            
            # Validate zone matches this adapter's zone
            # if zoneid != self.zone and zoneid != self.link_zone:
            #     erack_logger.error("Zone mismatch: command zone {} does not match adapter zones {} / {}".format(
            #         zoneid, self.zone, self.link_zone))
            #     return False
            
            # Create command document for GUI simulator
            if cpname1 in ['GRATINGREST', 'GRATINGPASS']:
                doc = {
                    'head': {
                        'device_name': 'E88_interface',
                        'date': time.strftime("%Y%m%d-%H:%M:%S", time.localtime()),
                        'service': 'request',
                        'typeName': 'gratingcmd'
                    },
                    'data': {
                        'cmd': 'gratingcmd',
                        'cpname1': cpname1,#變數有
                        'cpval1': cpval1,
                        'zoneid': zoneid
                    }
                }

                try:
                    doc_json = json.dumps(doc, indent=4, ensure_ascii=False)
                    erack_logger.debug("gratingcmd: {}".format(doc_json))
                except TypeError:
                    # 如果對象不可序列化，就使用原來的格式
                    erack_logger.debug("gratingcmd: {}".format(doc))

                
                erack_logger.debug("gratingcmd:{}".format(doc))
                
                # Send command to GUI simulator via socket
                if self.sock:
                    try:
                        message = json.dumps(doc) + '\n'
                        self.sock.send(bytearray(message, encoding='utf-8'))
                        
                        erack_logger.info("GRATINGCMD {} {} sent to GUI simulator for zone {}".format(
                            cpname1, cpval1, zoneid))
                        
                        # Log the specific operation
                        if cpname1 == 'GRATINGREST':
                            operation = "Execute reset" if cpval1 == '0' else "Stop reset"
                        elif cpname1 == 'GRATINGPASS':
                            operation = "Enable detection" if cpval1 == '1' else "Disable detection"
                        elif cpname1 == 'GRATINGSTS':
                            operation = "Query status"
                        else:
                            operation = "Unknown operation"
                        
                        erack_logger.debug("Grating operation: {} for zone {}".format(operation, zoneid))
                        
                        return True
                        
                    except Exception as e:
                        erack_logger.error("Socket send error for GRATINGCMD: {}".format(e))
                        return False
                else:
                    erack_logger.error("Socket connection not available for GRATINGCMD")
                    return False
            else:
                self.handle_lightgate_event()
                
        except Exception as e:
            erack_logger.error("Error handling GRATINGCMD: {}".format(e))
            traceback.print_exc()
            return False

    def handle_terminal_display(self, message):
        """Handle terminal display message for GUI simulator
        
        Args:
            message (str): Terminal display message to send to GUI simulator
                
        Returns:
            bool: True if message sent successfully, False otherwise
        """
        try:
            erack_logger.info("Processing terminal display message for zone {}: {}".format(self.zone, message))
            
            
            # Create command document for GUI simulator
            doc = {
                'head': {
                    'device_name': 'E88_interface',
                    'date': time.strftime("%Y%m%d-%H:%M:%S", time.localtime()),
                    'service': 'request',
                    'typeName': 'terminal_display'
                },
                'data': {
                    'cmd': 'terminal_display',
                    'message': message,
                    'zoneid': self.zone
                }
            }
            
            # Send message to GUI simulator via socket
            if self.sock and self.connected:
                try:
                    message_json = json.dumps(doc) + '\n'
                    self.sock.send(bytearray(message_json, encoding='utf-8'))
                    
                    erack_logger.info("Terminal display message sent to GUI simulator for zone {}: {}".format(
                        self.zone, message))
                    
                    return True
                    
                except (BrokenPipeError, ConnectionResetError, OSError) as e:
                    erack_logger.error("Socket connection error for terminal display on device {}: {}".format(
                        self.device_id, e))
                    # Mark connection as broken
                    self.connected=False
                    return False
                except Exception as e:
                    erack_logger.error("Unexpected socket error for terminal display on device {}: {}".format(
                        self.device_id, e))
                    return False
            else:
                erack_logger.warning("Socket connection not available for terminal display on device {}".format(
                    self.device_id))
                return False
                
        except Exception as e:
            erack_logger.error("Error handling terminal display on device {}: {}".format(self.device_id, e))
            traceback.print_exc()
            return False

    def handle_install(self, install_data):
        """
        Handle carrier installation from RCMD INSTALL command
        
        Args:
            install_data (dict): Installation data containing carrier information
        """
        try:
            cmd = install_data.get('cmd', '')
            port_idx = install_data.get('port_idx', -1)
            carrier_id = install_data.get('carrier_id', '')
            original_carrier_id = install_data.get('original_carrier_id', '')
            carrier_loc = install_data.get('carrier_loc', '')
            trigger_capacity_decrease = install_data.get('trigger_capacity_decrease', True)
            
            erack_logger.warning("Handle INSTALL: port_idx={}, carrier_id={}, original_carrier_id={}, location={}".format(
                port_idx, carrier_id, original_carrier_id, carrier_loc))
            
            if 0 <= port_idx < len(self.carriers):
                # Update carrier information
                self.carriers[port_idx]['carrierID'] = carrier_id
                self.carriers[port_idx]['create_time'] = time.time()
                self.carriers[port_idx]['status'] = 'Present'
                
                # Update lot information
                if 0 <= port_idx < len(self.lots):
                    self.lots[port_idx]['lotID'] = carrier_id if not original_carrier_id else original_carrier_id
                    self.lots[port_idx]['installed_time'] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                    self.lots[port_idx]['status_name'] = 'Installed'
                    
                    # If this is an UNKNOWN carrier, mark it specially
                    if carrier_id.startswith('UNKNOWN'):
                        self.lots[port_idx]['desc'] = 'UNKNOWN Carrier (Original: {})'.format(original_carrier_id)
                        self.lots[port_idx]['background_color'] = 'orange'  # Special color for UNKNOWN carriers
                    else:
                        self.lots[port_idx]['desc'] = 'Installed via RCMD INSTALL'
                        self.lots[port_idx]['background_color'] = 'lightgreen'
                
                # Log the installation
                erack_logger.warning("Carrier installed at port {}: CarrierID={}, Status={}".format(
                    port_idx + 1, carrier_id, 'Present'))
                
                # Trigger update event to notify GuiErackSimulator if connected
                # self.notify_carrier_update(port_idx, 'install')
                
            else:
                erack_logger.warning("Invalid port index for INSTALL: {}".format(port_idx))
                
        except Exception as e:
            erack_logger.error("Error in handle_install: {}".format(e))
            traceback.print_exc()

    def handle_install_clear(self, install_clear_data):
        """
        Handle carrier installation clear from RCMD INSTALL_CLEAR command
        Clear port status and set to ERROR with empty carrierID
        
        Args:
            install_clear_data (dict): Installation clear data containing port information
        """
        try:
            cmd = install_clear_data.get('cmd', '')
            port_idx = install_clear_data.get('port_idx', -1)
            carrier_loc = install_clear_data.get('carrier_loc', '')
            unknown_carrierID = install_clear_data.get('carrierID', '')
            scan_request = install_clear_data.get('scan_request', False)
            CarrierID_before_scanning=install_clear_data.get('CarrierID_before_scanning','')
            erack_logger.warning("Handle INSTALL_CLEAR: port_idx={}, location={},unknown_carrierID={}, scan_request={},CarrierID_before_scanning={}".format(
                port_idx, carrier_loc, unknown_carrierID, scan_request,CarrierID_before_scanning))

            # Record scan request if scan_request is True
            if scan_request:
                self.lots[port_idx]['carrierID_before_scanning']=CarrierID_before_scanning
                self.lots[port_idx]['scan_request']=scan_request
                erack_logger.warning("self.lots[{}]['carrierID_before_scanning']:{}".format(port_idx,self.lots[port_idx]['carrierID_before_scanning']))
                erack_logger.warning("self.lots[{}]['scan_request']:{}".format(port_idx,self.lots[port_idx]['scan_request']))

            # Clear carrier information and set to ERROR status


            # Send ERROR status message to GuiErackSimulator via socket
            self.send_install_error_to_simulator(port_idx,unknown_carrierID,scan_request)
                
           
        except Exception as e:
            erack_logger.error("Error in handle_install_clear: {}".format(e))
            traceback.print_exc()

    def send_install_error_to_simulator(self, port_idx,unknown_carrierID,scan_request):
        """
        Send install error message to GuiErackSimulator
        
        Args:
            port_idx (int): Port index (0-based)
        """
        try:
            if self.sock and self.connected:
                


                
                doc = {
                    'head': {
                        'device_name': 'E88_interface',
                        'date': time.strftime("%Y%m%d-%H:%M:%S", time.localtime()),
                        'service': 'request',
                        'typeName': 'install_error'
                    },
                    'data': {
                        'cmd':'install_error',
                        'port_idx': port_idx,
                        'unknown_carrierID':unknown_carrierID,
                        'scan_request':scan_request
                        
                    }
                }
                erack_logger.debug("install_error:{}".format(doc))
                # Send via existing socket connection
                message_json = json.dumps(doc)+ '\n'

                self.sock.send(bytearray(message_json, encoding='utf-8'))
                # self.sendtosimulator.send(bytearray(message_json, encoding='utf-8'))
                
                erack_logger.info("Install send sent to simulator for port: {}".format(port_idx + 1))
                
            else:
                erack_logger.warning("No simulator connection available for install error notification")
                
        except Exception as e:
            erack_logger.error("Error sending install error to simulator: {}".format(e))
            traceback.print_exc()

    def get_scan_records(self, port_idx=None):
        """
        Get scan request records

        Args:
            port_idx (int, optional): Specific port index to query. If None, returns all records.

        Returns:
            dict: Scan records dictionary
        """
        try:
            if port_idx is not None:
                return self.scan_records.get(port_idx, {})
            else:
                return dict(self.scan_records)  # Return a copy of all records
        except Exception as e:
            erack_logger.error("Error getting scan records: {}".format(e))
            return {} if port_idx is not None else {}

    def clear_scan_record(self, port_idx):
        """
        Clear scan request record for specific port

        Args:
            port_idx (int): Port index to clear record for

        Returns:
            bool: True if record was cleared, False if record did not exist
        """
        try:
            if port_idx in self.scan_records:
                removed_record = self.scan_records.pop(port_idx)
                erack_logger.info("Cleared scan record for port {}: {}".format(port_idx, removed_record))
                return True
            else:
                erack_logger.warning("No scan record found for port {} to clear".format(port_idx))
                return False
        except Exception as e:
            erack_logger.error("Error clearing scan record for port {}: {}".format(port_idx, e))
            return False

    def clear_all_scan_records(self):
        """
        Clear all scan request records

        Returns:
            int: Number of records cleared
        """
        try:
            count = len(self.scan_records)
            self.scan_records.clear()
            erack_logger.info("Cleared all {} scan records".format(count))
            return count
        except Exception as e:
            erack_logger.error("Error clearing all scan records: {}".format(e))
            return 0

    def notify_carrier_update(self, port_idx, event_type):
        """
        Notify GuiErackSimulator about carrier updates
        
        Args:
            port_idx (int): Port index
            event_type (str): Type of event ('install', 'remove', etc.)
        """
        try:
            if hasattr(self, 'sock') and self.sock:
                update_data = {
                    'service': 'carrier_update',
                    'device_id': self.device_id,
                    'port_idx': port_idx,
                    'port_no': port_idx + 1,
                    'event_type': event_type,
                    'carrier_info': {
                        'carrierID': self.carriers[port_idx]['carrierID'],
                        'status': self.carriers[port_idx]['status'],
                        'create_time': self.carriers[port_idx]['create_time']
                    },
                    'lot_info': self.lots[port_idx] if port_idx < len(self.lots) else {},
                    'timestamp': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                }
                
                # Send update to GuiErackSimulator
                message = json.dumps([update_data])
                if hasattr(self.sock, 'send'):
                    self.sock.send(bytearray(message, encoding='utf-8'))
                    print("Carrier update notification sent: port={}, event={}".format(port_idx + 1, event_type))
                
        except Exception as e:
            erack_logger.error("Error sending carrier update notification: {}".format(e))

    def handle_lightgate_event(self):
        """
        Handle light gate events from GUI simulator
        
        Args:
            event_data (dict): Event data from simulator
            
        Returns:
            bool: True if event processed successfully, False otherwise
        """
        try:
            
            zoneid = self.device_id
            light_gate_state=0
            if self.grating_status == "trigger":

                light_gate_state=1
            else:
                light_gate_state=0
            
            
            erack_logger.info("Received light gate event: Zone={}, State={}".format(zoneid, light_gate_state))
            
            # Report light gate event using unified CEID 267 (per specification)
            try:
                # Use CEID 267 - LightGateStateChanged (unified event per specification)
                event_id = E88.LightGateStateChanged
                
                # Prepare dataset using correct VIDs per specification
                dataset = {
                    'SV_ZoneName': zoneid,               # VID 370: CarrierZoneName per spec
                    'SV_LightGateState': light_gate_state # VID 207: LightGateState per spec
                }
                self.secsgem_e88_h.lightgate_set(zoneid,light_gate_state)
                
                # Report event to HOST via E88 using CEID 267, RPTID 267
                # E88.report_event(self.secsgem_e88_h, event_id, dataset)
                
                state_text = "Triggered" if light_gate_state == 0 else "Not Triggered"
                erack_logger.info("Light gate event reported to HOST successfully: Zone={}, State={}, CEID=267, RPTID=267".format(
                    zoneid, state_text))
                
                return True
                
            except Exception as e:
                erack_logger.error("Failed to report light gate event to HOST: {}".format(e))
                traceback.print_exc()
                return False
                
        except Exception as e:
            erack_logger.error("Error handling light gate event: {}".format(e))
            traceback.print_exc()
            return False

    def handle_slot_alarm_status(self, alarm_code, slot_idx, alarm_message, is_set):
        """
        Handle alarm status for specific slot
        When specific alarm (20002, 20003, 20005) is triggered, update corresponding slot status
        
        Args:
            alarm_code: Alarm code (20002, 20003, 20005)
            slot_idx: Slot index in self.lots
            alarm_message: Alarm message to set in desc
            is_set: True to set alarm, False to clear alarm
        """
        try:
            if alarm_code in [20002, 20003, 20005] and 0 <= slot_idx < len(self.lots):
                if is_set:
                    # Set alarm status
                    self.lots[slot_idx]['status_no']=5
                    self.lots[slot_idx]['background_color']=self.background_color.get(5,"")
                    self.lots[slot_idx]['status_name']='alarm'
                    self.lots[slot_idx]['desc']=alarm_message
                    erack_logger.info("Set alarm status for slot {}: code={}".format(
                        slot_idx, alarm_code))
                else:
                    # Clear alarm status - restore to default state
                    if self.carriers[slot_idx]['carrierID']=="":
                        self.lots[slot_idx]['status_no']=0
                        self.lots[slot_idx]['background_color']=self.background_color.get(0,"")
                        self.lots[slot_idx]['status_name']='Idle'
                        self.lots[slot_idx]['desc']='Waiting FOUP Move In,請放FOUP'
                    else:
                        self.lots[slot_idx]['status_no']=99
                        self.lots[slot_idx]['background_color']=self.background_color.get(99,"")
                        self.lots[slot_idx]['status_name']='Busy'
                        self.lots[slot_idx]['desc']="{} Installed,{} 放置".format(self.carriers[slot_idx]['carrierID'],self.carriers[slot_idx]['carrierID'])
                    erack_logger.info("Cleared alarm status for slot {}: code={}".format(
                        slot_idx, alarm_code))
            else:
                erack_logger.warning("Invalid alarm code {} or slot index {} for alarm handling".format(
                    alarm_code, slot_idx))
        except Exception as e:
            erack_logger.error("Error handling slot alarm status: {}".format(e))
            traceback.print_exc()

    def trigger_alarm_20003(self, slot_idx, alarm_message):
        """
        Trigger alarm 20003 for specific slot
        
        Args:
            slot_idx: Slot index in self.lots
            alarm_message: Alarm message to set
        """
        try:
            if 0 <= slot_idx < len(self.lots):
                # Get CarrierLoc based on slot_idx
                rack_id = self.device_id
                port_no = slot_idx + 1
                res, CarrierLoc = tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
                
                if res and CarrierLoc not in self.alarm_table[20003]:
                    # Get zone name
                    carrier = self.carriers[slot_idx]
                    zonename = carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
                    
                    # Prepare datasets for alarm
                    datasets = {}
                    datasets['UnitType'] = 'Rack'
                    datasets['UnitID'] = self.get_alarm_unitid(20003, CarrierLoc)
                    datasets['Level'] = 'Error'
                    datasets['SubCode'] = 20003
                    datasets['CarrierLoc'] = CarrierLoc
                    
                    # Trigger alarm
                    self.E88_Zones.Data[zonename].zone_alarm_set(20003, True, datasets)
                    self.alarm_table[20003].append(CarrierLoc)
                    
                    # Update corresponding slot alarm status
                    self.handle_slot_alarm_status(20003, slot_idx, alarm_message, True)
                    
                    erack_logger.info("Triggered alarm 20003 for slot {}: message='{}'".format(
                        slot_idx, alarm_message))
                else:
                    erack_logger.warning("Invalid slot index {} or alarm 20003 already active for location {}".format(
                        slot_idx, CarrierLoc if res else 'Unknown'))
        except Exception as e:
            erack_logger.error("Error triggering alarm 20003: {}".format(e))
            traceback.print_exc()
    
    def clear_alarm_20003(self, slot_idx):
        """
        Clear alarm 20003 for specific slot
        
        Args:
            slot_idx: Slot index in self.lots
        """
        try:
            if 0 <= slot_idx < len(self.lots):
                # Get CarrierLoc based on slot_idx
                rack_id = self.device_id
                port_no = slot_idx + 1
                res, CarrierLoc = tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
                
                if res and CarrierLoc in self.alarm_table[20003]:
                    # Get zone name
                    carrier = self.carriers[slot_idx]
                    zonename = carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
                    
                    # Prepare datasets for alarm clearing
                    datasets = {}
                    datasets['UnitType'] = 'Rack'
                    datasets['UnitID'] = self.get_alarm_unitid(20003, CarrierLoc)
                    datasets['Level'] = 'Error'
                    datasets['SubCode'] = 20003
                    datasets['CarrierLoc'] = CarrierLoc
                    
                    # Clear alarm
                    self.E88_Zones.Data[zonename].zone_alarm_set(20003, False, datasets)
                    self.alarm_table[20003].remove(CarrierLoc)
                    
                    # Clear corresponding slot alarm status
                    self.handle_slot_alarm_status(20003, slot_idx, '', False)
                    
                    erack_logger.info("Cleared alarm 20003 for slot {}".format(slot_idx))
                else:
                    erack_logger.warning("Invalid slot index {} or alarm 20003 not active for location {}".format(
                        slot_idx, CarrierLoc if res else 'Unknown'))
        except Exception as e:
            erack_logger.error("Error clearing alarm 20003: {}".format(e))
            traceback.print_exc()

    def trigger_alarm_20005(self, slot_idx, alarm_message):
        """
        Trigger alarm 20005 for specific slot
        
        Args:
            slot_idx: Slot index in self.lots
            alarm_message: Alarm message to set
        """
        try:
            if 0 <= slot_idx < len(self.lots):
                # Get CarrierLoc based on slot_idx
                rack_id = self.device_id
                port_no = slot_idx + 1
                res, CarrierLoc = tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
                
                if res and CarrierLoc not in self.alarm_table[20005]:
                    # Get zone name
                    carrier = self.carriers[slot_idx]
                    zonename = carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
                    
                    # Prepare datasets for alarm
                    datasets = {}
                    datasets['UnitType'] = 'Rack'
                    datasets['UnitID'] = self.get_alarm_unitid(20005, CarrierLoc)
                    datasets['Level'] = 'Error'
                    datasets['SubCode'] = 20005
                    datasets['CarrierLoc'] = CarrierLoc
                    
                    # Trigger alarm
                    self.E88_Zones.Data[zonename].zone_alarm_set(20005, True, datasets)
                    self.alarm_table[20005].append(CarrierLoc)
                    
                    # Update corresponding slot alarm status
                    self.handle_slot_alarm_status(20005, slot_idx, alarm_message, True)
                    
                    erack_logger.info("Triggered alarm 20005 for slot {}: message='{}'".format(
                        slot_idx, alarm_message))
                else:
                    erack_logger.warning("Invalid slot index {} or alarm 20005 already active for location {}".format(
                        slot_idx, CarrierLoc if res else 'Unknown'))
        except Exception as e:
            erack_logger.error("Error triggering alarm 20005: {}".format(e))
            traceback.print_exc()
    
    def clear_alarm_20005(self, slot_idx):
        """
        Clear alarm 20005 for specific slot
        
        Args:
            slot_idx: Slot index in self.lots
        """
        try:
            if 0 <= slot_idx < len(self.lots):
                # Get CarrierLoc based on slot_idx
                rack_id = self.device_id
                port_no = slot_idx + 1
                res, CarrierLoc = tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
                
                if res and CarrierLoc in self.alarm_table[20005]:
                    # Get zone name
                    carrier = self.carriers[slot_idx]
                    zonename = carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
                    
                    # Prepare datasets for alarm clearing
                    datasets = {}
                    datasets['UnitType'] = 'Rack'
                    datasets['UnitID'] = self.get_alarm_unitid(20005, CarrierLoc)
                    datasets['Level'] = 'Error'
                    datasets['SubCode'] = 20005
                    datasets['CarrierLoc'] = CarrierLoc
                    
                    # Clear alarm
                    self.E88_Zones.Data[zonename].zone_alarm_set(20005, False, datasets)
                    self.alarm_table[20005].remove(CarrierLoc)
                    
                    # Clear corresponding slot alarm status
                    self.handle_slot_alarm_status(20005, slot_idx, '', False)
                    
                    erack_logger.info("Cleared alarm 20005 for slot {}".format(slot_idx))
                else:
                    erack_logger.warning("Invalid slot index {} or alarm 20005 not active for location {}".format(
                        slot_idx, CarrierLoc if res else 'Unknown'))
        except Exception as e:
            erack_logger.error("Error clearing alarm 20005: {}".format(e))
            traceback.print_exc()
    
    def get_current_light_gate_state(self, zoneid):
        """
        Get current light gate state for specified zone
        
        Args:
            zoneid (str): Zone identifier
            
        Returns:
            int: 0=Trigger, 1=Not Trigger
        """
        try:
            # This could be enhanced to maintain actual state tracking
            # For now, return default state or query from simulator
            return 1  # Default to Not Trigger
        except Exception as e:
            erack_logger.error("Error getting light gate state: {}".format(e))
            return 1

    def connect(self): # Mike: 2021/07/09
        doc={'head':{'device_name':'E88_interface', 'date':time.strftime("%Y%m%d-%H:%M:%S", time.localtime()), 'service':'request', 'typeName':'connection'}, 'data':{'connection':True}}
        self.sock.send(bytearray(json.dumps(doc) + '\n', encoding='utf-8'))

    def disconnect(self): # Mike: 2021/07/09
        doc={'head':{'device_name':'E88_interface', 'date':time.strftime("%Y%m%d-%H:%M:%S", time.localtime()), 'service':'request', 'typeName':'connection'}, 'data':{'connection':False}}
        self.sock.send(bytearray(json.dumps(doc) + '\n', encoding='utf-8'))

    def reserved_update(self,shelfID,port_no):
        """
        Update shelf state to RESERVED and trigger ShelfStatusChange event
        
        :param shelf_id: Shelf identifier (e.g. 'TBD01P01')
        :return: Success status
        """
        try:
            erack_logger.info("RESERVED: Processing ShelfID={}".format(shelfID))
            erack_logger.debug(self.device_id)
            erack_logger.debug("RESERVED: Processing portNo={}".format(port_no))
            carrierID=self.carriers[port_no-1]['carrierID']
            shelfstatus=0
            if carrierID=="":
                erack_logger.warning("book by mcs but carrierID is empty")
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']="mcs"
                self.lots[port_no-1]['desc']="Waiting OP DROP,請放FOUP,Waiting FOUP Move In,等待OP放貨"
                self.lots[port_no-1]['status_no']=8
                self.lots[port_no-1]['background_color']=self.background_color.get(8,"")
                shelfstatus=4
                self.lots[port_no-1]['status_name']='Busy(Waiting OP DROP)'
            else:
                erack_logger.warning("book by mcs but carrierID is not empty")
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']="mcs"
                self.lots[port_no-1]['desc']="{} Waiting OP transfer".format(self.carriers[port_no-1]['carrierID'])
                self.lots[port_no-1]['status_no']=7
                self.lots[port_no-1]['background_color']=self.background_color.get(7,"")
                shelfstatus=3
                self.lots[port_no-1]['status_name']='Busy(Waiting OP Transfer)'
            
            success = self.locstatechg_update(shelfID,carrierID,shelfstatus,self.lots[port_no-1]['status_name'])


            self.notify_panel()

        except Exception as e:
            erack_logger.error("RESERVED: Error updating shelf {}: {}".format(shelfID, e))
            traceback.print_exc()
            return False
        
    def locstatechg_set(self,shelfID,ShelfState,port_no,remark=""):
        """
        Update shelf state 
        
       
        """
        try:
            erack_logger.info("locstatechg_set: Processing ShelfID={}".format(shelfID))
            erack_logger.info("locstatechg_set: Processing ShelfState={}".format(ShelfState))
            
            
            carrierID=self.carriers[port_no-1]['carrierID']
            shelfstatus=0
            erack_logger.warning("shelfID:{},NewshelfState:{},carrierID:{},remark:{}".format(shelfID,ShelfState,carrierID,remark))
            if ShelfState == 3:
                if carrierID=="":
                    if remark != "NONE":
                        
                        self.lots[port_no-1]['booked']=1
                        self.lots[port_no-1]['booked_for']="mcs"
                        self.lots[port_no-1]['desc']="MOVE Back to N2 Shelf,請取回N2櫃"
                        self.lots[port_no-1]['status_no']=1
                        self.lots[port_no-1]['background_color']=self.background_color.get(1,"")
                        self.lots[port_no-1]['status_name']='Busy'
                else:
                    if remark != "NONE":
                        
                        self.lots[port_no-1]['booked']=0
                        self.lots[port_no-1]['booked_for']=""
                        self.lots[port_no-1]['desc']="MOVE Back to N2 Shelf請取回N2櫃"
                        self.lots[port_no-1]['status_no']=1
                        self.lots[port_no-1]['background_color']=self.background_color.get(1,"")
                        self.lots[port_no-1]['status_name']='Busy'
                    else:
                        self.lots[port_no-1]['booked']=1
                        self.lots[port_no-1]['booked_for']="mcs"
                        self.lots[port_no-1]['desc']="{} Waiting OP transfer,{} 等待OP運送".format(carrierID,carrierID)
                        self.lots[port_no-1]['status_no']=7
                        self.lots[port_no-1]['background_color']=self.background_color.get(7,"")
                        self.lots[port_no-1]['status_name']='Busy(Waiting OP Transfer)'
            elif ShelfState == 5:
                if carrierID=="":
                    self.lots[port_no-1]['booked']=1
                    self.lots[port_no-1]['booked_for']="mcs"
                    if remark == "NONE":
                        self.lots[port_no-1]['desc']="per {} Waiting transfer,per {} 等待運送".format(carrierID,carrierID)
                        self.lots[port_no-1]['status_no']=3
                        self.lots[port_no-1]['background_color']=self.background_color.get(3,"")
                        self.lots[port_no-1]['status_name']='Busy(Waiting Drop)'
                    else:
                        self.lots[port_no-1]['desc']=remark
                        self.lots[port_no-1]['status_no']=9
                        self.lots[port_no-1]['background_color']=self.background_color.get(9,"")
                        self.lots[port_no-1]['status_name']='Busy'
                else:
                    self.lots[port_no-1]['booked']=1
                    self.lots[port_no-1]['booked_for']="mcs"
                    if remark == "NONE":
                        self.lots[port_no-1]['desc']="{} Waiting transfer,{} 等待運送".format(carrierID,carrierID)
                        self.lots[port_no-1]['status_no']=2
                        self.lots[port_no-1]['background_color']=self.background_color.get(2,"")
                        self.lots[port_no-1]['status_name']='Busy(Waiting Pick)'
                    else:
                        self.lots[port_no-1]['desc']=remark
                        self.lots[port_no-1]['status_no']=9
                        self.lots[port_no-1]['background_color']=self.background_color.get(9,"")
                        self.lots[port_no-1]['status_name']='Busy'
            elif ShelfState == 4:
                if carrierID=="":
                    self.lots[port_no-1]['booked']=1
                    self.lots[port_no-1]['booked_for']="mcs"
                    self.lots[port_no-1]['desc']="Waiting OP DROP,請放FOUP,Waiting FOUP Move In,等待OP放貨"
                    self.lots[port_no-1]['status_no']=8
                    self.lots[port_no-1]['background_color']=self.background_color.get(8,"")
                    self.lots[port_no-1]['status_name']='Busy(Waiting OP Drop)'
            elif ShelfState == 2:
                self.lots[port_no-1]['booked']=1
                self.lots[port_no-1]['booked_for']="mcs"
                self.lots[port_no-1]['desc']="FOR CIM TEST,借用CIM 測試"
                self.lots[port_no-1]['status_no']=6
                self.lots[port_no-1]['background_color']=self.background_color.get(6,"")
                self.lots[port_no-1]['status_name']='Disbled'
            elif ShelfState == 1:
                self.lots[port_no-1]['booked']=0
                self.lots[port_no-1]['booked_for']=""
                if remark == "NONE" or remark == "":
                    if carrierID=="":
                        self.lots[port_no-1]['desc']="Waiting FOUP Move In,請放FOUP"
                        self.lots[port_no-1]['status_no']=0
                        self.lots[port_no-1]['background_color']=self.background_color.get(0,"")
                        self.lots[port_no-1]['status_name']='Idle'
                    else:
                        self.lots[port_no-1]['desc']="{} Installed,{} 放置".format(carrierID,carrierID)
                        self.lots[port_no-1]['status_no']=99
                        self.lots[port_no-1]['background_color']=self.background_color.get(99,"")
                        self.lots[port_no-1]['status_name']='Busy'
                else:
                    if "N2" in remark:
                        self.lots[port_no-1]['desc']="Move Back to N2 Shelf,請取 回N2櫃"
                        self.lots[port_no-1]['status_no']=1
                        self.lots[port_no-1]['background_color']=self.background_color.get(1,"")
                        self.lots[port_no-1]['status_name']='Busy'
                    elif "RESERVE" in remark:
                        self.lots[port_no-1]['desc']="RESERVE_TO_OTHER_EQ,被其他EQ預約"
                        self.lots[port_no-1]['status_no']=9
                        self.lots[port_no-1]['status_name']='Busy'
                        self.lots[port_no-1]['background_color']=self.background_color.get(9,"")
                    erack_logger.warning("self.lots[{}]['status_no']:{}".format(port_no-1,self.lots[port_no-1]['status_no']))
            
            success = self.locstatechg_update(shelfID,carrierID,ShelfState,remark)


            self.notify_panel()

        

            
            
        
        except Exception as e:
            erack_logger.error("RESERVED: Error updating shelf {}: {}".format(shelfID, e))
            traceback.print_exc()
            return False
        
    def disableshelf(self,shelfID,port_no):
        """
        Update shelf state to disable and trigger ShelfStatusChange event
        
        :param shelf_id: Shelf identifier (e.g. 'TBD01P01')
        :return: Success status
        """
        try:
            erack_logger.info("DISABLESHELF: Processing ShelfID={}".format(shelfID))
            erack_logger.debug(self.device_id)
            erack_logger.debug("DISABLESHELF: Processing portNo={}".format(port_no))

            
            erack_logger.warning("disableshelf by mcs")
            self.lots[port_no-1]['booked']=1
            self.lots[port_no-1]['booked_for']=""
            self.lots[port_no-1]['desc']="FOR CIM TEST,借用CIM測試"
            self.lots[port_no-1]['status_no']=6
            self.lots[port_no-1]['background_color']=self.background_color.get(6,"")
            self.lots[port_no-1]['status_name']='Disable'
            
            
            success = self.locstatechg_update(shelfID,self.carriers[port_no-1]['carrierID'],2,"")


            self.notify_panel()
            
            
        
        except Exception as e:
            erack_logger.error("RESERVED: Error updating shelf {}: {}".format(shelfID, e))
            traceback.print_exc()
            return False
        
    def enableshelf(self,shelfID,port_no):
        """
        Update shelf state to enable and trigger ShelfStatusChange event
        
        :param shelf_id: Shelf identifier (e.g. 'TBD01P01')
        :return: Success status
        """
        try:
            erack_logger.info("enableshelf: Processing ShelfID={}".format(shelfID))
            erack_logger.debug(self.device_id)
            erack_logger.debug("enableshelf: Processing portNo={}".format(port_no))

            
            erack_logger.warning("enableshelf by mcs")
            self.lots[port_no-1]['booked']=0
            self.lots[port_no-1]['booked_for']=""
            if self.carriers[port_no-1]['carrierID'] == "":
                self.lots[port_no-1]['desc']="Waiting FOUP Move In,請放FOUP"
                self.lots[port_no-1]['status_no']=0
                self.lots[port_no-1]['background_color']=self.background_color.get(0,"")
                self.lots[port_no-1]['status_name']='Idle'
            else:
                self.lots[port_no-1]['desc']="{} Installed,{} 放置".format(self.carriers[port_no-1]['carrierID'],self.carriers[port_no-1]['carrierID'])
                self.lots[port_no-1]['status_no']=99
                self.lots[port_no-1]['background_color']=self.background_color.get(99,"")
                self.lots[port_no-1]['status_name']='Busy'
            
            
            success = self.locstatechg_update(shelfID,self.carriers[port_no-1]['carrierID'],1,"")


            self.notify_panel()
            
            
        
        except Exception as e:
            erack_logger.error("RESERVED: Error updating shelf {}: {}".format(shelfID, e))
            traceback.print_exc()
            return False

    def pickupauth(self, shelf_no, timeout=30):
        """
        Handle PICKUPAUTH remote command from HOST
        Set shelf to manual pickup reserved state (state 3) and manage timeout
        According to PICKUPAUTH.md specification:
        - State 3 (PICKUP Manual): 有CarrierID=7, 有Remark=1
        - State 1 (AVAIL): 有CarrierID=99, 無CarrierID=0
        
        Args:
            shelf_no: Shelf number (1-based)
            timeout: Reservation timeout in seconds (default 30)
        """
        try:
            # Validate shelf number
            if not (1 <= shelf_no <= len(self.carriers)):
                erack_logger.error("Invalid shelf number {} for PICKUPAUTH. Valid range: 1-{}".format(
                    shelf_no, len(self.carriers)))
                return
            
            slot_idx = shelf_no - 1
            rack_id = self.device_id
            port_no = shelf_no
            
            # Get CarrierLoc format
            res, CarrierLoc = tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
            if not res:
                erack_logger.error("Failed to generate CarrierLoc for shelf {} on rack {}".format(
                    shelf_no, rack_id))
                return
            
            # Get current carrier info
            carrier = self.carriers[slot_idx]
            current_carrierID = carrier.get('carrierID', '')
            
            # Get zone name
            zonename = carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
            
            # Set shelf to PICKUP (Manual) state immediately - ShelfState = 3
            self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['ShelfUnitState'] = 3
            self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID'] = current_carrierID
            
            
            
            erack_logger.info("PICKUPAUTH: Set shelf {} (CarrierLoc: {}) to PICKUP Manual state. CarrierID: '{}', lots status_no: {}".format(
                shelf_no, CarrierLoc, current_carrierID, self.lots[slot_idx]['status_no']))
            
            # Start timeout monitoring thread
            def _pickup_timeout_monitor():
                start_time = time.time()
                erack_logger.info("PICKUPAUTH: Started timeout monitoring for shelf {} (timeout: {}s)".format(
                    shelf_no, timeout))
                
                while time.time() - start_time < timeout:
                    try:
                        # Check if carrier has been removed (pickup completed)
                        current_carrier = self.carriers[slot_idx].get('carrierID', '')
                        if current_carrier == '':
                            # Pickup completed, restore to AVAIL state (state 1)
                            self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['ShelfUnitState'] = 1
                            self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID'] = ''
                            
                            # Update self.lots status to AVAIL - 無CarrierID = status_no 0
                            self.lots[slot_idx]['status_no'] = 0
                            self.lots[slot_idx]['background_color']=self.background_color.get(0,"")
                            self.lots[slot_idx]['status_name'] = 'Idle'
                            self.lots[slot_idx]['desc'] = 'Waiting FOUP Move In,請放FOUP'
                            
                            # Trigger shelf status change back to AVAIL via E88 Zone - Thread Safe
                            if hasattr(self.E88_Zones.Data[zonename], 'set_shelf_state'):
                                self.lock.acquire()
                                try:
                                    self.E88_Zones.Data[zonename].set_shelf_state(CarrierLoc, '', 1, '')
                                finally:
                                    self.lock.release()
                            
                            erack_logger.info("PICKUPAUTH: Pickup completed for shelf {}. Restored to AVAIL state, lots status_no: {}".format(
                                shelf_no, self.lots[slot_idx]['status_no']))
                            return
                            
                    except Exception as e:
                        erack_logger.error("PICKUPAUTH: Error during pickup monitoring for shelf {}: {}".format(
                            shelf_no, e))
                        traceback.print_exc()
                        break
                    
                    time.sleep(1)
                
                # Timeout reached, restore to AVAIL state (state 1)
                try:
                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['ShelfUnitState'] = 1
                    
                    # Check current CarrierID status at timeout
                    timeout_carrierID = self.carriers[slot_idx].get('carrierID', '')
                    
                    if timeout_carrierID:
                        # Has CarrierID - status_no = 99 (AVAIL 有貨顏色)
                        self.lots[slot_idx]['status_no'] = 99
                        self.lots[slot_idx]['background_color']=self.background_color.get(99,"")
                        self.lots[slot_idx]['status_name'] = 'Busy'
                        self.lots[slot_idx]['desc'] = '{} Installed,{} 放置'.format(timeout_carrierID, timeout_carrierID)
                    else:
                        # No CarrierID - status_no = 0 (AVAIL 無貨顏色)
                        self.lots[slot_idx]['status_no'] = 0
                        self.lots[slot_idx]['background_color']=self.background_color.get(0,"")
                        self.lots[slot_idx]['status_name'] = 'Idle'
                        self.lots[slot_idx]['desc'] = 'Waiting FOUP Move In,請放FOUP'
                    
                    # Update ShelfUnit CarrierID to current status
                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID'] = timeout_carrierID
                    
                    # Trigger shelf status change back to AVAIL via E88 Zone - Thread Safe
                    if hasattr(self.E88_Zones.Data[zonename], 'set_shelf_state'):
                        self.lock.acquire()
                        try:
                            self.E88_Zones.Data[zonename].set_shelf_state(CarrierLoc, timeout_carrierID, 1, 'PICKUPAUTH timeout')
                        finally:
                            self.lock.release()
                    
                    # Notify panel to update UI with timeout recovery state - 這是關鍵修正
                    self.notify_panel()
                    
                    erack_logger.warning("PICKUPAUTH: Timeout reached for shelf {} after {}s. Restored to AVAIL state, CarrierID: '{}', lots status_no: {}".format(
                        shelf_no, timeout, timeout_carrierID, self.lots[slot_idx]['status_no']))
                    
                except Exception as e:
                    erack_logger.error("PICKUPAUTH: Error during timeout recovery for shelf {}: {}".format(
                        shelf_no, e))
                    traceback.print_exc()
            
            # Start monitoring thread
            monitor_thread = threading.Thread(target=_pickup_timeout_monitor)
            monitor_thread.setDaemon(True)
            monitor_thread.start()
            
        except Exception as e:
            erack_logger.error("PICKUPAUTH: Failed to process pickup auth for shelf {}: {}".format(
                shelf_no, e))
            traceback.print_exc()

    def set_shelf_unit(self, carrier_loc, shelf_unit_id, shelf_unit_state, carrier_id=''):
        """Set ShelfUnit for specific location
        
        :param carrier_loc: Carrier location (e.g.: 'TBD01P01')
        :type carrier_loc: str
        :param shelf_unit_id: Shelf unit ID
        :type shelf_unit_id: str
        :param shelf_unit_state: Shelf unit state (0: unknown, 1: empty, 2: occupied, 3: error, 4: manual)
        :type shelf_unit_state: int
        :param carrier_id: Carrier ID
        :type carrier_id: str
        """
        try:
            if shelf_unit_state not in [0, 1, 2, 3, 4]:
                raise ValueError("Invalid shelf unit state. Must be 0-4 (unknown, empty, occupied, error, manual)")
            
            for zonename in self.zone_list:
                if carrier_loc in self.zone_list[zonename] and zonename in self.E88_Zones.Data:
                    self.E88_Zones.Data[zonename].ShelfUnit[carrier_loc] = {
                        'ShelfUnitID': shelf_unit_id,
                        'ShelfUnitState': shelf_unit_state,
                        'CarrierID': carrier_id
                    }
                    erack_logger.info("Location {} ShelfUnit updated to: ShelfUnitID={}, ShelfUnitState={}, CarrierID={}".format(
                        carrier_loc, shelf_unit_id, shelf_unit_state, carrier_id))
                    return True
                    
            erack_logger.warning("Location {} does not exist in device {}".format(carrier_loc, self.device_id))
            return False
        except Exception as e:
            erack_logger.error("Failed to set ShelfUnit: {}".format(e))
            return False

    def set_all_shelf_unit(self, shelf_unit_state, carrier_id=''):
        """Set ShelfUnit for all locations on this device
        
        :param shelf_unit_state: Shelf unit state (0: unknown, 1: empty, 2: occupied, 3: error, 4: manual)
        :type shelf_unit_state: int
        :param carrier_id: Carrier ID
        :type carrier_id: str
        """
        try:
            if shelf_unit_state not in [0, 1, 2, 3, 4]:
                raise ValueError("Invalid shelf unit state. Must be 0-4 (unknown, empty, occupied, error, manual)")
            
            for zonename in self.zone_list:
                if zonename in self.E88_Zones.Data:
                    for carrier_loc in self.zone_list[zonename]:
                        self.E88_Zones.Data[zonename].ShelfUnit[carrier_loc] = {
                            'ShelfUnitID': carrier_loc,
                            'ShelfUnitState': shelf_unit_state,
                            'CarrierID': carrier_id
                        }
                    
            erack_logger.info("Device {} all locations ShelfUnit updated to: ShelfUnitState={}, CarrierID={}".format(
                self.device_id, shelf_unit_state, carrier_id))
        except Exception as e:
            erack_logger.error("Failed to set all ShelfUnit: {}".format(e))

    def get_shelf_unit(self, carrier_loc=None):
        """Get ShelfUnit
        
        :param carrier_loc: Carrier location, if None returns all locations' units
        :type carrier_loc: str or None
        :return: Shelf unit info
        :rtype: dict or dict of dict
        """
        try:
            if carrier_loc:
                # Get specific location's unit
                for zonename in self.zone_list:
                    if carrier_loc in self.zone_list[zonename] and zonename in self.E88_Zones.Data:
                        return self.E88_Zones.Data[zonename].ShelfUnit.get(carrier_loc, {
                            'ShelfUnitID': carrier_loc,
                            'ShelfUnitState': 0,
                            'CarrierID': ''
                        })
                return {'ShelfUnitID': carrier_loc, 'ShelfUnitState': 0, 'CarrierID': ''}  # Default
            else:
                # Get all locations' units
                all_units = {}
                for zonename in self.zone_list:
                    if zonename in self.E88_Zones.Data:
                        for loc in self.zone_list[zonename]:
                            all_units[loc] = self.E88_Zones.Data[zonename].ShelfUnit.get(loc, {
                                'ShelfUnitID': loc,
                                'ShelfUnitState': 0,
                                'CarrierID': ''
                            })
                return all_units
        except Exception as e:
            erack_logger.error("Failed to get ShelfUnit: {}".format(e))
            return {'ShelfUnitID': carrier_loc, 'ShelfUnitState': 0, 'CarrierID': ''} if carrier_loc else {}

    def run(self):
        for i in range(self.rows*self.columns): # Mike: 2021/09/22
            rack_id=self.device_id
            port_no=i+1
            area_id=self.carriers[i]['area_id']
            zonename=area_id if area_id else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id

            res, CarrierLoc=tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
            if not res:
                # 使用新的報警觸發方法，避免重複觸發
                alarm_instance = self.trigger_alarm_by_type(alarms.SCSyntaxWarning, self.device_id, handler=self.secsgem_e88_h)
                raise alarm_instance

            self.E88_Zones.ZoneMap[CarrierLoc]=self.E88_Zones
            if zonename not in self.zone_list:
                self.zone_list[zonename]={}
            self.zone_list[zonename][CarrierLoc]={'StockerUnitID':CarrierLoc, 'StockerUnitState':0, 'CarrierID':''}

        for zonename in self.zone_list:
            if zonename in self.E88_Zones.Data:
                datasets={}
                datasets['ZoneSize']=self.E88_Zones.Data[zonename].ZoneSize + len(self.zone_list[zonename])
                datasets['ZoneCapacity']=self.E88_Zones.Data[zonename].ZoneCapacity + len(self.zone_list[zonename])
                self.E88_Zones.Data[zonename].StockerUnit.update(self.zone_list[zonename])
                self.E88_Zones.Data[zonename].ZoneUnitState[self.device_id]=1
                # Initialize ShelfUnit for each CarrierLoc
                for CarrierLoc in self.zone_list[zonename]:
                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]={'ShelfUnitID': CarrierLoc, 'ShelfUnitState': 1, 'CarrierID': ''}  # Initialize to empty state
            else:
                self.E88_Zones.add(zonename)
                datasets={}
                datasets['ZoneSize']=len(self.zone_list[zonename])
                datasets['ZoneCapacity']=len(self.zone_list[zonename])
                datasets['ZoneType']=self.zonetype # 1: eRack 2: dummy loadport
                datasets['StockerUnit']=dict(self.zone_list[zonename])
                datasets['ZoneUnitState']={self.device_id:1}
                # Initialize ShelfUnit for each CarrierLoc
                shelf_unit_dict = {}
                for CarrierLoc in self.zone_list[zonename]:
                    shelf_unit_dict[CarrierLoc] = {'ShelfUnitID': CarrierLoc, 'ShelfUnitState': 1, 'CarrierID': ''}  # Initialize to empty state
                datasets['ShelfUnit']=shelf_unit_dict
            self.E88_Zones.set(zonename, datasets)
            print("debug setting:", self.device_id, zonename, self.E88_Zones.Data[zonename].ZoneSize, self.E88_Zones.Data[zonename].ZoneCapacity, self.zone_list[zonename])

        print('\n<start eRack thread:{}>\n'.format(self.device_id))
        self.eRackStatusUpdate()
        E88_com_state=''
        last_E88_com_state=''
        start_up=True
        buf=''
        while not self.thread_stop:
            self.heart_beat=time.time()
            try:
                if not self.connected:
                    if not self.alarm_table[20051] and not start_up: #if rfid read error,rfid 讀取失敗,then launch movin event
                        # self.E88_Zones.Data[self.device_id].zone_alarm_set(20051, True)
                        # 使用新的報警觸發方法
                        self.trigger_alarm_by_type(alarms.ErackOffLineWarning, self.device_id, handler=self.secsgem_e88_h)
                        self.alarm_table[20051]=1
                        dataset={'DeviceID':self.device_id}
                        E88.report_event(self.secsgem_e88_h, E88.DeviceOffline, dataset)
                        for zonename in self.zone_list:
                            self.E88_Zones.Data[zonename].ZoneUnitState[self.device_id]=2
                            # Set all CarrierLoc ShelfUnit to error state when device is offline
                            for CarrierLoc in self.zone_list[zonename]:
                                # 設備離線時，將 ShelfUnit 設置為錯誤狀態並清除 CarrierID
                                if CarrierLoc in self.E88_Zones.Data[zonename].ShelfUnit:
                                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]['CarrierID'] = ''
                                else:
                                    self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]={'ShelfUnitID': CarrierLoc, 'ShelfUnitState': 3, 'CarrierID': ''}
                            state=0
                            for key, val in self.E88_Zones.Data[zonename].ZoneUnitState.items():
                                state=1 if val == 1 else 2 if val == 2 and state != 1 else 0
                            self.E88_Zones.Data[zonename].ZoneState=state
                    start_up=False
                    retry=0
                    while(retry<5 and not self.thread_stop): #fix 5
                        try:
                            print('Rack adapter {} connecting {}, {}'.format(self.device_id, self.ip, self.port))
                            self.sock=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                            self.sock.settimeout(5)
                            self.sock.connect((self.ip, self.port))
                            self.connected=True
                            self.syncing_time=time.time()
                            break
                        except Exception as e:
                            retry+=1
                            time.sleep(2)
                            pass
                    else:
                        print('Out loop for ')
                        # 使用新的報警觸發方法，避免重複觸發
                        alarm_instance = self.trigger_alarm_by_type(alarms.ConnectWarning, self.device_id, self.ip, self.port, handler=self.secsgem_e88_h)
                        raise alarm_instance
                    if self.alarm_table[20051]: #if rfid read error,rfid 讀取失敗,then launch movin event
                        # self.E88_Zones.Data[self.device_id].zone_alarm_set(20051, False)
                        # 清除報警時仍需要使用原有的方法
                        alarms.ErackOffLineWarning(self.device_id, handler=self.secsgem_e88_h)
                        self.secsgem_e88_h.clear_alarm(20051)
                        self.alarm_table[20051]=0
                    
                    # Clear connection-related warning alarms when connection is restored
                    try:
                        if hasattr(self.secsgem_e88_h, 'unit_alarm_clear'):
                            # Clear ConnectWarning (30001)
                            self.secsgem_e88_h.unit_alarm_clear(30001)
                            erack_logger.info("Cleared ConnectWarning alarm (30001) after connection restored")
                            
                            # Clear SocketNullStringWarning (30002)
                            self.secsgem_e88_h.unit_alarm_clear(30002)
                            erack_logger.info("Cleared SocketNullStringWarning alarm (30002) after connection restored")
                            
                            # Clear LinkLostWarning (30003)
                            self.secsgem_e88_h.unit_alarm_clear(30003)
                            erack_logger.info("Cleared LinkLostWarning alarm (30003) after connection restored")
                            
                            # Clear SocketFormatWarning (30004)
                            self.secsgem_e88_h.unit_alarm_clear(30004)
                            erack_logger.info("Cleared SocketFormatWarning alarm (30004) after connection restored")
                        else:
                            erack_logger.warning("Handler does not have unit_alarm_clear method")
                    except Exception as clear_ex:
                        erack_logger.error("Failed to clear connection warning alarms: {}".format(clear_ex))
                    dataset={'DeviceID':self.device_id}
                    E88.report_event(self.secsgem_e88_h, E88.DeviceOnline, dataset)
                    buf=''
                else:
                    for zonename in self.zone_list:
                        self.E88_Zones.Data[zonename].ZoneUnitState[self.device_id]=1
                        # Set all CarrierLoc ShelfUnit to empty state when device is online
                        for CarrierLoc in self.zone_list[zonename]:
                            # 只在設備剛上線時初始化 ShelfUnit 狀態，不要無條件重置 CarrierID
                            if CarrierLoc not in self.E88_Zones.Data[zonename].ShelfUnit:
                                self.E88_Zones.Data[zonename].ShelfUnit[CarrierLoc]={'ShelfUnitID': CarrierLoc, 'ShelfUnitState': 1, 'CarrierID': ''}
                        self.E88_Zones.Data[zonename].ZoneState=1
                    #==================================================================
                    try:
                        self.sock.settimeout(3) #chocp 2022/11/10 #from 10sec
                        tmp = self.sock.recv(2048).decode('utf-8')
                        # erack_logger.debug("tmp:{}".format(tmp))
                        # self.raw_logger.debug('TSC <= {}'.format(tmp))
                        buf=buf+tmp
                        if buf == '':
                            # print('SocketNullStringWarning')
                            raise GetSocketNullString()

                        begin=buf.find('[')
                        end=buf.find(']')

                        if  begin<0 or end<0:
                            continue
                        second_begin=buf.rfind('[')
                        if second_begin != begin and second_begin < end:
                            print('SocketFormatWarning', begin, end)
                            print(buf)
                            buf=''
                            # 使用新的報警觸發方法，避免重複觸發
                            alarm_instance = self.trigger_alarm_by_type(alarms.SocketFormatWarning, self.device_id, handler=self.secsgem_e88_h)
                            raise alarm_instance

                        raw_rx=buf[begin:end+1]
                        buf=buf[end+1:]

                        try:
                            received_data=json.loads(raw_rx) #avoid two echo in buffer
                            # erack_logger.debug("received_data:{}".format(received_data))
                            #query_payload=json.loads(raw_rx) #???? chocp 2021/12/15
                            # print(received_data)
                            
                            # Check message type and handle accordingly
                            if isinstance(received_data, dict):
                                message_type = received_data.get('typeName', '')
                                
                                if message_type == 'scan_result888888888':
                                    # Handle scan result
                                    self.handle_scan_result(received_data)
                                    continue  # Continue to next loop after handling scan result
                                elif message_type == 'lightgate_state_changed':
                                    # Handle light gate state change events
                                    data = received_data.get('data', {})
                                    success = self.handle_lightgate_event()
                                    
                                    if success:
                                        erack_logger.info("Light gate event processed successfully")
                                    else:
                                        erack_logger.error("Light gate event processing failed")
                                    continue  # Continue to next loop after handling event
                                else:
                                    # Normal query_payload handling
                                    query_payload = received_data
                            else:
                                if len(received_data)==1:
                                    if isinstance(received_data[0], dict):
                                        erack_logger.error("-------------------------------")
                                        erack_logger.error(received_data[0])
                                        list_of_received_data_key=received_data[0].keys()
                                        erack_logger.error(list_of_received_data_key)
                                        
                                        if "light_gate_state" in list_of_received_data_key:
                                            
                                            erack_logger.error("-----------------------------lll--")
                                            success = self.handle_lightgate_event()
                                            
                                            if success:
                                                erack_logger.info("Light gate event processed successfully")
                                            else:
                                                erack_logger.error("Light gate event processing failed")
                                            continue  # Continue to next loop after handling event

                                elif len(received_data)>1:
                                    query_payload = received_data
                        except:
                            print('SocketFormatWarning', 'parse json error')
                            print(raw_rx)
                            # 使用新的報警觸發方法，避免重複觸發
                            alarm_instance = self.trigger_alarm_by_type(alarms.SocketFormatWarning, self.device_id, handler=self.secsgem_e88_h)
                            raise alarm_instance
                    except socket.timeout:
                        # Normal timeout - continue with next iteration without error
                        continue
                    except GetSocketNullString:
                        # 使用新的報警觸發方法，避免重複觸發
                        alarm_instance = self.trigger_alarm_by_type(alarms.SocketNullStringWarning, self.device_id, handler=self.secsgem_e88_h)
                        raise alarm_instance

                    except Exception as e:
                        # Log detailed error information for debugging
                        erack_logger.error("Socket communication error for device {}: {}".format(self.device_id, str(e)))
                        traceback.print_exc()
                        
                        # Only trigger link lost warning after extended communication failure
                        if self.syncing_time and (time.time()-self.syncing_time > 10): #chocp 2021/10/4
                            erack_logger.warning("Extended communication failure detected for device {}".format(self.device_id))
                            # 使用新的報警觸發方法，避免重複觸發
                            alarm_instance = self.trigger_alarm_by_type(alarms.LinkLostWarning, self.device_id, handler=self.secsgem_e88_h)
                            raise alarm_instance
                        else:
                            # Short communication interruption - continue without alarm
                            erack_logger.debug("Temporary communication issue for device {}, retrying...".format(self.device_id))
                            self.sync=False
                            time.sleep(1)
                            continue

                    self.erack_status='UP'
                    self.sync=True
                    self.syncing_time=time.time()

                    datasets=[]
                    doc={'res':'no found', 'datasets':datasets, 'time':time.time()}

                    connection=((self.secsgem_e88_h.communicationState.current, self.secsgem_e88_h.controlState.current) == ('COMMUNICATING', 'ONLINE_REMOTE'))

                    
                    for idx, port in enumerate(query_payload): #have 12 pcs
                        erack_raw_data_logger.debug("ERACK==>TSC,idx:{},port:{}".format(idx,port))
                        if "status" in port.keys():
                            if idx > self.slot_num-1: #choc add 2021/11/9
                                break

                            ststus=port['status']
                            ststus_parse=ststus.split('_')
                            if len(ststus_parse) == 2: #8.22H-1
                                port['status']=ststus_parse[1]
                                self.carriers[idx]['direction']=ststus_parse[0]
                                if self.carriers[idx]['direction'] == self.carriers[idx]['direction_target']:
                                    self.carriers[idx]['direction_target']= ''

                            if port['status'] == 'ERROR' or port['status'] == 'DISABLE': #chocp:2021/5/31
                                self.carriers[idx]['status']='down'
                                self.lots[idx]['booked']=0 #2022/7/13 for residual book when slot error
                                self.lots[idx]['booked_for']='' #2022/7/13 for residual book when slot error
                                self.lots[idx]['status_name']='alarm'
                                self.lots[idx]['status_no']=5
                                self.lots[idx]['background_color']=self.background_color.get(5,"")
                                if not self.lots[idx]['desc']:  # Only update desc if it's empty
                                    if "UNKF" in port['carrierID'].strip():
                                        self.lots[idx]['desc']="rfid read fail,rfid讀取失敗"
                                    elif "UNKD" in port['carrierID'].strip():
                                        self.lots[idx]['desc']="duplicate cst id,cst id 重複"
                                    else:
                                        self.lots[idx]['desc']=port.get('errorCode', '')
                                self.carriers[idx]['carrierID']=port['carrierID'].strip()                               
                            elif port['status'] == 'TURNBACK':
                                self.carriers[idx]['status']='turnback'
                                self.lots[idx]['booked']=0 #2022/7/13 for residual book when slot error
                                self.lots[idx]['booked_for']=''
                            elif port['status'] == 'TURNFRONT':
                                self.carriers[idx]['status']='turnfront'
                                self.lots[idx]['booked']=0 #2022/7/13 for residual book when slot error
                                self.lots[idx]['booked_for']=''
                            else:
                                self.carriers[idx]['status']='up'
                                self.carriers[idx]['carrierID']=port['carrierID'].strip() #9/26 chocp
                                self.carriers[idx]['checked']=port.get('checked', 1) #chocp:2021/5/31
                                self.carriers[idx]['alarm']=port.get('alarm', '') # Mike: 2021/6/22
                                self.carriers[idx]['errorCode']=""
                                
                                # # Check if port has alarm and update status accordingly
                                # alarm_message = port.get('alarm', '')
                                # if alarm_message and alarm_message.strip():  # If alarm exists and is not empty
                                #     self.lots[idx]['status_no'] = 5
                                #     self.lots[idx]['status_name'] = 'alarm'
                                #     self.lots[idx]['desc'] = alarm_message
                                #     self.lots[idx]['alarm'] = alarm_message
                                
                                #port.get('check', True) ...........
                                if self.carriers[idx]['carrierID'] == '': #clear lot info
                                    self.carriers[idx]['create_time']=0 #for auto dispatch
                                    self.lots[idx]['lotID']=''
                                    self.lots[idx]['stage']=''
                                    self.lots[idx]['machine']=''
                                    self.lots[idx]['cust']=''
                                    self.lots[idx]['partID']=''
                                    self.lots[idx]['lottype']=''
                                    self.lots[idx]['automotive']=''
                                    self.lots[idx]['state']=''
                                    self.lots[idx]['holdcode']=''
                                    self.lots[idx]['turnratio']=0
                                    self.lots[idx]['eotd']=''
                                    self.lots[idx]['holdreas']=''
                                    self.lots[idx]['potd']=''
                                    self.lots[idx]['waferlot']=''
                                    self.lots[idx]['recipe']=''
                                    self.lots[idx]['lpt']=''
                                    self.lots[idx]['qty']=''
                                    self.lots[idx]['queue_time']=''
                                    self.lots[idx]['alarm']=''

                                    
                                    self.lots[idx]['buzzer']=''
                                    self.lots[idx]['device']=''
                                    if global_variables.erack_version == "KHCP":
                                        if self.lots[idx]['booked'] == 0 and self.lots[idx]['status_name'] != 'alarm':
                                            self.lots[idx]['status_no']=0
                                            self.lots[idx]['background_color']=self.background_color.get(0,"")
                                            self.lots[idx]['status_name']='Idle'
                                            self.lots[idx]['schedule_no']=''
                                            self.lots[idx]['desc']='Waiting FOUP Move In,請放FOUP'
                                            self.lots[idx]['installed_time']=''
                                    else:
                                        if self.lots[idx]['status_name'] != 'alarm':
                                            self.lots[idx]['status_no']=0
                                            self.lots[idx]['background_color']=self.background_color.get(0,"")
                                            self.lots[idx]['status_name']='Idle'
                                            self.lots[idx]['schedule_no']=''
                                            self.lots[idx]['desc']='Waiting FOUP Move In,請放FOUP'
                                        self.lots[idx]['installed_time']=''

                                    #self.lots[idx]['booked']=0 #chocp add 0917
                                else:
                                    if self.lots[idx]['status_no'] not in [2,3,7,8,9,1]:
                                        self.lots[idx]['booked']=0 #chocp 9/17
                                        self.lots[idx]['booked_for']='' #chocp 10/3

                                    if not self.carriers[idx].get('create_time', 0): 
                                        
                                        if self.lots[idx]['status_no'] == 0:
                                            erack_logger.warning("////////////////////")
                                            self.carriers[idx]['create_time']=time.time() #for auto dispatch
                                            self.lots[idx]['installed_time']=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.carriers[idx]['create_time']))
                                            self.lots[idx]['status_no']=99
                                            self.lots[idx]['background_color']=self.background_color.get(99,"")
                                            self.lots[idx]['status_name']='Busy'
                                            self.lots[idx]['desc']='{} Installed,{} 放置'.format(self.carriers[idx]['carrierID'],self.carriers[idx]['carrierID'])
                                            self.lots[idx]['booked']=0
                                            res, CarrierLoc=tools.print_rackport_format(rack_id, idx+1, self.rows, self.columns)
                                            self.locstatechg_update(CarrierLoc, self.carriers[idx]['carrierID'], 1, "")
                                        
                                        
                                    else:
                                        # 如果載具已存在但 installed_time 為空，則同步設置
                                        if not self.lots[idx].get('installed_time', ''):
                                            erack_logger.warning("******************************")
                                            self.lots[idx]['installed_time']=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.carriers[idx]['create_time']))
                                            # For RackNaming == 62, don't overwrite desc if carrier is booked
                                            
                                            # Keep existing desc for booked carriers
                                            if not self.lots[idx].get('status_no', 0):
                                                self.lots[idx]['status_no']=99
                                                self.lots[idx]['background_color']=self.background_color.get(99,"")
                                            if not self.lots[idx].get('status_name', ''):
                                                self.lots[idx]['status_name']='Busy'
                                            self.lots[idx]['desc']='{} Installed,{} 放置'.format(self.carriers[idx]['carrierID'],self.carriers[idx]['carrierID'])
                                            self.lots[idx]['booked']=0
                                            res, CarrierLoc=tools.print_rackport_format(rack_id, idx+1, self.rows, self.columns)

                                            self.locstatechg_update(CarrierLoc, self.carriers[idx]['carrierID'], 1, "")
                                            

                            if idx in range(self.begin, self.end): #chocp 2021/12/14
                                datasets_index={\
                                            'index':idx,\
                                            'lotID': self.lots[idx].get('lotID',''),\
                                            'stage':self.lots[idx].get('stage',''),\
                                            'product':self.lots[idx].get('product',''),\
                                            'machine':self.lots[idx].get('machine',''),\
                                            'cust':self.lots[idx].get('cust',''),\
                                            'partID':self.lots[idx].get('partID',''),\
                                            'lottype':self.lots[idx].get('lottype',''),\
                                            'automotive':self.lots[idx].get('automotive',''),\
                                            'state':self.lots[idx].get('state',''),\
                                            'holdcode':self.lots[idx].get('holdcode',''),\
                                            'turnratio':self.lots[idx].get('turnratio',0),\
                                            'eotd':self.lots[idx].get('eotd',''),\
                                            'holdreas':self.lots[idx].get('holdreas',''),\
                                            'potd':self.lots[idx].get('potd',''),\
                                            'waferlot':self.lots[idx].get('waferlot',''),\
                                            'desc':self.lots[idx].get('desc',''),\
                                            'device':self.lots[idx].get('device',''),\
                                            'booked':self.lots[idx].get('booked', 0),\
                                            'area_id':self.carriers[idx].get('area_id', ''),\
                                            'box_color':self.carriers[idx].get('box_color', 0), #chocp 2021/12/14
                                            'direction_target':self.carriers[idx].get('direction_target', ''),
                                            'recipe':self.lots[idx].get('recipe',''),
                                            'alarm':self.lots[idx].get('alarm',''),
                                            "lpt":self.lots[idx].get("lpt",""),
                                            "qty":self.lots[idx].get("qty",""),
                                            "lptdesc":self.lots[idx].get("stage",""),
                                            "queue_time":self.lots[idx].get("queue_time",""),
                                            "background_color":self.lots[idx].get('background_color', ''),
                                            "buzzer":self.lots[idx].get('buzzer', ''),
                                            'errorCode':self.lots[idx].get('errorCode', ''),
                                            'installed_time':self.lots[idx].get('installed_time', ''),
                                            'status_no':self.lots[idx].get('status_no', 0),
                                            'status_name':self.lots[idx].get('status_name', 'Idle'),
                                            'schedule_no':self.lots[idx].get('schedule_no', ''),
                                            'carrierID_before_scanning':self.lots[idx].get('carrierID_before_scanning', ''),
                                            'scan_request':self.lots[idx].get('scan_request', False),

                                            }
                                datasets_use={}
                                erack_data_item=[] #8.25.11-1
                                if global_variables.RackNaming == 9: #Qualcomm
                                    erack_data_item=global_variables.global_erack_item['QUALCOMM'].erack_data

                                elif global_variables.RackNaming in [23,16,34, 54]: #SJ
                                    erack_data_item=global_variables.global_erack_item['SJ'].erack_data

                                elif global_variables.RackNaming in [17,11]: #Jcet
                                    erack_data_item=global_variables.global_erack_item['JCET'].erack_data

                                elif global_variables.RackNaming == 26: #TI CBUMP
                                    erack_data_item=global_variables.global_erack_item['TI'].erack_data

                                elif global_variables.RackNaming == 24: #SkyworksSG
                                    erack_data_item=global_variables.global_erack_item['SKYWORKSSG'].erack_data

                                elif global_variables.RackNaming == 7: #Chipmos
                                    erack_data_item=global_variables.global_erack_item['CHIPMOS'].erack_data

                                elif global_variables.RackNaming in [18,62]: #KHCP
                                    erack_data_item=global_variables.global_erack_item['KHCP'].erack_data
                                    

                                else:
                                    erack_data_item=global_variables.global_erack_item['NORMAL'].erack_data
                                
                                erack_raw_data_logger.debug(datasets_index)
                                for i in erack_data_item:
                                    if i in datasets_index.keys():
                                        datasets_use[i]=datasets_index[i]
                                datasets.append(datasets_use)
                                

                                doc={'res':'found', 'datasets':datasets, 'time':time.time(), 'connection':connection}
                        elif "GRATING_STATUS" in port.keys():
                            new_grating_status=port.get("GRATING_STATUS","no status")
                            # Check if status changed
                            if new_grating_status != self.grating_status:
                                # Determine if we should trigger handle_lightgate_event
                                should_trigger = (
                                    (new_grating_status == "trigger") or  # Any status -> trigger
                                    (self.grating_status == "trigger" and new_grating_status in ['closed', 'opened'])  # trigger -> closed/opened
                                )

                                erack_logger.info("Status change detected: {} -> {}, should_trigger: {}".format(self.grating_status, new_grating_status, should_trigger))

                                # Update status first
                                self.grating_status=new_grating_status

                                # Handle trigger logic
                                if should_trigger:
                                    erack_logger.info("Triggering handle_lightgate_event due to status change")
                                    self.handle_lightgate_event()

                                # Update MCS send flag based on new status
                                if new_grating_status == "trigger":
                                    self.send_grating_status_to_mcs=True
                                elif new_grating_status in ['closed','opened']:
                                    self.send_grating_status_to_mcs=False


                    self.turn=(self.turn+1)%self.rows
                    self.begin=self.columns*self.turn
                    self.end=self.begin+self.columns
                    msg = bytearray(json.dumps(doc) + '\n', encoding='utf-8')
                    
                    # Add error handling for socket send operation
                    try:
                        self.sock.send(msg) #response remote query #chocp:2021/5/31
                        # erack_logger.debug("msg:{}".format(msg))
                        
                    except (BrokenPipeError, ConnectionResetError, OSError) as e:
                        erack_logger.error("Socket send error for device {}: {}".format(self.device_id, e))
                        # Mark connection as broken to trigger reconnection
                        self.connected=False
                        continue  # Continue to next loop iteration for reconnection
                    except Exception as e:
                        erack_logger.error("Unexpected socket error for device {}: {}".format(self.device_id, e))
                        self.connected=False
                        continue
                        
                    self.eRackStatusUpdate()

                    try:
                        E88_com_state=self.secsgem_e88_h.communicationState.current
                        if E88_com_state != last_E88_com_state:
                            last_E88_com_state=E88_com_state

                    except Exception as e:
                        print(e)

            except alarms.MyException as e: #ErackOffLineWarning
                #traceback.print_exc()
                self.sock.close()
                self.connected=False
                self.sync=False
                self.erack_status='DOWN'

                # output('AlarmSet', {'type':e.alarm_set, 'code':e.code, 'extend_code':e.sub_code, 'txt':e.txt})
                self.eRackStatusUpdate()
                time.sleep(1)

            except: #ErackOffLineWarning
                traceback.print_exc()
                self.sock.close()
                self.connected=False
                self.sync=False
                self.erack_status='DOWN'

                # output('AlarmSet', {'type':'Error', 'code':30000, 'extend_code':self.device_id, 'txt':traceback.format_exc()})
                self.eRackStatusUpdate()
                time.sleep(1)
                #self.secsgem_e82_h.set_alarm(self.error_code)
        else:
            for idx, carrier in enumerate(self.carriers): # Mike: 2021/12/01
                rack_id=self.device_id
                port_no=idx+1
                CarrierLoc=''
                zonename=carrier['area_id'] if carrier['area_id'] else self.groupID if (self.groupID and global_variables.RackNaming == 2) else self.device_id
                res, CarrierLoc=tools.print_rackport_format(rack_id, port_no, self.rows, self.columns)
                if not res:
                    # 使用新的報警觸發方法，只觸發報警不拋出異常
                    self.trigger_alarm_by_type(alarms.SCSyntaxWarning, rack_id, handler=self.secsgem_e88_h)

                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['StockerUnitState']=1
                self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]['CarrierID']=''

                if CarrierLoc in self.E88_Carriers.Mapping:
                    if self.E88_Carriers.Mapping[CarrierLoc] in self.E88_Carriers.Data:
                        # Check carrier state machine current state to avoid calling kill_carrier in none state
                        current_state = self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.current
                        if self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].CarrierState == 3:
                            self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.remove()
                        elif current_state != 'none':
                            # Only call kill_carrier when not in none state
                            self.E88_Carriers.Data[self.E88_Carriers.Mapping[CarrierLoc]].State.kill_carrier()
                            
                        else:
                            print("Warning: Carrier {} at location {} is already in none state, skip kill_carrier".format(self.E88_Carriers.Mapping[CarrierLoc], CarrierLoc))
                        self.locstatechg_update(CarrierLoc,"",1,"")
                        self.E88_Carriers.delete(self.E88_Carriers.Mapping[CarrierLoc])
                        self.zone_capacity_change(zonename, 'Inc')
                        if CarrierLoc in self.E88_Carriers.Mapping:
                            del self.E88_Carriers.Mapping[CarrierLoc]
                        self.read_carriers[idx]['carrierID']=''

            for zonename in self.zone_list:
                datasets={}
                datasets['ZoneSize']=self.E88_Zones.Data[zonename].ZoneSize - len(self.zone_list[zonename])
                datasets['ZoneCapacity']=self.E88_Zones.Data[zonename].ZoneCapacity - len(self.zone_list[zonename])
                self.zone_capacity_change(zonename, datasets['ZoneCapacity'])
                if datasets['ZoneSize'] > 0:
                    self.E88_Zones.set(zonename, datasets)
                    for CarrierLoc in self.zone_list[zonename]:
                        del self.E88_Zones.Data[zonename].StockerUnit[CarrierLoc]
                else:
                    self.E88_Zones.delete(zonename)
                print(zonename, datasets['ZoneSize'], datasets['ZoneCapacity'], self.zone_list[zonename])

            dataset={'DeviceID':self.device_id}
            E88.report_event(self.secsgem_e88_h, E88.DeviceOffline, dataset)
            self.sock.close()
            print('\n<end eRack thread:{}>\n'.format(self.device_id))