"""
單車區路徑監控模組 (Bike Zone Route Monitor)

功能：
1. 讀取單車區配置資料
2. 提供從起點到終點的路徑規劃和移動控制
3. 監控車輛是否進入單車區
4. 當車輛進入/離開單車區時發出警示

使用方式：
    from bike_zone_monitor import BikeZoneMonitor

    # 初始化監控器
    monitor = BikeZoneMonitor()

    # 啟動監控
    monitor.start_monitoring(vehicle_id)

    # 規劃並執行從起點到終點的路徑
    monitor.move_to_destination(vehicle_id, start_point, end_point)
"""

import json
import os
import threading
import time
import logging
from typing import Dict, List, Tuple, Optional, Callable

import global_variables
from global_variables import Route, Vehicle, PoseTable


class BikeZoneConfig:
    """單車區配置管理類別"""

    def __init__(self, config_path: str = None):
        """
        初始化配置

        Args:
            config_path: 配置檔案路徑，預設為 param/bike_zone_config.json
        """
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                'param',
                'bike_zone_config.json'
            )

        self.config_path = config_path
        self.bike_zones: List[Dict] = []
        self.monitoring_settings: Dict = {}
        self.load_config()

    def load_config(self) -> bool:
        """
        載入單車區配置檔案

        Returns:
            bool: 是否成功載入
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.bike_zones = config.get('bike_zones', [])
                    self.monitoring_settings = config.get('monitoring_settings', {
                        'check_interval_ms': 500,
                        'alert_on_enter': True,
                        'alert_on_exit': True,
                        'log_enabled': True
                    })
                return True
            else:
                logging.warning(f'單車區配置檔案不存在: {self.config_path}')
                return False
        except Exception as e:
            logging.error(f'載入單車區配置失敗: {e}')
            return False

    def reload_config(self) -> bool:
        """重新載入配置"""
        return self.load_config()

    def get_enabled_zones(self) -> List[Dict]:
        """取得所有啟用的單車區"""
        return [zone for zone in self.bike_zones if zone.get('enabled', False)]

    def get_zone_by_id(self, zone_id: str) -> Optional[Dict]:
        """依據 zone_id 取得單車區配置"""
        for zone in self.bike_zones:
            if zone.get('zone_id') == zone_id:
                return zone
        return None


class BikeZoneChecker:
    """單車區檢查器 - 判斷位置是否在單車區內"""

    def __init__(self, config: BikeZoneConfig):
        """
        初始化檢查器

        Args:
            config: BikeZoneConfig 配置實例
        """
        self.config = config

    def is_position_in_zone(self, x: int, y: int, zone: Dict) -> bool:
        """
        檢查座標位置是否在指定單車區內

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

    def is_node_in_zone(self, node_id: str, zone: Dict) -> bool:
        """
        檢查節點是否在指定單車區的節點列表中

        Args:
            node_id: 節點 ID
            zone: 單車區配置

        Returns:
            bool: 是否在區域內
        """
        zone_nodes = zone.get('nodes', [])
        if node_id in zone_nodes:
            return True

        # 如果節點不在列表中，檢查節點座標是否在邊界內
        node_info = PoseTable.mapping.get(node_id, {})
        if node_info:
            x = node_info.get('x', 0)
            y = node_info.get('y', 0)
            return self.is_position_in_zone(x, y, zone)

        return False

    def get_current_bike_zone(self, x: int, y: int, node_id: str = None) -> Optional[Dict]:
        """
        取得當前位置所在的單車區

        Args:
            x: X 座標
            y: Y 座標
            node_id: 節點 ID (可選)

        Returns:
            Dict or None: 所在的單車區配置，若不在任何單車區則返回 None
        """
        for zone in self.config.get_enabled_zones():
            # 先檢查節點
            if node_id and self.is_node_in_zone(node_id, zone):
                return zone
            # 再檢查座標
            if self.is_position_in_zone(x, y, zone):
                return zone

        return None

    def check_route_through_bike_zones(self, path: List[str]) -> List[Tuple[str, Dict]]:
        """
        檢查路徑中經過哪些單車區

        Args:
            path: 路徑節點列表

        Returns:
            List[Tuple[str, Dict]]: 經過的節點及其對應的單車區
        """
        result = []
        for node_id in path:
            node_info = PoseTable.mapping.get(node_id, {})
            x = node_info.get('x', 0)
            y = node_info.get('y', 0)

            zone = self.get_current_bike_zone(x, y, node_id)
            if zone:
                result.append((node_id, zone))

        return result


class BikeZoneMonitor(threading.Thread):
    """
    單車區監控器

    持續監控車輛位置，當車輛進入或離開單車區時發出通知
    """

    def __init__(self, config_path: str = None):
        """
        初始化監控器

        Args:
            config_path: 配置檔案路徑
        """
        threading.Thread.__init__(self)
        self.setDaemon(True)

        self.config = BikeZoneConfig(config_path)
        self.checker = BikeZoneChecker(self.config)
        self.logger = logging.getLogger('BikeZoneMonitor')

        # 監控狀態
        self._running = False
        self._monitored_vehicles: Dict[str, Dict] = {}  # vehicle_id -> 監控狀態
        self._lock = threading.Lock()

        # 回調函數
        self._on_enter_callbacks: List[Callable] = []
        self._on_exit_callbacks: List[Callable] = []

    def add_on_enter_callback(self, callback: Callable):
        """
        添加進入單車區的回調函數

        Args:
            callback: 回調函數，參數為 (vehicle_id, zone_info)
        """
        self._on_enter_callbacks.append(callback)

    def add_on_exit_callback(self, callback: Callable):
        """
        添加離開單車區的回調函數

        Args:
            callback: 回調函數，參數為 (vehicle_id, zone_info)
        """
        self._on_exit_callbacks.append(callback)

    def register_vehicle(self, vehicle_id: str):
        """
        註冊要監控的車輛

        Args:
            vehicle_id: 車輛 ID
        """
        with self._lock:
            if vehicle_id not in self._monitored_vehicles:
                self._monitored_vehicles[vehicle_id] = {
                    'current_zone': None,
                    'last_check_time': 0
                }
                self.logger.info(f'已註冊監控車輛: {vehicle_id}')

    def unregister_vehicle(self, vehicle_id: str):
        """
        取消註冊車輛監控

        Args:
            vehicle_id: 車輛 ID
        """
        with self._lock:
            if vehicle_id in self._monitored_vehicles:
                del self._monitored_vehicles[vehicle_id]
                self.logger.info(f'已取消監控車輛: {vehicle_id}')

    def start_monitoring(self):
        """啟動監控執行緒"""
        if not self._running:
            self._running = True
            self.start()
            self.logger.info('單車區監控已啟動')

    def stop_monitoring(self):
        """停止監控"""
        self._running = False
        self.logger.info('單車區監控已停止')

    def run(self):
        """監控執行緒主循環"""
        check_interval = self.config.monitoring_settings.get('check_interval_ms', 500) / 1000.0

        while self._running:
            try:
                self._check_all_vehicles()
            except Exception as e:
                self.logger.error(f'監控檢查發生錯誤: {e}')

            time.sleep(check_interval)

    def _check_all_vehicles(self):
        """檢查所有已註冊車輛的位置"""
        with self._lock:
            vehicle_ids = list(self._monitored_vehicles.keys())

        for vehicle_id in vehicle_ids:
            self._check_vehicle(vehicle_id)

    def _check_vehicle(self, vehicle_id: str):
        """
        檢查單一車輛是否進入/離開單車區

        Args:
            vehicle_id: 車輛 ID
        """
        try:
            # 取得車輛實例
            h_vehicle = Vehicle.h.vehicles.get(vehicle_id) if Vehicle.h else None
            if not h_vehicle or not h_vehicle.adapter:
                return

            # 取得車輛當前位置
            current_pos = h_vehicle.adapter.move.get('pose', {})
            x = current_pos.get('x', 0)
            y = current_pos.get('y', 0)
            current_node = h_vehicle.adapter.last_point

            # 檢查是否在單車區內
            current_zone = self.checker.get_current_bike_zone(x, y, current_node)

            with self._lock:
                if vehicle_id not in self._monitored_vehicles:
                    return

                prev_zone = self._monitored_vehicles[vehicle_id].get('current_zone')

                # 狀態變化檢測
                if current_zone and not prev_zone:
                    # 進入單車區
                    self._monitored_vehicles[vehicle_id]['current_zone'] = current_zone
                    self._on_vehicle_enter_zone(vehicle_id, current_zone)

                elif not current_zone and prev_zone:
                    # 離開單車區
                    self._monitored_vehicles[vehicle_id]['current_zone'] = None
                    self._on_vehicle_exit_zone(vehicle_id, prev_zone)

                elif current_zone and prev_zone:
                    # 可能切換到不同的單車區
                    if current_zone.get('zone_id') != prev_zone.get('zone_id'):
                        self._on_vehicle_exit_zone(vehicle_id, prev_zone)
                        self._monitored_vehicles[vehicle_id]['current_zone'] = current_zone
                        self._on_vehicle_enter_zone(vehicle_id, current_zone)

        except Exception as e:
            self.logger.error(f'檢查車輛 {vehicle_id} 發生錯誤: {e}')

    def _on_vehicle_enter_zone(self, vehicle_id: str, zone: Dict):
        """
        車輛進入單車區事件處理

        Args:
            vehicle_id: 車輛 ID
            zone: 單車區配置
        """
        zone_id = zone.get('zone_id', '')
        zone_name = zone.get('zone_name', '')
        warning_msg = zone.get('warning_message', '')

        self.logger.warning(f'[進入單車區] 車輛 {vehicle_id} 進入 {zone_name} ({zone_id})')

        if warning_msg and self.config.monitoring_settings.get('alert_on_enter', True):
            self.logger.warning(f'警示: {warning_msg}')

        # 執行回調
        for callback in self._on_enter_callbacks:
            try:
                callback(vehicle_id, zone)
            except Exception as e:
                self.logger.error(f'進入回調執行失敗: {e}')

    def _on_vehicle_exit_zone(self, vehicle_id: str, zone: Dict):
        """
        車輛離開單車區事件處理

        Args:
            vehicle_id: 車輛 ID
            zone: 單車區配置
        """
        zone_id = zone.get('zone_id', '')
        zone_name = zone.get('zone_name', '')

        if self.config.monitoring_settings.get('alert_on_exit', True):
            self.logger.info(f'[離開單車區] 車輛 {vehicle_id} 離開 {zone_name} ({zone_id})')

        # 執行回調
        for callback in self._on_exit_callbacks:
            try:
                callback(vehicle_id, zone)
            except Exception as e:
                self.logger.error(f'離開回調執行失敗: {e}')

    def is_vehicle_in_bike_zone(self, vehicle_id: str) -> Optional[Dict]:
        """
        檢查車輛是否在單車區內

        Args:
            vehicle_id: 車輛 ID

        Returns:
            Dict or None: 車輛所在的單車區，若不在則返回 None
        """
        with self._lock:
            if vehicle_id in self._monitored_vehicles:
                return self._monitored_vehicles[vehicle_id].get('current_zone')
        return None


class BikeZoneRouteController:
    """
    單車區路徑控制器

    提供從起點到終點的路徑規劃和移動控制功能
    遵循現有的移動命令方式 (ManualRoute)
    """

    def __init__(self, monitor: BikeZoneMonitor = None):
        """
        初始化控制器

        Args:
            monitor: BikeZoneMonitor 實例（可選）
        """
        self.logger = logging.getLogger('BikeZoneRouteController')
        self.monitor = monitor or BikeZoneMonitor()
        self.checker = self.monitor.checker

    def plan_route(self, source: str, destination: str,
                   avoid_vehicles: bool = True) -> Tuple[int, List[str]]:
        """
        規劃從起點到終點的路徑

        Args:
            source: 起點節點 ID
            destination: 終點節點 ID
            avoid_vehicles: 是否避開其他車輛

        Returns:
            Tuple[int, List[str]]: (成本, 路徑列表)，成本 < 0 表示無法到達
        """
        if not Route.h:
            self.logger.error('路徑規劃器未初始化')
            return -1, []

        # 計算需要避開的節點
        block_nodes = []

        if avoid_vehicles:
            for car in global_variables.global_vehicles_location_index:
                loc = global_variables.global_vehicles_location_index.get(car)
                if loc:
                    node_info = PoseTable.mapping.get(loc, {})
                    group_list = node_info.get('group', '').split('|')
                    for group in group_list:
                        block_nodes += global_variables.global_group_to_node.get(group, [])

        # 合併全域禁用節點
        block_nodes += global_variables.global_disable_nodes

        # 計算路徑
        cost, path = Route.h.get_a_route(
            source,
            destination,
            block_nodes=block_nodes,
            block_edges=global_variables.global_disable_edges,
            algo=global_variables.RouteAlgo,
            score_func=global_variables.score_func
        )

        self.logger.info(f'路徑規劃: {source} -> {destination}, 成本: {cost}, 路徑長度: {len(path)}')

        return cost, path

    def check_route_bike_zones(self, path: List[str]) -> List[Tuple[str, Dict]]:
        """
        檢查路徑經過的單車區

        Args:
            path: 路徑節點列表

        Returns:
            List[Tuple[str, Dict]]: 經過的節點及對應單車區
        """
        return self.checker.check_route_through_bike_zones(path)

    def move_vehicle(self, vehicle_id: str, path: List[str],
                     is_begin: bool = True, is_end: bool = True) -> bool:
        """
        控制車輛沿路徑移動

        Args:
            vehicle_id: 車輛 ID
            path: 路徑節點列表
            is_begin: 是否為起始移動
            is_end: 是否為結束移動

        Returns:
            bool: 是否成功發送移動命令
        """
        if not Vehicle.h:
            self.logger.error('車輛管理器未初始化')
            return False

        h_vehicle = Vehicle.h.vehicles.get(vehicle_id)
        if not h_vehicle:
            self.logger.error(f'找不到車輛: {vehicle_id}')
            return False

        if not h_vehicle.adapter:
            self.logger.error(f'車輛 {vehicle_id} 的 adapter 未初始化')
            return False

        # 檢查路徑經過的單車區
        bike_zone_nodes = self.check_route_bike_zones(path)
        if bike_zone_nodes:
            zones = set(zone.get('zone_name', '') for _, zone in bike_zone_nodes)
            self.logger.warning(f'路徑將經過單車區: {", ".join(zones)}')

        # 註冊車輛監控
        self.monitor.register_vehicle(vehicle_id)

        # 發送移動命令 (遵循現有的 move_control 方式)
        try:
            flags_begin = 1 if is_begin else 0
            flags_end = 1 if is_end else 0

            h_vehicle.adapter.move_control(path, flags_begin, flags_end)
            self.logger.info(f'已發送移動命令給車輛 {vehicle_id}')
            return True

        except Exception as e:
            self.logger.error(f'發送移動命令失敗: {e}')
            return False

    def move_to_destination(self, vehicle_id: str, destination: str,
                            is_begin: bool = True, is_end: bool = True,
                            avoid_vehicles: bool = True) -> Tuple[bool, List[str]]:
        """
        控制車輛從當前位置移動到目的地

        Args:
            vehicle_id: 車輛 ID
            destination: 目的地節點 ID
            is_begin: 是否為起始移動
            is_end: 是否為結束移動
            avoid_vehicles: 是否避開其他車輛

        Returns:
            Tuple[bool, List[str]]: (是否成功, 規劃的路徑)
        """
        if not Vehicle.h:
            self.logger.error('車輛管理器未初始化')
            return False, []

        h_vehicle = Vehicle.h.vehicles.get(vehicle_id)
        if not h_vehicle or not h_vehicle.adapter:
            self.logger.error(f'找不到車輛或 adapter: {vehicle_id}')
            return False, []

        # 取得當前位置
        source = h_vehicle.adapter.last_point
        if not source:
            self.logger.error(f'無法取得車輛 {vehicle_id} 的當前位置')
            return False, []

        # 規劃路徑
        cost, path = self.plan_route(source, destination, avoid_vehicles)

        if cost < 0:
            self.logger.error(f'無法規劃從 {source} 到 {destination} 的路徑')
            return False, []

        # 執行移動
        success = self.move_vehicle(vehicle_id, path, is_begin, is_end)

        return success, path

    def move_from_to(self, vehicle_id: str, source: str, destination: str,
                     is_begin: bool = True, is_end: bool = True,
                     avoid_vehicles: bool = True) -> Tuple[bool, List[str]]:
        """
        控制車輛從指定起點移動到目的地

        Args:
            vehicle_id: 車輛 ID
            source: 起點節點 ID
            destination: 目的地節點 ID
            is_begin: 是否為起始移動
            is_end: 是否為結束移動
            avoid_vehicles: 是否避開其他車輛

        Returns:
            Tuple[bool, List[str]]: (是否成功, 規劃的路徑)
        """
        # 規劃路徑
        cost, path = self.plan_route(source, destination, avoid_vehicles)

        if cost < 0:
            self.logger.error(f'無法規劃從 {source} 到 {destination} 的路徑')
            return False, []

        # 執行移動
        success = self.move_vehicle(vehicle_id, path, is_begin, is_end)

        return success, path


# 單例模式的全域監控器
_global_monitor: Optional[BikeZoneMonitor] = None
_global_controller: Optional[BikeZoneRouteController] = None


def get_monitor() -> BikeZoneMonitor:
    """取得全域單車區監控器實例"""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = BikeZoneMonitor()
    return _global_monitor


def get_controller() -> BikeZoneRouteController:
    """取得全域路徑控制器實例"""
    global _global_controller
    if _global_controller is None:
        _global_controller = BikeZoneRouteController(get_monitor())
    return _global_controller


# 便捷函數
def start_bike_zone_monitoring():
    """啟動單車區監控"""
    monitor = get_monitor()
    monitor.start_monitoring()
    return monitor


def stop_bike_zone_monitoring():
    """停止單車區監控"""
    monitor = get_monitor()
    monitor.stop_monitoring()


def register_vehicle_for_monitoring(vehicle_id: str):
    """註冊車輛進行單車區監控"""
    monitor = get_monitor()
    monitor.register_vehicle(vehicle_id)


def move_vehicle_to_destination(vehicle_id: str, destination: str,
                                avoid_vehicles: bool = True) -> Tuple[bool, List[str]]:
    """
    移動車輛到目的地並監控單車區

    Args:
        vehicle_id: 車輛 ID
        destination: 目的地節點 ID
        avoid_vehicles: 是否避開其他車輛

    Returns:
        Tuple[bool, List[str]]: (是否成功, 規劃的路徑)
    """
    controller = get_controller()
    return controller.move_to_destination(vehicle_id, destination,
                                          avoid_vehicles=avoid_vehicles)


def move_vehicle_from_to(vehicle_id: str, source: str, destination: str,
                         avoid_vehicles: bool = True) -> Tuple[bool, List[str]]:
    """
    從起點移動車輛到目的地並監控單車區

    Args:
        vehicle_id: 車輛 ID
        source: 起點節點 ID
        destination: 目的地節點 ID
        avoid_vehicles: 是否避開其他車輛

    Returns:
        Tuple[bool, List[str]]: (是否成功, 規劃的路徑)
    """
    controller = get_controller()
    return controller.move_from_to(vehicle_id, source, destination,
                                   avoid_vehicles=avoid_vehicles)


def check_vehicle_in_bike_zone(vehicle_id: str) -> Optional[Dict]:
    """
    檢查車輛是否在單車區內

    Args:
        vehicle_id: 車輛 ID

    Returns:
        Dict or None: 所在的單車區配置，不在則返回 None
    """
    monitor = get_monitor()
    return monitor.is_vehicle_in_bike_zone(vehicle_id)


# 範例用法
if __name__ == '__main__':
    # 設置日誌
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print('=== 單車區路徑監控模組 ===')
    print()

    # 載入配置
    config = BikeZoneConfig()
    print(f'已載入 {len(config.bike_zones)} 個單車區配置:')
    for zone in config.bike_zones:
        print(f"  - {zone.get('zone_name')} ({zone.get('zone_id')})")
        print(f"    邊界: {zone.get('boundary')}")
        print(f"    速度限制: {zone.get('speed_limit')} mm/s")

    print()
    print('使用範例:')
    print('  # 啟動監控')
    print('  start_bike_zone_monitoring()')
    print()
    print('  # 註冊車輛')
    print('  register_vehicle_for_monitoring("AGV01")')
    print()
    print('  # 移動車輛並監控單車區')
    print('  success, path = move_vehicle_from_to("AGV01", "C001", "C003")')
    print()
    print('  # 檢查車輛是否在單車區')
    print('  zone = check_vehicle_in_bike_zone("AGV01")')
