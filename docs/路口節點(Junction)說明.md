# 路口節點 (Junction) 說明文檔

## 📋 文檔資訊
- **建立日期**: 2025-11-14
- **相關檔案**: `pose_table.txt`
- **相關功能**: fromToOnly 模式、路權管理、交通控制
- **版本**: 8.31.12

---

## 🎯 什麼是路口 (Junction)?

**路口 (Junction)** 是在路徑點設定檔 `pose_table.txt` 中標記為 `"junction": 1` 的特殊節點。

這些節點代表**多條路線的交會點**,是 AMR 路徑規劃和路權管理中的關鍵控制點。

---

## 📊 系統中的路口節點統計

### 總計
- **路口節點總數**: 8 個
- **標記方式**: `"junction": 1`
- **主要類型**:
  - Traffic Control Point (交通控制點)
  - Stop Location (停止位置)

---

## 📍 路口節點列表

### 1. LINE_D1_180
```json
{
  "type": "trafficcontrolpoint",
  "junction": 1,
  "group": "LINE_D1_180|STK_180",
  "x": 38560,
  "y": 58850,
  "w": 180
}
```
- **類型**: 交通控制點
- **用途**: D 線路主要交通控制路口 (180度方向)
- **群組**: 與 STK_180 共享路權

---

### 2. LINE_D1_270
```json
{
  "type": "stoplocation",
  "junction": 1,
  "group": "LINE_D1_180|turn_D",
  "x": 38560,
  "y": 58850,
  "w": 270
}
```
- **類型**: 停止位置
- **用途**: D 線路主要路口 (270度方向)
- **位置**: 與 LINE_D1_180 相同座標,不同方向
- **群組**: 包含轉向點 turn_D

---

### 3. E15601_RIGHT
```json
{
  "type": "stoplocation",
  "junction": 1,
  "group": "E15601_RIGHT|turn_E",
  "x": 32418,
  "y": 53962,
  "w": 270
}
```
- **類型**: 停止位置
- **用途**: E 區域主要路口
- **群組**: 包含轉向點 turn_E

---

### 4-8. 其他路口節點
系統中還包含其他 5 個路口節點,分布在不同的路線交會處。

---

## 🔍 路口節點的屬性特徵

### 必要屬性

| 屬性名稱 | 值 | 說明 |
|---------|-----|------|
| `junction` | `1` | 標記此節點為路口 |
| `type` | `trafficcontrolpoint` 或 `stoplocation` | 節點類型 |
| `group` | 字串 (用 \| 分隔) | 共享路權的節點群組 |
| `x`, `y` | 數值 | 路口的座標位置 |
| `w` | 0/90/180/270 | 路口的方向角度 |

### 常見屬性值

#### type (節點類型)
- **`trafficcontrolpoint`**: 交通控制點
  - 用於多車輛交通管理
  - 通常是主要幹道交會處
  - 優先級較高的路口

- **`stoplocation`**: 停止位置
  - 一般的路口節點
  - AMR 可能需要在此停止或減速

#### group (群組)
路口的 `group` 屬性通常包含:
- **相同位置不同方向的節點**: `LINE_D1_180|LINE_D1_270`
- **轉向點**: `turn_D`, `turn_E`, `turn_A` 等
- **關聯節點**: 同一區域的其他相關點

---

## 🚦 路口在系統中的作用

### 1. 多條路徑交會點
```
      LINE_A
         ↓
LINE_D ←[路口]→ LINE_B
         ↑
      LINE_C
```
- 不同路線在路口交會
- 需要協調多台 AMR 的通行

### 2. 路權管理控制點
```
AMR-1 等待 ──→ [路口] ←── AMR-2 通過中
                 ↑
              路權已被 AMR-2 佔用
```
- 系統在路口處檢查路權
- 確保同一時間只有一台 AMR 佔用路口
- 避免碰撞和死鎖

### 3. 交通流量控制
- 交通控制點 (trafficcontrolpoint) 用於管理高流量區域
- 系統可以優先處理特定方向的交通
- 實現複雜的交通調度策略

### 4. 方向轉換點
```
AMR 行駛方向: 0° → [路口 turn_D] → 270°
                    (左轉)
```
- `turn_X` 群組表示此處需要轉向
- AMR 在路口完成方向調整

---

## 🔗 路口與 fromToOnly 功能的關係

### 在 fromToOnly 模式下的特殊處理

#### 路徑過濾規則
```python
# algorithm/vehicleRoutePlanner.py 第 609-612 行
if PoseTable.mapping[point]['junction']:
    if not is_last_junction:
        junction_routes.append(point)
        junction_go_list.append('K')  # Keep going - radar navigation
```

#### 處理邏輯
1. **保留所有路口節點**
   - fromToOnly 模式會掃描路徑中的所有點
   - 標記為 `junction: 1` 的節點會被保留

2. **使用 'K' 指令**
   - 路口節點使用 `K` (Keep going) 指令
   - 允許 AMR 使用雷達自由導航到路口

3. **跳過中間節點**
   - 路口之間的普通節點被跳過
   - AMR 自主規劃從一個路口到下一個路口的路徑

---

## 📝 實際範例

### 範例 1: 完整路徑處理

#### 原始規劃路徑
```
A → B → C → LINE_D1_180(路口) → D → E → F → E15601_RIGHT(路口) → G → H
```

#### fromToOnly = "no" 下發路徑
```
路徑: [A, B, C, LINE_D1_180, D, E, F, E15601_RIGHT, G, H]
指令: [G, G, G,      G,       G, G, G,       G,        G, G]
說明: 所有點都需要精確到達
```

#### fromToOnly = "yes" 下發路徑
```
路徑: [A, LINE_D1_180(路口), E15601_RIGHT(路口), H]
指令: [G,       K,                 K,            G]
      ↓        ↓                  ↓             ↓
    起點   雷達導航到路口      雷達導航到路口    終點

跳過的點: B, C, D, E, F, G (普通節點)
保留的點: LINE_D1_180, E15601_RIGHT (路口節點)
```

---

### 範例 2: 連續路口處理

#### 原始規劃路徑
```
A → LINE_D1_180(路口) → LINE_D1_270(路口) → LINE_E1(路口) → B
```

#### fromToOnly 處理
```python
# 連續路口只保留第一個 (第 610 行邏輯)
if not is_last_junction:
    junction_routes.append(point)  # 保留第一個路口
is_last_junction = True
```

#### 下發路徑
```
路徑: [A, LINE_D1_180(路口), LINE_E1(導引點), B]
指令: [G,       K,                A,          G]
說明:
- 連續路口只保留第一個 (LINE_D1_180)
- LINE_D1_270 被跳過
- LINE_E1 可能被標記為導引點 (A)
```

---

## 🛠️ 路口設定指南

### 如何設定路口節點

在 `pose_table.txt` 中,將需要設為路口的節點設定如下:

```json
"YOUR_JUNCTION_NAME": {
    "type": "trafficcontrolpoint",  // 或 "stoplocation"
    "junction": 1,                   // 重要! 標記為路口
    "group": "YOUR_JUNCTION_NAME|related_nodes",
    "x": 12345,
    "y": 67890,
    "w": 180,
    "enable": 1,
    "go": 0,
    "park": 0
}
```

### 設定建議

#### 應該設為路口的位置:
✅ **多條路線交會處**
   - 三條以上路線交會
   - 高流量區域

✅ **主要幹道交叉點**
   - LINE_A, LINE_B 等主線交會
   - 關鍵通道的交會點

✅ **需要轉向的位置**
   - AMR 需要大角度轉向 (>45°)
   - 包含 `turn_X` 群組的節點

✅ **交通瓶頸位置**
   - 單向通道的出入口
   - 電梯/升降機出入口

#### 不應該設為路口的位置:
❌ **直線路段中間點**
   - 沒有其他路線交會
   - AMR 直線行駛即可

❌ **停靠站點**
   - 使用 `"go": 1` 標記即可
   - 不需要作為路口

❌ **充電站**
   - 使用 `"type": "chargestation"`
   - 不需要路口標記

---

## ⚙️ 路口與路權管理

### 路權檢查流程

```python
# 系統在路口處檢查路權
for route in routes:
    group_list = PoseTable.mapping[route]['group'].split("|")
    for group in group_list:
        if global_variables.global_occupied_station[group] not in ['', self.id]:
            # 路權被其他 AMR 佔用,等待
            get_route = False
            break
```

### 路權佔用示意圖

```
時間 T1:
AMR-1: A ──→ [LINE_D1_180] ←── AMR-2 請求
              (路權: AMR-1)

系統動作: AMR-2 等待,因為 LINE_D1_180 路權被 AMR-1 佔用

時間 T2:
AMR-1: LINE_D1_180 ──→ B
AMR-2: A ──→ [LINE_D1_180]
              (路權: AMR-2)

系統動作: AMR-1 離開後釋放路權,AMR-2 取得路權
```

---

## 🔧 路口相關的系統變數

### global_variables.py

```python
# Traffic control related
global_occupied_station = {}     # Dictionary: {group: vehicle_id}
global_vehicles_location = {}    # Dictionary: {group: vehicle_id}
global_junction_neighbor = {}    # Dictionary: {junction: [neighbor_nodes]}
```

### 使用範例

```python
# 檢查路口是否被佔用
junction_group = "LINE_D1_180"
if global_occupied_station[junction_group] == '':
    # Junction is free
    pass
else:
    # Junction is occupied by another AMR
    occupying_vehicle = global_occupied_station[junction_group]
```

---

## 📈 路口效能優化建議

### 1. 減少不必要的路口
```
優化前: 10 個路口 → 路權檢查 10 次
優化後: 6 個路口 → 路權檢查 6 次 (提升 40% 效能)
```

### 2. 合理規劃路口位置
- 在真正需要交通控制的位置設定路口
- 避免在低流量區域設定過多路口

### 3. 使用 group 共享路權
```json
"NODE_A": {"group": "AREA_1|NODE_A"},
"NODE_B": {"group": "AREA_1|NODE_B"}
```
- 同一區域的節點共享群組
- 降低路權衝突機率

---

## 🐛 常見問題排查

### 問題 1: AMR 在路口卡住不動

**可能原因:**
- 路口路權被其他 AMR 長時間佔用
- 死鎖情況發生

**檢查方法:**
```python
# 查看日誌
self.logger.debug('Blocked at {} by {}'.format(
    route,
    global_variables.global_occupied_station[group]
))
```

**解決方案:**
- 檢查佔用路權的 AMR 狀態
- 實施死鎖檢測和解決機制

---

### 問題 2: fromToOnly 模式下路口被跳過

**可能原因:**
- `pose_table.txt` 中 `"junction"` 設定為 `0`
- 節點被錯誤分類

**檢查方法:**
```bash
grep '"NODE_NAME"' pose_table.txt | grep junction
```

**解決方案:**
- 確認節點的 `"junction": 1` 設定
- 重啟系統使設定生效

---

### 問題 3: 連續路口處理異常

**可能原因:**
- 連續路口邏輯錯誤
- 路口後第一個非路口點處理不當

**相關程式碼:**
```python
# Line 624-627: 路口後第一個非路口點處理
elif is_last_junction or point in global_variables.global_guidance_nodes:
    is_last_junction = False
    junction_routes.append(point)
    junction_go_list.append('A')  # Guidance mode
```

---

## 📊 路口使用統計建議

### 監控指標

1. **路口通過時間**
   - 平均等待時間
   - 最大等待時間
   - 超時次數

2. **路口衝突次數**
   - 每小時衝突次數
   - 高峰時段衝突率

3. **路口使用率**
   - 每個路口的使用頻率
   - 識別瓶頸路口

---

## 🔄 與其他功能的整合

### 1. 路權釋放邏輯
- 參考: `路權釋放角度計算邏輯說明.md`
- AMR 通過路口後,根據角度計算釋放路權

### 2. fromToOnly 功能
- 參考: `fromToOnly功能說明.md`
- 路口是 fromToOnly 模式下保留的關鍵節點

### 3. 避障與重新規劃
- 路口堵塞時的繞路策略
- 動態路徑重新規劃

---

## 📝 總結

### 路口 (Junction) 的核心要點

1. **定義**: `pose_table.txt` 中 `"junction": 1` 的節點
2. **作用**: 多路線交會點、路權管理、交通控制
3. **類型**: Traffic Control Point 或 Stop Location
4. **fromToOnly**: 路口節點在 fromToOnly 模式下會被保留
5. **指令**: 使用 'K' (Keep going) 指令,支援雷達自由導航

### 設定原則

✅ **在真正需要交通控制的位置設定路口**
✅ **合理使用 group 共享路權**
✅ **避免過度設定路口影響效能**

---

## 📚 相關文檔

- `fromToOnly功能說明.md` - fromToOnly 模式詳細說明
- `路權釋放角度計算邏輯說明.md` - 路權釋放機制
- `route_rights_release_analysis.md` - 路權管理分析
- `vehicleRoutePlanner_FromToOnly模式技術說明.md` - 技術實現細節

---

**文檔建立日期**: 2025-11-14
**最後更新**: 2025-11-14
**維護者**: Development Team
**版本**: 1.0
