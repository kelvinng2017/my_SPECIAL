# 靜態路權與動態路權分析文檔

## 概述

在 TSC 系統中，車輛路由規劃器 (`vehicleRoutePlanner.py`) 實作了兩種路權管理機制：靜態路權和動態路權。這兩種機制協同工作，確保多車輛環境下的安全路徑規劃和交通管制。

## 技術實作分析

### 動態路權機制 (Dynamic Route Rights)

動態路權是系統的核心機制，允許車輛根據實際位置動態地獲取和釋放路權。

#### 核心配置參數

在 `RoutePlanner.__init__()` 方法中定義的關鍵參數：

```python
# algorithm/vehicleRoutePlanner.py:100-101
self.dynamic_release_right = True
self.release_right_base_on_location = True
```

#### 動態路權獲取流程

`get_right()` 方法 (line 526-1054) 實作完整的動態路權獲取邏輯：

1. **路權狀態檢查**
   - 檢查 `global_variables.global_occupied_station` 中的靜態路權佔用
   - 檢查 `global_variables.global_vehicles_location` 中的動態車輛位置

2. **衝突檢測機制**
   ```python
   # Check static route occupation
   if global_variables.global_occupied_station[group] not in ['', self.id]:
       # Route blocked by static occupation
       get_route = False
   
   # Check dynamic vehicle location
   if global_variables.global_vehicles_location[group] not in ['', self.id]:
       # Route blocked by moving vehicle
       get_route = False
   ```

3. **路權分配**
   當路徑可用時，系統會為整條路線分配路權：
   ```python
   for idx, route in enumerate(routes):
       if self.current_go_list[0][idx] == 'A':
           continue
       group_list = PoseTable.mapping[route]['group'].split("|")
       for group in group_list:
           global_variables.global_occupied_station[group] = self.id
           self.last_group_point[group] = route
   ```

#### 動態路權釋放機制

`clean_path()` 方法 (line 1100-1256) 實作智慧的路權釋放邏輯：

1. **位置基礎釋放**
   ```python
   if self.release_right_base_on_location:
       # Calculate position and angle to determine if route can be released
       distance2 = ((p_now[0] - p_route0[0])**2 + (p_now[1] - p_route0[1])**2)
       if distance2 < 1500**2:
           check = False  # Too close, don't release yet
   ```

2. **角度驗證**
   系統使用角度計算來確保車輛已安全通過路權點：
   ```python
   angle = abs(p_angle(p_route0, p_now) - p_angle(p_route1, p_now))
   if angle > 180:
       angle = 360 - angle
   if angle < 90:
       # Additional angle check for safety
   ```

### 靜態路權機制 (Static Route Rights)

靜態路權提供基礎的路權佔用管理，確保路徑的獨佔性。

#### 核心資料結構

1. **全域路權表**
   - `global_variables.global_occupied_station` - 記錄每個群組的靜態路權佔用者
   - `self.occupied_route` - 當前車輛佔用的路權清單

2. **執行緒安全機制**
   ```python
   # algorithm/vehicleRoutePlanner.py:110-111
   self.route_right_lock = threading.Lock()
   self.stop_cmd_lock = threading.Lock()
   ```

#### 靜態路權清理

`clean_right()` 方法 (line 1064-1098) 負責完全清理靜態路權：

```python
def clean_right(self, wait_update=False):
    if self.occupied_route:
        for route in self.occupied_route:
            group_list = PoseTable.mapping[route]['group'].split("|")
            for group in group_list:
                global_variables.global_occupied_station[group] = ''
        self.occupied_route = []
```

## 核心差異比較

| 特性 | 靜態路權 | 動態路權 |
|------|----------|----------|
| **分配方式** | 一次性獲取整條路徑 | 根據實際位置逐步獲取 |
| **釋放時機** | 任務完成或異常時 | 車輛通過後立即釋放 |
| **資源效率** | 較低，長時間佔用 | 較高，及時釋放資源 |
| **安全性** | 高，完全避免衝突 | 需精確位置計算 |
| **適用場景** | 簡單環境，低密度 | 複雜環境，高密度 |

## 關鍵配置參數說明

### 動態路權相關參數

```python
# Enable dynamic route right release
self.dynamic_release_right = True

# Enable location-based route right release
self.release_right_base_on_location = True

# Distance threshold for route release (1500mm)
distance_threshold = 1500**2

# Angle threshold for route release (15 degrees)
angle_threshold = 15
```

### 超時與重試參數

```python
# Route right acquisition timeout (180 seconds)
self.get_right_timeout = 180

# Find alternative way settings
self.enable_find_way = True
self.find_way_time = 3
self.max_find_way_cost = 60000
```

## 程式碼範例

### 路權衝突檢測範例

```python
def check_route_conflict(self, routes):
    """
    Check if route is blocked by other vehicles
    """
    for route in routes[1:]:
        group_list = PoseTable.mapping[route]['group'].split("|")
        for group in group_list:
            # Check static occupation
            if global_variables.global_occupied_station[group] not in ['', self.id]:
                self.logger.debug('Blocked at {} by {}'.format(
                    [route, group], 
                    global_variables.global_occupied_station[group]
                ))
                return False
            
            # Check dynamic vehicle location
            if global_variables.global_vehicles_location[group] not in ['', self.id]:
                self.logger.debug('*Blocked at {} by {}'.format(
                    [route, group], 
                    global_variables.global_vehicles_location[group]
                ))
                return False
    return True
```

### 智慧路權釋放範例

```python
def smart_release_route(self, current_position):
    """
    Release route rights based on vehicle position
    """
    if len(self.occupied_route) > 1 and self.release_right_base_on_location:
        pose0 = PoseTable.mapping[self.occupied_route[0]]
        pose1 = PoseTable.mapping[self.occupied_route[1]]
        
        # Calculate distance from first route point
        distance2 = ((current_position[0] - pose0['x'])**2 + 
                    (current_position[1] - pose0['y'])**2)
        
        # Release if vehicle is far enough
        if distance2 >= 1500**2:
            self.release_route_point(self.occupied_route[0])
```

## 改進建議

### 程式碼規範改進

1. **註解格式統一**
   ```python
   # Current inconsistent format
   # Mike: 2021/02/18
   
   # Recommended format
   # Enhanced route right management - 2021/02/18
   ```

2. **字串格式化統一**
   ```python
   # Current mixed usage
   self.logger.debug(f'Blocked at {route}')  # Avoid f-strings
   
   # Recommended format
   self.logger.debug('Blocked at {}'.format(route))
   ```

3. **變數命名改進**
   ```python
   # More descriptive variable names
   route_conflict_detected = False
   dynamic_release_enabled = True
   location_based_release = True
   ```

### 效能優化建議

1. **路權檢查快取**
   - 實作路權狀態快取機制，減少重複檢查
   - 使用事件驅動更新快取

2. **並行處理優化**
   - 優化鎖定機制，減少執行緒等待時間
   - 實作更細粒度的鎖定策略

3. **演算法改進**
   - 實作預測性路權分配
   - 加入機器學習優化路權釋放時機

## 相關檔案

- `algorithm/vehicleRoutePlanner.py` - 主要實作檔案
- `global_variables.py` - 全域變數定義
- `vehicles/vehicleAdapter.py` - 車輛適配器
- `tools.py` - 輔助工具函數

## 版本歷史

- 8.31.12 - 當前版本，包含完整的動態路權機制
- 歷史版本請參考 git commit 記錄

---

*本文檔基於 TSC 8.31.12 版本分析，最後更新：2024年*