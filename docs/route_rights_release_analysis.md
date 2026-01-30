# 路權釋放機制詳細分析

## 概述

路權釋放是 TSC 系統中確保多車輛安全運行的關鍵機制。系統透過兩種主要方法來管理路權的釋放：完全路權釋放 (`clean_right`) 和動態路權釋放 (`clean_path`)。本文檔詳細分析所有觸發路權釋放的位置、條件和相關邏輯。

## 主要路權釋放方法

### 1. 完全路權釋放 - `clean_right()` 方法

**檔案位置**：`algorithm/vehicleRoutePlanner.py:1064-1098`

**核心功能**：
```python
def clean_right(self, wait_update=False):
    """
    Complete route rights cleanup for vehicle
    Releases all occupied routes and resets vehicle state
    """
    if self.occupied_route:
        for route in self.occupied_route:
            group_list = PoseTable.mapping[route]['group'].split("|")
            for group in group_list:
                global_variables.global_occupied_station[group] = ''
        self.occupied_route = []
        global_moveout_request[self.id] = ''
        global_variables.global_plan_route[self.id] = []
```

**釋放範圍**：清除車輛所有已佔用的路權，重置相關狀態變數

### 2. 動態路權釋放 - `clean_path()` 方法

**檔案位置**：`algorithm/vehicleRoutePlanner.py:1100-1256`

**核心功能**：根據車輛實際位置，智慧釋放已通過的路權點

**關鍵邏輯**：
```python
def clean_path(self, station=''):
    """
    Dynamic route rights release based on vehicle position
    Releases passed route points while maintaining safety
    """
    # Position-based release logic
    if self.release_right_base_on_location:
        distance2 = ((p_now[0] - p_route0[0])**2 + (p_now[1] - p_route0[1])**2)
        if distance2 >= 1500**2:  # Safety distance threshold
            # Release route point
            global_variables.global_occupied_station[group] = ''
```

## 詳細觸發位置分析

### A. 完全路權釋放 (`clean_right`) 觸發位置

#### 1. 路由規劃器內部觸發

| 觸發位置 | 觸發條件 | 說明 |
|----------|----------|------|
| `algorithm/vehicleRoutePlanner.py:923` | 移動命令 NAK 或 Reject | 當車輛移動命令失敗時，清理所有路權 |
| `algorithm/vehicleRoutePlanner.py:963` | 獲取路權超時 | 超過 `get_right_timeout` 時間後強制清理 |
| `algorithm/vehicleRoutePlanner.py:1338` | 規劃器執行結束 | 規劃器 `run()` 方法結束時的清理 |

**詳細程式碼分析**：
```python
# Line 923: Movement command failure handling
if (self.adapter.move_cmd_nak or self.adapter.move_cmd_reject) and not self.adapter.cmd_sending:
    self.clean_route()
    th = threading.Thread(target=self.clean_right,)
    th.setDaemon(True)
    th.start()
```

#### 2. 車輛適配器觸發

| 檔案位置 | 行號 | 觸發條件 | 方法 |
|----------|------|----------|------|
| `vehicles/vehicleAdapter.py` | 240 | 警報重置 | `alarm_reset()` |
| `vehicles/vehicleAdapter.py` | 310 | 停止命令處理 | `msg_decode()` |
| `vehicles/vehicleAdapter.py` | 396 | 車輛到達目標點 | `msg_decode()` |
| `vehicles/vehicleAdapter.py` | 549 | 機器人鎖定獲得 | `msg_decode()` |
| `vehicles/vehicleAdapter.py` | 715 | 特定狀態變更 | `msg_decode()` |
| `vehicles/vehicleAdapter.py` | 1383 | 車輛停止 | `vehicle_stop()` |
| `vehicles/vehicleAdapter.py` | 2012 | 適配器執行結束 | `run()` |

**關鍵觸發條件範例**：
```python
# vehicles/vehicleAdapter.py:240 - Alarm reset
def alarm_reset(self):
    self.planner.current_route.clear()
    self.planner.current_go_list.clear()
    self.planner.clean_right(True)
    self.reset_all_alarm()

# vehicles/vehicleAdapter.py:549 - Robot lock acquired
if self.robot_get_lock:
    self.planner.clean_right(False)
```

#### 3. 運輸車適配器觸發

| 檔案位置 | 行號 | 觸發條件 | 說明 |
|----------|------|----------|------|
| `vehicles/transporterAdapter.py` | 227 | 警報重置 | 與車輛適配器類似的處理邏輯 |
| `vehicles/transporterAdapter.py` | 294 | 停止命令處理 | 停止命令接收時的清理 |
| `vehicles/transporterAdapter.py` | 386 | 車輛到達目標點 | 到達終點時的路權清理 |
| `vehicles/transporterAdapter.py` | 548 | 機器人鎖定獲得 | 獲得機器人控制權時 |
| `vehicles/transporterAdapter.py` | 711 | 特定狀態變更 | 狀態變更觸發的清理 |
| `vehicles/transporterAdapter.py` | 1290 | 車輛停止 | 緊急停止時的處理 |
| `vehicles/transporterAdapter.py` | 1685 | 適配器執行結束 | 適配器生命週期結束 |

#### 4. 警報處理系統觸發

| 檔案位置 | 行號 | 觸發條件 | 配置控制 |
|----------|------|----------|----------|
| `vehicles/vehicle.py` | 1203 | 車輛警報處理 | `ReleaseRightWhenDisconnected` 設定 |
| `vehicles/transporter.py` | 892 | 運輸車警報處理 | 連線狀態檢查 |

**警報處理邏輯**：
```python
# vehicles/vehicle.py:1203
if (self.adapter.online['connected'] or 
    global_variables.TSCSettings.get('Safety', {}).get('ReleaseRightWhenDisconnected','no') == 'yes'):
    self.adapter.planner.clean_right(False)
```

### B. 動態路權釋放 (`clean_path`) 觸發位置

#### 1. 車輛移動過程觸發

| 檔案位置 | 行號 | 觸發條件 | 詳細說明 |
|----------|------|----------|----------|
| `vehicles/vehicleAdapter.py` | 382 | 動態釋放啟用或到達終點 | `dynamic_release_right` 控制 |
| `vehicles/vehicleAdapter.py` | 391 | 車輛到達點位 | 每次到達路徑點時觸發 |
| `vehicles/vehicleAdapter.py` | 455 | 有路由或佔用路權 | 狀態檢查觸發 |
| `vehicles/vehicleAdapter.py` | 792 | 狀態更新 | 定期狀態更新時 |

**動態釋放觸發條件**：
```python
# vehicles/vehicleAdapter.py:382
if (self.planner.dynamic_release_right or 
    self.move['at_point'] == self.cmd_path[-1]):
    self.planner.clean_path(self.move['at_point'])
```

#### 2. 運輸車移動過程觸發

| 檔案位置 | 行號 | 觸發條件 | 對應邏輯 |
|----------|------|----------|----------|
| `vehicles/transporterAdapter.py` | 372 | 動態釋放啟用或到達終點 | 與車輛適配器相同邏輯 |
| `vehicles/transporterAdapter.py` | 381 | 車輛到達點位 | 路徑點到達觸發 |
| `vehicles/transporterAdapter.py` | 438 | 有路由或佔用路權 | 路權狀態檢查 |
| `vehicles/transporterAdapter.py` | 773 | 狀態更新 | 週期性狀態檢查 |

## 觸發條件詳細分析

### 完全路權釋放條件

1. **系統異常條件**
   ```python
   # Error conditions triggering complete release
   conditions = [
       'move_cmd_nak',           # Movement command negative acknowledgment
       'move_cmd_reject',        # Movement command rejection
       'alarm_triggered',        # System alarm activation
       'connection_lost',        # Communication disconnection
       'timeout_exceeded'        # Route acquisition timeout
   ]
   ```

2. **正常操作條件**
   ```python
   # Normal operation conditions
   normal_conditions = [
       'task_completion',        # Task successfully completed
       'manual_stop',           # Manual stop command
       'system_shutdown',       # System shutdown procedure
       'route_reset'            # Route planning reset
   ]
   ```

### 動態路權釋放條件

1. **位置基礎條件**
   ```python
   # Position-based release conditions
   def check_release_condition(self, current_position, route_point):
       """
       Check if route point can be released based on position
       """
       distance_threshold = 1500  # mm
       angle_threshold = 15       # degrees
       
       distance = self.calculate_distance(current_position, route_point)
       angle = self.calculate_angle_difference(current_position, route_point)
       
       return (distance >= distance_threshold and 
               angle <= angle_threshold)
   ```

2. **狀態基礎條件**
   ```python
   # State-based release conditions
   release_conditions = {
       'dynamic_release_enabled': self.dynamic_release_right,
       'location_based_release': self.release_right_base_on_location,
       'vehicle_moving': self.is_moving,
       'route_available': len(self.occupied_route) > 0
   }
   ```

## 安全性考量

### 1. 執行緒安全機制

```python
# Thread safety implementation
self.route_right_lock.acquire(True)
try:
    # Critical section for route rights modification
    for group in group_list:
        global_variables.global_occupied_station[group] = ''
finally:
    self.route_right_lock.release()
```

### 2. 錯誤處理機制

```python
# Error handling in route release
try:
    self.clean_right_operation()
except Exception as e:
    self.logger.warning('Exception in clean_right: {}'.format(
        traceback.format_exc()
    ))
    # Ensure locks are released even on error
    self.route_right_lock.release()
```

### 3. 狀態一致性保證

```python
# State consistency maintenance
def ensure_state_consistency(self):
    """
    Ensure global state consistency after route release
    """
    # Clear all related global variables
    global_moveout_request[self.id] = ''
    global_variables.global_plan_route[self.id] = []
    self.occupied_route = []
```

## 配置參數控制

### 動態釋放控制參數

```python
# Configuration parameters for route release
class RouteReleaseConfig:
    def __init__(self):
        self.dynamic_release_right = True          # Enable dynamic release
        self.release_right_base_on_location = True # Location-based release
        self.get_right_timeout = 180               # Timeout in seconds
        self.distance_threshold = 1500             # Distance in mm
        self.angle_threshold = 15                  # Angle in degrees
```

### 安全設定參數

```python
# Safety configuration
safety_settings = {
    'ReleaseRightWhenDisconnected': 'yes',  # Release on disconnection
    'AutoCleanOnError': True,               # Auto cleanup on error
    'ThreadSafeRelease': True               # Thread-safe operations
}
```

## 最佳實踐建議

### 1. 程式碼改進建議

```python
# Recommended code improvements

# Current inconsistent logging
self.logger.debug('Release: {}'.format(group))           # Good
self.logger.debug(f'*Release: {group}')                  # Avoid f-strings

# Recommended consistent format
self.logger.debug('Route release - Group: {} Status: {}'.format(
    group, 'completed'
))

# Improved error handling
def safe_route_release(self, route_list):
    """
    Safe route release with comprehensive error handling
    """
    try:
        self.route_right_lock.acquire(True)
        for route in route_list:
            self.release_single_route(route)
    except Exception as e:
        self.logger.error('Route release failed: {}'.format(str(e)))
        raise
    finally:
        if self.route_right_lock.locked():
            self.route_right_lock.release()
```

### 2. 效能優化建議

```python
# Performance optimization suggestions

# Batch route release for efficiency
def batch_route_release(self, route_batch):
    """
    Release multiple routes in single transaction
    """
    with self.route_right_lock:
        for route in route_batch:
            group_list = PoseTable.mapping[route]['group'].split("|")
            for group in group_list:
                global_variables.global_occupied_station[group] = ''
        
        # Single state update after batch operation
        self.update_global_state()

# Asynchronous release for non-critical scenarios
def async_route_release(self, route_list):
    """
    Asynchronous route release for performance
    """
    release_thread = threading.Thread(
        target=self.batch_route_release,
        args=(route_list,)
    )
    release_thread.setDaemon(True)
    release_thread.start()
```

## 故障排除指南

### 常見問題和解決方案

1. **路權未正確釋放**
   ```python
   # Diagnostic code for stuck route rights
   def diagnose_stuck_routes(self):
       """
       Diagnose and report stuck route rights
       """
       stuck_routes = []
       for vehicle_id, routes in global_variables.global_occupied_station.items():
           if routes and vehicle_id not in active_vehicles:
               stuck_routes.append((vehicle_id, routes))
       
       if stuck_routes:
           self.logger.warning('Stuck routes detected: {}'.format(stuck_routes))
           return stuck_routes
       return []
   ```

2. **執行緒鎖定問題**
   ```python
   # Deadlock prevention
   def safe_lock_acquisition(self, timeout=5.0):
       """
       Safe lock acquisition with timeout
       """
       if self.route_right_lock.acquire(timeout=timeout):
           return True
       else:
           self.logger.error('Failed to acquire route lock within {} seconds'.format(timeout))
           return False
   ```

## 監控和日誌

### 路權釋放監控

```python
# Route release monitoring
def monitor_route_release(self):
    """
    Monitor route release operations
    """
    release_metrics = {
        'total_releases': 0,
        'dynamic_releases': 0,
        'complete_releases': 0,
        'failed_releases': 0
    }
    
    # Log release statistics
    self.logger.info('Route release metrics: {}'.format(release_metrics))
```

### 建議的日誌格式

```python
# Standardized logging format
def log_route_release(self, release_type, route_info, status):
    """
    Standardized route release logging
    """
    log_message = 'Route Release - Type: {} Vehicle: {} Route: {} Status: {}'.format(
        release_type, self.id, route_info, status
    )
    
    if status == 'success':
        self.logger.info(log_message)
    else:
        self.logger.error(log_message)
```

## 相關檔案索引

- **主要實作檔案**：
  - `algorithm/vehicleRoutePlanner.py` - 核心路權釋放邏輯
  - `vehicles/vehicleAdapter.py` - 車輛適配器觸發點
  - `vehicles/transporterAdapter.py` - 運輸車適配器觸發點

- **支援檔案**：
  - `vehicles/vehicle.py` - 車輛警報處理
  - `vehicles/transporter.py` - 運輸車警報處理
  - `global_variables.py` - 全域變數定義

- **配置檔案**：
  - `TSCSettings` - 系統配置參數
  - `Safety` 設定 - 安全相關配置

---

*本文檔基於 TSC 8.31.12 版本分析，詳細記錄了 25 個路權釋放觸發點的完整資訊。最後更新：2024年*