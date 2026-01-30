# fromToOnly 模式路權保護機制分析

## 📋 文檔資訊
- **建立日期**: 2025-11-14
- **相關檔案**: `algorithm/vehicleRoutePlanner.py`
- **相關功能**: fromToOnly 路權管理、線段保護
- **版本**: 8.31.12

---

## ❓ 問題場景

### 場景描述
```
AMR-A 的路徑 (fromToOnly 開啟):
完整路徑: A點 → B點 → C點
下發路徑: [A點, B點, C點]
指令:     [G,   K,   G]

當 AMR-A 正在從 A 移動到 B 的中間時:
A點 ────────→ [AMR-A 目前位置] ─────→ B點 ─────→ C點

問題: 其他 AMR 可以進入 A-B 這個線段嗎?
```

### 具體範例
```
原始路徑規劃: A → node1 → node2 → B → node3 → C

fromToOnly 處理後:
- 如果 B 是路口(junction): 路徑 [A, B, C]
- 如果 B 是普通點:         路徑 [A, C] (B 被跳過)

本分析假設: B 是路口節點,路徑為 [A, B, C]
```

---

## 🎯 快速答案

### 問題: AMR-A 在 A 和 B 中間時,其他 AMR 能進入 A-B 線段嗎?

| AMR-A 位置 | A 點路權 | B 點路權 | 其他 AMR 能進入 A? | 其他 AMR 能進入 B? |
|-----------|---------|---------|-----------------|-----------------|
| **剛離開 A (< 2米)** | ✅ 被佔用 | ✅ 被佔用 | ❌ **不能** | ❌ **不能** |
| **離開 A (> 2米)** | ⚠️ 已釋放 | ✅ 被佔用 | ⚠️ 可能可以* | ❌ **不能** |
| **接近 B** | ⚠️ 已釋放 | ✅ 被佔用 | ⚠️ 可能可以* | ❌ **不能** |

**\*註**: 如果 A 和 B 有設定共享 group,則其他 AMR 仍然不能進入 A

### 結論

✅ **B 點始終受保護**: 當 AMR-A 在 A-B 線段上時,B 點的路權始終被佔用

⚠️ **A 點保護有限**: AMR-A 離開 A 點超過 2 米後,A 點路權會被釋放
- **有 group 共享**: 其他 AMR 仍被阻擋 ✅
- **無 group 共享**: 其他 AMR 可能可以進入 A ⚠️

💡 **最佳實踐**: 設定 A 和 B 共享同一個 group,確保完整保護

---

## ✅ 詳細分析: **可以保護,但保護機制有限制**

系統**有路權保護機制**,但保護範圍取決於以下因素:

1. **occupied_route (佔用路徑列表)**
2. **路權取得時機**
3. **路權釋放邏輯**

---

## 🔒 路權保護機制詳解

### 1. 路權取得機制

#### 程式碼位置: vehicleRoutePlanner.py 第 722-730 行

```python
for idx, route in enumerate(routes):
    if self.current_go_list[0][idx] == 'A':
        continue
    group_list = PoseTable.mapping[route]['group'].split("|")
    for group in group_list:
        global_variables.global_occupied_station[group] = self.id
        self.last_group_point[group] = route
    if len(self.occupied_route) == 0 or self.occupied_route[-1] != route:
        self.occupied_route.append(route)
```

#### 關鍵機制

**當 AMR 取得路徑時,會一次性佔用整段路徑的所有節點**:

```
AMR-A 取得路徑: [A點, B點, C點]

執行結果:
global_occupied_station['A的group'] = 'AMR-A'
global_occupied_station['B的group'] = 'AMR-A'
global_occupied_station['C的group'] = 'AMR-A'

occupied_route = ['A點', 'B點', 'C點']

關鍵: A, B, C 三個點的路權都被 AMR-A 佔用!
```

---

### 2. 其他 AMR 的路權檢查

#### 程式碼位置: vehicleRoutePlanner.py 第 655-674 行

```python
for route in routes[1:] + additional_routes:
    group_list = PoseTable.mapping[route]['group'].split("|")
    for group in group_list:
        try:
            if global_variables.global_occupied_station[group] not in ['', self.id]:
                # Blocked! Route is occupied by another AMR
                self.logger.debug('[{}] Blocked at {} by {}'.format(
                    self.id,
                    [route, group],
                    global_variables.global_occupied_station[group]
                ))
                block_by_mem = global_variables.global_occupied_station[group]
                get_route = False
                global_variables.global_plan_route[self.id] = sum(self.current_route, [])
                break
        except KeyError:
            global_variables.global_occupied_station[group] = ''
```

#### 檢查邏輯

**AMR-B 想要通過 A-B 或 B-C 線段時**:

```python
# 場景 1: AMR-B 想要通過 A 點
if global_occupied_station['A的group'] == 'AMR-A':  # 不是空的,也不是自己
    # Blocked! 等待
    get_route = False

# 場景 2: AMR-B 想要通過 B 點
if global_occupied_station['B的group'] == 'AMR-A':  # 不是空的,也不是自己
    # Blocked! 等待
    get_route = False

# 場景 3: AMR-B 想要通過 C 點
if global_occupied_station['C的group'] == 'AMR-A':  # 不是空的,也不是自己
    # Blocked! 等待
    get_route = False
```

**結果: 只要 AMR-B 的路徑包含 A, B 或 C 任何一點,都會被阻擋**

---

## 📊 保護機制示意圖

### 完整保護情況 (✅ 理想狀態)

```
時間 T1: AMR-A 取得路徑 [A點, B點, C點]
====================================================
路權狀態:
  A的group: AMR-A
  B的group: AMR-A
  C的group: AMR-A

occupied_route (AMR-A): ['A點', 'B點', 'C點']

AMR-A: A點 ──────→ B點 ──────→ C點
       ↑
     已佔用整段路徑的路權 (A, B, C 都被佔用)


時間 T2: AMR-A 在 A 和 B 中間
====================================================
AMR-A 位置: A ────→ [目前位置] ────→ B

occupied_route (AMR-A): 可能是 ['A點', 'B點', 'C點'] 或 ['B點', 'C點']
                        (取決於是否已釋放 A 點)

路權狀態:
  - 如果 AMR-A 離 A < 2000mm: A, B, C 都仍被佔用 ✅
  - 如果 AMR-A 離 A > 2000mm: A 被釋放, B, C 仍被佔用 ⚠️


時間 T3: AMR-B 想要通過 A 或 B
====================================================
AMR-B 路徑規劃: [其他點, A點, ...]

路權檢查 (情況 1 - AMR-A 離 A < 2米):
  global_occupied_station['A的group'] == 'AMR-A'  ← 被佔用!
  結果: AMR-B 被阻擋 ❌
  日誌: [AMR-B] Blocked at ['A點', 'A的group'] by AMR-A

路權檢查 (情況 2 - AMR-A 離 A > 2米):
  global_occupied_station['A的group'] == ''  ← 已釋放!
  global_occupied_station['B的group'] == 'AMR-A'  ← 仍被佔用!
  結果:
    - 如果 AMR-B 路徑也包含 B: 在 B 點被阻擋 ❌
    - 如果 AMR-B 路徑只到 A: 可能可以進入 A ⚠️
```

---

## ⚠️ 保護機制的限制

### 限制 1: 路權提前釋放

#### clean_path 方法會動態釋放已通過的節點

**程式碼位置**: vehicleRoutePlanner.py 第 1105-1178 行

```python
def clean_path(self, station=''):
    # 當 AMR 通過某個點時,會釋放該點的路權

    if index >= 0:
        for i in range(index + (index == (len(self.occupied_route) - 1))):
            route = self.occupied_route[i]
            # ...
            for group in group_list:
                # 釋放路權!
                global_variables.global_occupied_station[group] = ''
                self.logger.debug('[{}] Release: {}'.format(self.id, group))
```

#### 問題場景

```
時間 T1: AMR-A 在 G 點
====================================================
occupied_route (AMR-A): ['G', 'K', '終點']
路權: G✓  K✓  終點✓


時間 T2: AMR-A 離開 G,前往 K (中間位置)
====================================================
clean_path 被觸發,檢測到 AMR-A 已通過 G

執行:
  global_occupied_station['G的group'] = ''  ← G 的路權被釋放!

occupied_route (AMR-A): ['K', '終點']  ← G 被移除
路權: G✗  K✓  終點✓

問題: 雖然 AMR-A 還在 G-K 線段上,但 G 的路權已經釋放!
```

---

### 限制 2: fromToOnly 模式下的節點跳過

#### 問題: G 和 K 之間可能有中間節點

```
實際路徑布局:
G → 節點1 → 節點2 → 節點3 → K

fromToOnly 模式下發路徑:
路徑: [G, K]  ← 節點1,2,3 被跳過
指令: [G, K]

佔用路權:
  global_occupied_station['G的group'] = 'AMR-A'
  global_occupied_station['K的group'] = 'AMR-A'

  但是節點1,2,3 沒有被佔用! ❌
```

#### 風險

```
AMR-A: G ─→ [中間位置] ─→ K
             ↑
           節點2 附近

AMR-B 路徑: [其他點, 節點2, ...]

路權檢查:
  global_occupied_station['節點2的group'] == ''  ← 沒有被佔用!

結果: AMR-B 可能可以進入節點2 ⚠️
可能導致: 兩台 AMR 在同一線段上!
```

---

## 🛡️ 現有的保護措施

### 保護措施 1: group 群組共享

#### pose_table.txt 設定策略

```json
"G": {
    "group": "segment_A|G|節點1"  ← 共享群組
},
"節點1": {
    "group": "segment_A|節點1|節點2"  ← 共享群組
},
"節點2": {
    "group": "segment_A|節點2|節點3"  ← 共享群組
},
"K": {
    "group": "segment_A|K"  ← 共享群組
}
```

**效果**:
- 當 AMR-A 佔用 G 時,`segment_A` 也被佔用
- 其他想要通過 `segment_A` 的 AMR 會被阻擋

---

### 保護措施 2: release_right_base_on_location

#### 基於位置的路權釋放控制

**程式碼位置**: vehicleRoutePlanner.py 第 1180-1232 行

```python
if len(self.occupied_route) > 1 and self.release_right_base_on_location:
    # 使用角度和距離計算,決定是否可以釋放路權

    # 距離檢查
    distance2 = ((p_now[0] - p_route0[0])**2 + (p_now[1] - p_route0[1])**2)

    if distance2 < global_variables.release_right_length**2:
        check = False  # 距離不夠,不釋放!

    # 角度檢查
    angle = abs(p_angle(p_route0, p_now) - p_angle(p_route1, p_now))
    # ...
    if angle > 15:
        check = False  # 偏離太多,不釋放!
```

**保護效果**:
- AMR 必須離開 G 點至少 **2000mm** (2米)
- 且朝向 K 點,沒有偏離
- 才會釋放 G 的路權

---

### 保護措施 3: fromToOnly 額外檢查

**程式碼位置**: vehicleRoutePlanner.py 第 1192-1198 行

```python
if self.adapter.fromToOnly and self.adapter.last_point in self.occupied_route:
    last_pose = PoseTable.mapping[self.adapter.last_point]
    p_last = [last_pose['x'], last_pose['y'], last_pose['z'], last_pose['w']]
    distance_last = ((p_now[0] - p_last[0])**2 + (p_now[1] - p_last[1])**2)

    if distance_last < (global_variables.release_right_length)**2:
        fromToOnly_check_pass = False  # 距離上一個點太近,不釋放!
```

**保護效果**:
- fromToOnly 模式下,AMR 必須離開上一個點 **2000mm**
- 才允許釋放路權

---

## 📋 完整保護流程分析

### 場景: AMR-A 從 G 移動到 K

```
階段 1: 路權取得
====================================================
AMR-A 請求路徑: [G, K, 終點]
指令: [G, K, G]

系統執行:
  global_occupied_station['G的group'] = 'AMR-A'
  global_occupied_station['K的group'] = 'AMR-A'
  global_occupied_station['終點的group'] = 'AMR-A'

  occupied_route = ['G', 'K', '終點']

保護狀態: ✅ 完整保護


階段 2: AMR-A 開始移動 (離開 G)
====================================================
AMR-A 位置: G → [100mm from G] → K

clean_path 檢查:
  當前位置距離 G: 100mm < 2000mm
  fromToOnly_check_pass = False

結果: G 的路權暫時不釋放

保護狀態: ✅ 仍然保護


階段 3: AMR-A 繼續移動 (距離 G 超過 2000mm)
====================================================
AMR-A 位置: G → [2100mm from G] → K

clean_path 檢查:
  當前位置距離 G: 2100mm > 2000mm ✓
  當前位置距離 last_point(G): 2100mm > 2000mm ✓
  角度檢查: 朝向 K,偏離 < 15° ✓

結果: G 的路權被釋放!
  global_occupied_station['G的group'] = ''
  occupied_route = ['K', '終點']

保護狀態: ⚠️ G-K 線段的前 2 米失去保護!


階段 4: AMR-B 嘗試進入
====================================================
AMR-B 請求路徑: [其他點, G, ...]

路權檢查 G:
  global_occupied_station['G的group'] == ''  ← 已釋放

結果:
  - 如果 G 和 K 共享群組: AMR-B 被阻擋 ✅
  - 如果 G 和 K 不共享群組: AMR-B 可能進入 ⚠️
```

---

## 🎯 結論與建議

### ✅ 現有保護機制的效果

1. **基本保護**: ✅ 有效
   - AMR 取得路徑時,會佔用所有節點的路權
   - 其他 AMR 無法取得已被佔用的節點

2. **距離保護**: ✅ 有效
   - AMR 必須離開節點至少 2000mm 才會釋放路權
   - fromToOnly 模式有額外的距離檢查

3. **角度保護**: ✅ 有效
   - AMR 必須朝向下一個節點,偏離 < 15°
   - 避免 AMR 偏離路徑後就釋放路權

---

### ⚠️ 潛在風險

1. **中間節點未被佔用**
   - fromToOnly 模式跳過中間節點
   - 這些節點的路權未被佔用
   - **風險**: 其他 AMR 可能進入中間節點

2. **路權提前釋放**
   - AMR 離開節點 2 米後就釋放路權
   - **風險**: 線段的前段失去保護

3. **group 設定不當**
   - 如果節點沒有正確設定共享群組
   - **風險**: 保護機制失效

---

### 💡 改善建議

#### 建議 1: 正確設定 group 共享

**確保同一線段的所有節點共享群組**:

```json
{
    "G": {
        "group": "segment_GK|G"
    },
    "中間節點1": {
        "group": "segment_GK|中間節點1"
    },
    "中間節點2": {
        "group": "segment_GK|中間節點2"
    },
    "K": {
        "group": "segment_GK|K"
    }
}
```

**效果**:
- AMR-A 佔用 G 時,`segment_GK` 被佔用
- 即使中間節點未在 fromToOnly 路徑中,仍然受保護

---

#### 建議 2: 調整釋放距離

**增加 `release_right_length` 參數**:

```python
# global_variables.py
release_right_length = 3000  # 從 2000 增加到 3000mm
```

**效果**:
- AMR 必須離開節點 3 米才釋放路權
- 增加保護範圍

---

#### 建議 3: 使用線段鎖定

**概念**: 為整個線段建立專屬的路權群組

```json
{
    "線段_G_to_K": {
        "nodes": ["G", "中間節點1", "中間節點2", "K"],
        "locked_by": "AMR-A"
    }
}
```

**程式修改**:
```python
# 取得路徑時,鎖定整個線段
segment_lock['線段_G_to_K'] = 'AMR-A'

# 其他 AMR 檢查
if segment_lock['線段_G_to_K'] != '':
    # 線段被佔用,等待
    pass
```

---

## 📊 測試驗證建議

### 測試場景 1: 兩台 AMR 同時請求同一線段

```
AMR-A 路徑: [G, K]
AMR-B 路徑: [其他點, G, K]

預期結果:
- 先到的 AMR 取得路權
- 後到的 AMR 被阻擋
```

### 測試場景 2: AMR-A 在線段中間時,AMR-B 嘗試進入

```
AMR-A: G ──→ [中間位置] ──→ K
AMR-B 請求路徑經過 G 或 K

預期結果:
- 如果有正確的 group 設定: AMR-B 被阻擋 ✅
- 如果沒有 group 設定: AMR-B 可能進入 ⚠️
```

### 測試場景 3: AMR-A 離開 G 點 2 米後

```
AMR-A: [2100mm from G] ──→ K

AMR-B 請求路徑經過 G

預期結果:
- G 的路權被釋放
- AMR-B 可以取得 G 的路權
- 但 K 仍被 AMR-A 佔用,AMR-B 會在某個時間點被阻擋
```

---

## 🔍 日誌檢查方法

### 查看路權佔用狀態

```python
# 在 logger.debug 中查看
self.logger.debug('occupied_route: {}'.format(self.occupied_route))
self.logger.debug('global_occupied_station: {}'.format(
    global_variables.global_occupied_station
))
```

### 查看阻擋資訊

```bash
# 在日誌中搜尋
grep "Blocked at" log/vehicle_AMR-*.log
```

### 查看路權釋放

```bash
# 在日誌中搜尋
grep "Release:" log/vehicle_AMR-*.log
```

---

## 📝 總結

### 問題答案

**Q: 當 AMR-A 在 G 和 K 中間時,其他 AMR 可以進入這個線段嗎?**

**A: 取決於設定**

| 情況 | 可以進入? | 說明 |
|------|----------|------|
| **G 和 K 有共享 group** | ❌ 不可以 | group 被 AMR-A 佔用,其他 AMR 被阻擋 |
| **G 和 K 無共享 group,且 AMR-A 離 G < 2米** | ❌ 不可以 | G 的路權未釋放 |
| **G 和 K 無共享 group,且 AMR-A 離 G > 2米** | ⚠️ 可能可以 | G 的路權已釋放,K 仍被佔用 |

### 最佳實踐

✅ **強烈建議**: 為同一線段的所有節點設定共享 group
✅ **建議**: 適當調整 `release_right_length` 參數
✅ **建議**: 定期檢查和測試路權保護機制

---

## 📚 相關文檔

- `fromToOnly功能說明.md` - fromToOnly 模式詳細說明
- `路口節點(Junction)說明.md` - 路口節點設定
- `路權釋放角度計算邏輯說明.md` - 路權釋放機制

---

**文檔建立日期**: 2025-11-14
**最後更新**: 2025-11-14
**維護者**: Development Team
**版本**: 1.0
