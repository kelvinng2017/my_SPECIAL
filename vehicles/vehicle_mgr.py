import threading
import queue
import logging
import traceback
import time
from semi.SecsHostMgr import E88_STK_Host
from semi.SecsHostMgr import E82_Host

from vehicles.vehicle import Vehicle
from vehicles.transporter import Transporter
from global_variables import output

class VehicleMgr(threading.Thread):
    __instance=None

    @staticmethod
    def getInstance():

        if VehicleMgr.__instance==None:
            VehicleMgr()

        return VehicleMgr.__instance

    def __init__(self):

        VehicleMgr.__instance=self
        self.vehicles={}
        self.api_queue=queue.Queue()
        self.tsclogger=logging.getLogger("tsc")

        threading.Thread.__init__(self)

    #for thread
    def run(self):
        
        while(True):
            try:
                obj=None
                try:
                    obj=self.api_queue.get(timeout=1) #if none, will hold
                except:
                    vehicle_pose_status_dict = {}
                    vehicle_pose_status_list = []
                    for vehicle_id, h_vehicle in self.vehicles.items():
                        vehicle_pose_status_list.append({
                            'VehicleID': h_vehicle.id,
                            'VehicleState': h_vehicle.AgvState,
                            'Message': h_vehicle.message,
                            'AlarmCode': h_vehicle.error_code,
                            'ForceCharge': h_vehicle.force_charge,
                            'Point': h_vehicle.adapter.last_point,
                            'Station': h_vehicle.at_station,
                            'Pose': [
                                h_vehicle.adapter.move['pose']['x'],
                                h_vehicle.adapter.move['pose']['y'],
                                h_vehicle.adapter.move['pose']['h'],
                                h_vehicle.adapter.move['pose']['z']
                            ],
                            'Battery': h_vehicle.adapter.battery['percentage'],
                            'Charge': h_vehicle.adapter.battery['charge'],
                            'Connected': h_vehicle.adapter.online['connected'],  # Mike: 2022/05/31
                            'Health': h_vehicle.adapter.battery['SOH'],
                            'MoveStatus': h_vehicle.adapter.move['status'],
                            'RobotStatus': h_vehicle.adapter.robot['status'],
                            'RobotAtHome': h_vehicle.adapter.robot['at_home'],
                            'Voltage': h_vehicle.adapter.battery['voltage'],
                            'Temperature': h_vehicle.adapter.battery['temperature'],
                            'Current': h_vehicle.adapter.battery['current'],
                            'RealTime': (h_vehicle.adapter.online['status'] == 'Ready')
                        })
                        if h_vehicle.heart_beat > 0 and time.time() - h_vehicle.heart_beat > 60:
                            h_vehicle.heart_beat = 0
                            self.tsclogger.info('{}'.format("<<<  Vehicle {} is dead. >>>".format(vehicle_id)))

                    vehicle_pose_status_dict['VehicleList']=vehicle_pose_status_list
                        
                    if vehicle_pose_status_dict:
                        output('AllVehiclePoseUpdate', vehicle_pose_status_dict)
                        continue
                
                tmp={}
                if obj and (obj['cmd']=='start' or obj['cmd']=='restart'):
                    self.tsclogger.info('{} '.format('<<< get VehicleSettings >>>'))
                    for idx, setting in enumerate(obj['config']):
                        vehicle_id=setting['vehicleID']
                        try:
                            h_vehicle=self.vehicles.pop(vehicle_id)
                        except:
                            h_vehicle=0
                        try:
                            if h_vehicle:
                                if h_vehicle.ip==setting['ip'] and h_vehicle.port==setting['port']:
                                    if setting['enable']=='yes':
                                        if not h_vehicle.is_alive():
                                            h_vehicle.start()
                                        self.tsclogger.info('{}'.format("<<< continue1: {} >>>".format(vehicle_id)))
                                        h_vehicle.update_params(setting)
                                        tmp[vehicle_id]=h_vehicle #end
                                        continue
                                    else:
                                        if not h_vehicle.is_alive():
                                            self.tsclogger.info('{}'.format("<<< continue2: {} >>>".format(vehicle_id)))
                                            h_vehicle.update_params(setting)
                                            tmp[vehicle_id]=h_vehicle #end
                                            continue
                                        self.tsclogger.info('{}'.format("<<< stop1: {} >>>".format(vehicle_id)))
                                        h_vehicle.thread_stop=True
                                        #time.sleep(5) #can't change vehicleID
                                else:
                                    self.tsclogger.info('{}'.format("<<< stop2: {} >>>".format(vehicle_id)))
                                    h_vehicle.thread_stop=True

                            if setting['model'] in ['Type_T']: # Mike: 2023/12/02
                                self.tsclogger.info('{}'.format("<<<  e88 transporter: {} >>>".format(vehicle_id)))
                                #dynamic assign secsgem_e88_h before create vehicle
                                secsgem_e88_h=E88_STK_Host.getInstance(vehicle_id)
                                #no obj or no thread alive
                                h_vehicle=Transporter(self, secsgem_e88_h, setting)
                            else:
                                self.tsclogger.info('{}'.format("<<< e82 vehicle: {} >>>".format(vehicle_id)))
                                #dynamic assign secsgem_e82_h before create vehicle
                                secsgem_e82_h=E82_Host.getInstance(vehicle_id)
                                #no obj or no thread alive
                                h_vehicle=Vehicle(self, secsgem_e82_h, setting)

                            if setting['enable']=='yes':
                                print("<<< new: {} >>>".format(vehicle_id))
                                self.tsclogger.info('{}'.format("<<< new: {} >>>".format(vehicle_id)))
                                # h_vehicle=Vehicle(setting) #avoid adapter not enable, with erack different
                                h_vehicle.setDaemon(True)
                                h_vehicle.start()

                            tmp[vehicle_id]=h_vehicle #end
                        except:
                            self.tsclogger.error('{} {} {} '.format(vehicle_id, 'start vehicle thread error', traceback.format_exc()))
                    #residual thread need clear ....
                    for vehicle_id, h_vehicle in self.vehicles.items():
                        self.tsclogger.info('{}'.format("<<< stop3: {} >>>".format(vehicle_id)))
                        if hasattr(h_vehicle, 'thread_stop'):
                            h_vehicle.thread_stop=True
                        
                    self.vehicles=tmp
            except:
                self.tsclogger.error('{} {} '.format('Vehicle mgr error', traceback.format_exc()))





            


