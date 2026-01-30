"""
單車區座標監控模組 (Bike Zone Coordinate Monitor)

不依賴路網，直接使用車輛座標來監控是否進入單車區

使用方式：
    from bike_zone_coordinate_monitor import BikeZoneCoordinateMonitor

    # 初始化監控器
    monitor = BikeZoneCoordinateMonitor()

    # 檢查座標是否在單車區內
    zone = monitor.check_position(x, y)

    # 持續監控某台車
    monitor.start_vehicle_monitoring(vehicle_id, get_position_func)
"""

import json
import os
import threading
import time
import logging
from typing import Dict, List, Optional, Callable, Tuple

from global_variables import output


class BikeZoneCoordinateMonitor:
    """
    單車區座標監控器

    純粹使用座標來判斷車輛是否在單車區內，不依賴路網
    """

    _instance = None

    @staticmethod
    def getInstance():
        """取得單例實例"""
        if BikeZoneCoordinateMonitor._instance is None:
            BikeZoneCoordinateMonitor._instance = BikeZoneCoordinateMonitor()
        return BikeZoneCoordinateMonitor._instance

    def __init__(self, config_path: str = None):
        """
        初始化監控器

        Args:
            config_path: 配置檔路徑，預設為 param/bike_zone_config.json
        """
        self.logger = logging.getLogger('BikeZoneCoordinateMonitor')

        # 配置
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                'param',
                'bike_zone_config.json'
            )
        self.config_path = config_path
        self.bike_zones: List[Dict] = []
        self.monitoring_settings: Dict = {
            'check_interval_ms': 500,
            'alert_on_enter': True,
            'alert_on_exit': True,
            'log_enabled': True
        }

        # 車輛監控狀態
        self._monitored_vehicles: Dict[str, Dict] = {}
        # 格式: { vehicle_id: { 'current_zone': zone_dict, 'get_position': callable } }

        self._monitoring_thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()

        # 載入配置
        self.load_config()

    def load_config(self) -> bool:
        """載入單車區配置"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.bike_zones = config.get('bike_zones', [])
                    settings = config.get('monitoring_settings', {})
                    self.monitoring_settings.update(settings)
                self.logger.info('已載入 {} 個單車區配置'.format(len(self.bike_zones)))
                return True
            else:
                self.logger.warning('配置檔不存在: {}'.format(self.config_path))
        except Exception as e:
            self.logger.error('載入配置失敗: {}'.format(e))
        return False

    def reload_config(self) -> bool:
        """重新載入配置"""
        return self.load_config()

    def get_enabled_zones(self) -> List[Dict]:
        """取得所有啟用的單車區"""
        return [z for z in self.bike_zones if z.get('enabled', False)]

    # ==================== 座標檢查 ====================

    def is_in_zone(self, x: int, y: int, zone: Dict) -> bool:
        """
        檢查座標是否在指定單車區內

        Args:
            x: X 座標
            y: Y 座標
            zone: 單車區配置

        Returns:
            bool: 是否在區域內
        """
        boundary = zone.get('boundary', {})
        min_x = boundary.get('min_x', 0)
        max_x = boundary.get('max_x', 0)
        min_y = boundary.get('min_y', 0)
        max_y = boundary.get('max_y', 0)

        return min_x <= x <= max_x and min_y <= y <= max_y

    def check_position(self, x: int, y: int) -> Optional[Dict]:
        """
        檢查座標位置所在的單車區

        Args:
            x: X 座標
            y: Y 座標

        Returns:
            Dict or None: 所在的單車區配置，不在任何單車區則回傳 None
        """
        for zone in self.get_enabled_zones():
            if self.is_in_zone(x, y, zone):
                return zone
        return None

    def check_path_coordinates(self, path: List[Tuple[int, int]]) -> List[Tuple[Tuple[int, int], Dict]]:
        """
        檢查路徑座標經過哪些單車區

        Args:
            path: 座標列表 [(x1,y1), (x2,y2), ...]

        Returns:
            List: 經過單車區的座標和區域 [((x,y), zone), ...]
        """
        result = []
        for x, y in path:
            zone = self.check_position(x, y)
            if zone:
                result.append(((x, y), zone))
        return result

    # ==================== 車輛監控 ====================

    def register_vehicle(self, vehicle_id: str, get_position_func: Callable[[], Tuple[int, int]]):
        """
        註冊車輛進行監控

        Args:
            vehicle_id: 車輛 ID
            get_position_func: 取得車輛座標的函數，回傳 (x, y)
        """
        with self._lock:
            self._monitored_vehicles[vehicle_id] = {
                'current_zone': None,
                'get_position': get_position_func
            }
        self.logger.info('已註冊車輛監控: {}'.format(vehicle_id))

    def unregister_vehicle(self, vehicle_id: str):
        """取消註冊車輛"""
        with self._lock:
            if vehicle_id in self._monitored_vehicles:
                del self._monitored_vehicles[vehicle_id]
                self.logger.info('已取消車輛監控: {}'.format(vehicle_id))

    def start_monitoring(self):
        """啟動監控執行緒"""
        if self._running:
            return

        self._running = True
        self._monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self._monitoring_thread.start()
        self.logger.info('單車區座標監控已啟動')

    def stop_monitoring(self):
        """停止監控"""
        self._running = False
        if self._monitoring_thread:
            self._monitoring_thread.join(timeout=2)
        self.logger.info('單車區座標監控已停止')

    def _monitoring_loop(self):
        """監控執行緒主迴圈"""
        interval = self.monitoring_settings.get('check_interval_ms', 500) / 1000.0

        while self._running:
            try:
                self._check_all_vehicles()
            except Exception as e:
                self.logger.error('監控檢查錯誤: {}'.format(e))
            time.sleep(interval)

    def _check_all_vehicles(self):
        """檢查所有已註冊車輛"""
        with self._lock:
            vehicles = list(self._monitored_vehicles.items())

        for vehicle_id, state in vehicles:
            self._check_vehicle(vehicle_id, state)

    def _check_vehicle(self, vehicle_id: str, state: Dict):
        """檢查單一車輛"""
        try:
            get_pos = state.get('get_position')
            if not get_pos:
                return

            # 取得當前座標
            x, y = get_pos()

            # 檢查是否在單車區內
            current_zone = self.check_position(x, y)
            prev_zone = state.get('current_zone')

            # 狀態變化偵測
            if current_zone and not prev_zone:
                # 進入單車區
                self._on_enter_zone(vehicle_id, current_zone, x, y)
                with self._lock:
                    if vehicle_id in self._monitored_vehicles:
                        self._monitored_vehicles[vehicle_id]['current_zone'] = current_zone

            elif not current_zone and prev_zone:
                # 離開單車區
                self._on_exit_zone(vehicle_id, prev_zone, x, y)
                with self._lock:
                    if vehicle_id in self._monitored_vehicles:
                        self._monitored_vehicles[vehicle_id]['current_zone'] = None

            elif current_zone and prev_zone:
                # 檢查是否切換到不同單車區
                if current_zone.get('zone_id') != prev_zone.get('zone_id'):
                    self._on_exit_zone(vehicle_id, prev_zone, x, y)
                    self._on_enter_zone(vehicle_id, current_zone, x, y)
                    with self._lock:
                        if vehicle_id in self._monitored_vehicles:
                            self._monitored_vehicles[vehicle_id]['current_zone'] = current_zone

        except Exception as e:
            self.logger.error('檢查車輛 {} 錯誤: {}'.format(vehicle_id, e))

    def _on_enter_zone(self, vehicle_id: str, zone: Dict, x: int, y: int):
        """車輛進入單車區事件"""
        zone_id = zone.get('zone_id', '')
        zone_name = zone.get('zone_name', '')
        speed_limit = zone.get('speed_limit', 0)
        warning_msg = zone.get('warning_message', '')

        if self.monitoring_settings.get('log_enabled', True):
            self.logger.warning('[進入單車區] {} 進入 {} ({}) 座標:({},{})'.format(
                vehicle_id, zone_name, zone_id, x, y))

        if self.monitoring_settings.get('alert_on_enter', True):
            output('BikeZoneAlert', {
                'event': 'enter',
                'vehicleID': vehicle_id,
                'zoneID': zone_id,
                'zoneName': zone_name,
                'speedLimit': speed_limit,
                'position': {'x': x, 'y': y},
                'message': warning_msg
            })

    def _on_exit_zone(self, vehicle_id: str, zone: Dict, x: int, y: int):
        """車輛離開單車區事件"""
        zone_id = zone.get('zone_id', '')
        zone_name = zone.get('zone_name', '')

        if self.monitoring_settings.get('log_enabled', True):
            self.logger.info('[離開單車區] {} 離開 {} ({}) 座標:({},{})'.format(
                vehicle_id, zone_name, zone_id, x, y))

        if self.monitoring_settings.get('alert_on_exit', True):
            output('BikeZoneAlert', {
                'event': 'exit',
                'vehicleID': vehicle_id,
                'zoneID': zone_id,
                'zoneName': zone_name,
                'position': {'x': x, 'y': y}
            })

    def get_vehicle_zone(self, vehicle_id: str) -> Optional[Dict]:
        """取得車輛當前所在的單車區"""
        with self._lock:
            if vehicle_id in self._monitored_vehicles:
                return self._monitored_vehicles[vehicle_id].get('current_zone')
        return None

    def is_vehicle_in_bike_zone(self, vehicle_id: str) -> bool:
        """檢查車輛是否在單車區內"""
        return self.get_vehicle_zone(vehicle_id) is not None


# ==================== 便捷函數 ====================

def get_monitor() -> BikeZoneCoordinateMonitor:
    """取得全域監控器實例"""
    return BikeZoneCoordinateMonitor.getInstance()


def check_position_in_bike_zone(x: int, y: int) -> Optional[Dict]:
    """
    檢查座標是否在單車區內

    Args:
        x: X 座標
        y: Y 座標

    Returns:
        Dict or None: 所在的單車區，不在則回傳 None
    """
    return get_monitor().check_position(x, y)


def start_monitoring():
    """啟動監控"""
    get_monitor().start_monitoring()


def stop_monitoring():
    """停止監控"""
    get_monitor().stop_monitoring()


def register_vehicle(vehicle_id: str, get_position_func: Callable[[], Tuple[int, int]]):
    """
    註冊車輛監控

    Args:
        vehicle_id: 車輛 ID
        get_position_func: 取得座標的函數，回傳 (x, y)
    """
    get_monitor().register_vehicle(vehicle_id, get_position_func)


# ==================== 使用範例 ====================

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print('=== 單車區座標監控模組 ===')
    print()

    monitor = BikeZoneCoordinateMonitor()
    print('已載入 {} 個單車區:'.format(len(monitor.bike_zones)))
    for zone in monitor.bike_zones:
        print('  - {} ({})'.format(zone.get('zone_name'), zone.get('zone_id')))
        print('    邊界: {}'.format(zone.get('boundary')))

    print()
    print('使用範例:')
    print()
    print('  # 直接檢查座標')
    print('  zone = check_position_in_bike_zone(50000, 24000)')
    print('  if zone:')
    print('      print("在單車區:", zone["zone_name"])')
    print()
    print('  # 監控車輛')
    print('  def get_agv_position():')
    print('      return (adapter.move["pose"]["x"], adapter.move["pose"]["y"])')
    print()
    print('  register_vehicle("AGV01", get_agv_position)')
    print('  start_monitoring()')
