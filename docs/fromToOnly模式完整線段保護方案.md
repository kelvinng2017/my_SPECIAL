# fromToOnly 模式完整線段保護方案

## 📋 文檔資訊
- **建立日期**: 2025-11-14
- **問題場景**: A→B→C→D 完整線段保護
- **相關功能**: fromToOnly 模式、路權管理
- **版本**: 8.31.12

---

## ❓ 問題場景

### 需求描述
```
路徑: A點 → B點 → C點 → D點

AMR01 要從 A 點行駛到 D 點

需求: 避免其他 AMR 進入 A-B-C-D 這整段路徑
```

### 挑戰分析

#### 問題 1: fromToOnly 可能跳過中間節點
```
原始規劃: A → B → C → D

fromToOnly 處理:
- 如果 B, C 不是路口 → 下發路徑: [A, D]  ← B, C 被跳過!
- 如果 B 是路口      → 下發路徑: [A, B, D]
- 如果 B, C 都是路口 → 下發路徑: [A, B, C, D]

問題: 被跳過的點不會被佔用路權!
```

#### 問題 2: 路權會逐步釋放
```
時間 T1: AMR01 在 A 點
  路權: A✓ B✓ C✓ D✓ (如果 B,C 在路徑中)

時間 T2: AMR01 離開 A > 2米
  路權: A✗ B✓ C✓ D✓ ← A 的路權被釋放!

時間 T3: AMR01 離開 B > 2米
  路權: A✗ B✗ C✓ D✓ ← B 的路權也被釋放!

問題: 已經通過的路段失去保護!
```

#### 問題 3: 其他 AMR 可能進入
```
AMR01: A --[已釋放]-- B --[AMR01位置]-- C --→ D
                       ↑
AMR02 路徑: [其他點, A, B, ...]

路權檢查:
  global_occupied_station['A的group'] = '' ← 已釋放
  global_occupied_station['B的group'] = '' ← 已釋放

結果: AMR02 可能可以進入 A 或 B! ⚠️
```

---

## ✅ 解決方案

### 方案 1: 設定共享 group (★★★★★ 最推薦)

#### 實現方式

**在 `pose_table.txt` 中設定共享線段群組**:

```json
{
    "A點": {
        "junction": 0,
        "group": "segment_ABCD|A點",
        "x": 10000,
        "y": 20000,
        "w": 0
    },
    "B點": {
        "junction": 0,
        "group": "segment_ABCD|B點",
        "x": 15000,
        "y": 20000,
        "w": 0
    },
    "C點": {
        "junction": 0,
        "group": "segment_ABCD|C點",
        "x": 20000,
        "y": 20000,
        "w": 0
    },
    "D點": {
        "junction": 0,
        "group": "segment_ABCD|D點",
        "x": 25000,
        "y": 20000,
        "w": 0
    }
}
```

#### 關鍵設定
- **共享群組**: `segment_ABCD`
- **節點群組**: 每個節點還保留自己的 group
- **格式**: `"共享群組|節點群組"`

#### 保護機制

```
步驟 1: AMR01 取得路徑
====================================================
fromToOnly 下發路徑: [A, D]  (假設 B, C 被跳過)

路權佔用:
  global_occupied_station['segment_ABCD'] = 'AMR01' ✓
  global_occupied_station['A點'] = 'AMR01' ✓
  global_occupied_station['D點'] = 'AMR01' ✓

關鍵: segment_ABCD 被佔用!


步驟 2: AMR01 在 A-D 之間移動
====================================================
AMR01 位置: A --[2500mm]-- [AMR01] --→ D

路權狀態:
  global_occupied_station['segment_ABCD'] = 'AMR01' ✓ ← 仍被佔用!
  global_occupied_station['A點'] = '' (已釋放)
  global_occupied_station['D點'] = 'AMR01' ✓


步驟 3: AMR02 嘗試進入線段
====================================================
AMR02 路徑: [其他點, B點, ...]

路權檢查 B 點:
  B點的 group = "segment_ABCD|B點"

  檢查 segment_ABCD:
    global_occupied_station['segment_ABCD'] = 'AMR01' ← 被佔用!

  結果: AMR02 被阻擋! ✓
  日誌: [AMR02] Blocked at ['B點', 'segment_ABCD'] by AMR01


步驟 4: AMR02 嘗試進入 A 點
====================================================
AMR02 路徑: [其他點, A點, ...]

路權檢查 A 點:
  A點的 group = "segment_ABCD|A點"

  檢查 segment_ABCD:
    global_occupied_station['segment_ABCD'] = 'AMR01' ← 仍被佔用!

  結果: AMR02 被阻擋! ✓
  日誌: [AMR02] Blocked at ['A點', 'segment_ABCD'] by AMR01
```

#### 優點
✅ **完整保護**: 整條線段完全受保護
✅ **簡單實施**: 只需修改 pose_table.txt
✅ **不影響功能**: 不需要修改程式碼
✅ **適用所有模式**: fromToOnly 開啟或關閉都有效

#### 缺點
⚠️ **粒度較粗**: 整條線段被鎖定，可能影響通行效率

---

### 方案 2: 將關鍵點設為路口 (★★★★☆ 推薦)

#### 實現方式

**在 `pose_table.txt` 中將 B 和 C 設為路口**:

```json
{
    "A點": {
        "junction": 0,
        "group": "A點",
        "type": "stoplocation"
    },
    "B點": {
        "junction": 1,  ← 設為路口
        "group": "B點|segment_AB",
        "type": "trafficcontrolpoint"
    },
    "C點": {
        "junction": 1,  ← 設為路口
        "group": "C點|segment_BC",
        "type": "trafficcontrolpoint"
    },
    "D點": {
        "junction": 0,
        "group": "D點",
        "type": "stoplocation"
    }
}
```

#### 保護機制

```
步驟 1: fromToOnly 路徑處理
====================================================
原始規劃: A → B → C → D

fromToOnly 處理 (第 609-612 行):
  if PoseTable.mapping[point]['junction']:
      junction_routes.append(point)  ← B 和 C 被保留!

下發路徑: [A, B, C, D]  ← 所有節點都保留
指令:     [G, K, K, G]


步驟 2: 路權佔用
====================================================
global_occupied_station['A點'] = 'AMR01'
global_occupied_station['B點'] = 'AMR01'
global_occupied_station['C點'] = 'AMR01'
global_occupied_station['D點'] = 'AMR01'
global_occupied_station['segment_AB'] = 'AMR01'
global_occupied_station['segment_BC'] = 'AMR01'

occupied_route = ['A', 'B', 'C', 'D']


步驟 3: AMR01 在線段上移動
====================================================
AMR01 位置: A --→ B --→ [AMR01] --→ C --→ D

路權狀態 (假設 A, B 已釋放):
  A點: ✗ (已釋放)
  B點: ✗ (已釋放)
  C點: ✓ (仍被佔用)
  D點: ✓ (仍被佔用)
  segment_BC: ✓ (仍被佔用)


步驟 4: AMR02 嘗試進入
====================================================
AMR02 想進入 A 或 B:
  - A 點路權已釋放
  - 但如果路徑經過 C 或 D,會在 C 或 D 被阻擋

AMR02 想進入 C:
  結果: 被阻擋! ✓

AMR02 想進入 D:
  結果: 被阻擋! ✓
```

#### 優點
✅ **保留關鍵節點**: B 和 C 被保留在路徑中
✅ **精確控制**: 可以選擇哪些點設為路口
✅ **兼顧效率**: 比方案 1 更靈活

#### 缺點
⚠️ **已通過路段失去保護**: A, B 離開超過 2 米後路權被釋放
⚠️ **需要配合 group**: 建議仍然設定 segment group 增強保護

---

### 方案 3: 組合方案 - 路口 + 共享 group (★★★★★ 最佳方案)

#### 實現方式

**結合方案 1 和方案 2 的優點**:

```json
{
    "A點": {
        "junction": 0,
        "group": "segment_ABCD|segment_AB|A點",
        "type": "stoplocation"
    },
    "B點": {
        "junction": 1,
        "group": "segment_ABCD|segment_AB|segment_BC|B點",
        "type": "trafficcontrolpoint"
    },
    "C點": {
        "junction": 1,
        "group": "segment_ABCD|segment_BC|segment_CD|C點",
        "type": "trafficcontrolpoint"
    },
    "D點": {
        "junction": 0,
        "group": "segment_ABCD|segment_CD|D點",
        "type": "stoplocation"
    }
}
```

#### 群組設計邏輯

```
線段群組層級:

1. segment_ABCD (完整線段保護)
   └─ A, B, C, D 都包含此群組
      → 任何一點被佔用,整條線段都被保護

2. segment_AB, segment_BC, segment_CD (子線段保護)
   ├─ segment_AB: A, B 共享
   ├─ segment_BC: B, C 共享
   └─ segment_CD: C, D 共享
      → 相鄰節點也有額外保護

3. 節點自身群組
   └─ 每個節點保留自己的 group
```

#### 保護效果

```
AMR01 路徑: A → B → C → D
====================================================

fromToOnly 下發: [A, B, C, D]  (B, C 是路口,被保留)

路權佔用:
  segment_ABCD: AMR01 ✓ ← 完整線段鎖定
  segment_AB: AMR01 ✓
  segment_BC: AMR01 ✓
  segment_CD: AMR01 ✓
  A點, B點, C點, D點: AMR01 ✓


AMR01 移動到任何位置:
====================================================
即使 A 的路權被釋放:
  → segment_ABCD 仍被 B, C, D 佔用
  → 整條線段仍受保護 ✓

即使 A, B 的路權都被釋放:
  → segment_ABCD 仍被 C, D 佔用
  → 整條線段仍受保護 ✓


其他 AMR 嘗試進入任何一點:
====================================================
AMR02 路徑包含 A, B, C, 或 D 任何一點:
  → 檢查到 segment_ABCD 被佔用
  → 被阻擋! ✓
```

#### 優點
✅ **多層保護**: 完整線段 + 子線段 + 節點三層保護
✅ **最安全**: 幾乎不可能有漏洞
✅ **靈活度高**: 可以根據需求調整群組層級

#### 缺點
⚠️ **設定複雜**: group 字串較長
⚠️ **可能過度保護**: 在某些場景下可能限制過嚴

---

### 方案 4: 調整釋放參數 (★★☆☆☆ 輔助方案)

#### 實現方式

**修改 `global_variables.py`**:

```python
# 原始設定
release_right_length = 2000  # 2 米

# 調整為更大的值
release_right_length = 5000  # 5 米
```

#### 保護效果

```
調整前 (2000mm):
  AMR01 離開 A 點 2.1 米 → A 的路權被釋放

調整後 (5000mm):
  AMR01 離開 A 點 2.1 米 → A 的路權仍保留 ✓
  AMR01 離開 A 點 5.1 米 → A 的路權被釋放
```

#### 優點
✅ **延長保護時間**: 已通過的路段保護時間更長
✅ **簡單實施**: 只需修改一個參數

#### 缺點
⚠️ **治標不治本**: 只是延遲釋放,不能完全解決問題
⚠️ **可能影響效率**: 路權釋放變慢,其他 AMR 等待時間增加
⚠️ **需要測試**: 需要根據實際場景調整適當的值

---

## 📊 方案比較

| 方案 | 保護程度 | 實施難度 | 效率影響 | 推薦度 |
|------|---------|---------|---------|--------|
| **方案 1: 共享 group** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐☆☆ | ⭐⭐⭐⭐⭐ |
| **方案 2: 設為路口** | ⭐⭐⭐⭐☆ | ⭐⭐⭐⭐☆ | ⭐⭐⭐⭐☆ | ⭐⭐⭐⭐☆ |
| **方案 3: 組合方案** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐☆☆ | ⭐⭐⭐☆☆ | ⭐⭐⭐⭐⭐ |
| **方案 4: 調整參數** | ⭐⭐☆☆☆ | ⭐⭐⭐⭐⭐ | ⭐⭐☆☆☆ | ⭐⭐☆☆☆ |

---

## 🎯 實施建議

### 場景 1: 簡單環境,低密度交通

**推薦**: 方案 1 (共享 group)

```json
{
    "A點": {"group": "segment_ABCD|A點"},
    "B點": {"group": "segment_ABCD|B點"},
    "C點": {"group": "segment_ABCD|C點"},
    "D點": {"group": "segment_ABCD|D點"}
}
```

**理由**: 簡單有效,容易維護

---

### 場景 2: 複雜路網,高密度交通

**推薦**: 方案 3 (組合方案)

```json
{
    "A點": {
        "junction": 0,
        "group": "main_corridor|segment_ABCD|A點"
    },
    "B點": {
        "junction": 1,
        "group": "main_corridor|segment_ABCD|segment_AB|B點",
        "type": "trafficcontrolpoint"
    },
    "C點": {
        "junction": 1,
        "group": "main_corridor|segment_ABCD|segment_BC|C點",
        "type": "trafficcontrolpoint"
    },
    "D點": {
        "junction": 0,
        "group": "main_corridor|segment_ABCD|D點"
    }
}
```

**理由**: 多層保護,最安全

---

### 場景 3: 需要精確控制流量

**推薦**: 方案 2 (設為路口) + 部分 group

```json
{
    "A點": {"group": "A點"},
    "B點": {
        "junction": 1,
        "group": "junction_B|B點"
    },
    "C點": {
        "junction": 1,
        "group": "junction_C|C點"
    },
    "D點": {"group": "D點"}
}
```

**理由**: 在路口進行流量控制,平衡保護和效率

---

## 🔧 實施步驟

### 步驟 1: 分析路徑結構

```bash
# 找出需要保護的線段
# 例如: A → B → C → D

# 檢查節點屬性
grep -A 5 '"A點"' pose_table.txt
grep -A 5 '"B點"' pose_table.txt
grep -A 5 '"C點"' pose_table.txt
grep -A 5 '"D點"' pose_table.txt
```

---

### 步驟 2: 設計 group 結構

```
線段 A-B-C-D 的 group 設計:

選項 A (簡單):
  所有點: segment_ABCD

選項 B (精細):
  A: segment_ABCD|segment_AB|A點
  B: segment_ABCD|segment_AB|segment_BC|B點
  C: segment_ABCD|segment_BC|segment_CD|C點
  D: segment_ABCD|segment_CD|D點
```

---

### 步驟 3: 修改 pose_table.txt

```json
{
    "A點": {
        "PreProcessParam": "",
        "go": 0,
        "AltPointID": "",
        "group": "segment_ABCD|A點",  ← 修改這裡
        "unloadOrder": 0,
        "guidance": 0,
        "priority": 1,
        "PostProcess": "",
        "PreProcess": "",
        "type": "stoplocation",
        "enable": 1,
        "junction": 0,  ← 如果需要,改為 1
        "park": 0,
        "HoldZone": "",
        "y": 20000,
        "PostProcessParam": "",
        "route": "moveappend_route",
        "loadOrder": 0,
        "w": 0,
        "RobotRouteLock": "",
        "x": 10000,
        "z": 0
    }
}
```

**重複為 B, C, D 點進行相同修改**

---

### 步驟 4: 重啟系統

```bash
# 重啟 TSC 系統使設定生效
./start.sh restart
```

---

### 步驟 5: 測試驗證

```
測試 1: 單一 AMR
====================================================
AMR01 路徑: A → B → C → D

預期結果:
✓ AMR01 順利通過整段路徑
✓ 路權被正確佔用和釋放


測試 2: 雙 AMR 衝突
====================================================
AMR01 路徑: A → B → C → D (正在行駛)
AMR02 路徑: [其他點, B, ...]

預期結果:
✓ AMR02 被阻擋
✓ 日誌顯示: [AMR02] Blocked at ['B點', 'segment_ABCD'] by AMR01


測試 3: AMR01 在中間位置
====================================================
AMR01 位置: A --[已通過]-- B --[目前]-- C --→ D
AMR02 嘗試進入 A 或 B

預期結果:
✓ AMR02 被阻擋 (因為 segment_ABCD 仍被佔用)
```

---

## 📝 設定範例

### 範例 1: 主要通道 (4 個節點)

```json
{
    "MAIN_A": {
        "junction": 0,
        "group": "main_corridor|seg_AB|MAIN_A",
        "type": "stoplocation",
        "x": 10000,
        "y": 20000,
        "w": 0
    },
    "MAIN_B": {
        "junction": 1,
        "group": "main_corridor|seg_AB|seg_BC|MAIN_B",
        "type": "trafficcontrolpoint",
        "x": 15000,
        "y": 20000,
        "w": 0
    },
    "MAIN_C": {
        "junction": 1,
        "group": "main_corridor|seg_BC|seg_CD|MAIN_C",
        "type": "trafficcontrolpoint",
        "x": 20000,
        "y": 20000,
        "w": 0
    },
    "MAIN_D": {
        "junction": 0,
        "group": "main_corridor|seg_CD|MAIN_D",
        "type": "stoplocation",
        "x": 25000,
        "y": 20000,
        "w": 0
    }
}
```

**保護層級**:
1. `main_corridor`: 完整通道保護
2. `seg_AB`, `seg_BC`, `seg_CD`: 子線段保護
3. `MAIN_A`, `MAIN_B`, `MAIN_C`, `MAIN_D`: 節點保護

---

### 範例 2: 單向通道 (6 個節點)

```json
{
    "LANE_1": {"group": "oneway_lane|LANE_1"},
    "LANE_2": {"group": "oneway_lane|LANE_2", "junction": 1},
    "LANE_3": {"group": "oneway_lane|LANE_3"},
    "LANE_4": {"group": "oneway_lane|LANE_4", "junction": 1},
    "LANE_5": {"group": "oneway_lane|LANE_5"},
    "LANE_6": {"group": "oneway_lane|LANE_6"}
}
```

**說明**: 整條單向通道共享 `oneway_lane` 群組,確保同一時間只有一台 AMR 通行

---

## ⚠️ 常見錯誤與解決

### 錯誤 1: group 格式錯誤

```json
// ❌ 錯誤
"group": "segment_ABCD A點"  // 用空格分隔

// ✓ 正確
"group": "segment_ABCD|A點"  // 用 | 分隔
```

---

### 錯誤 2: 只設定部分節點

```json
// ❌ 錯誤 - 只有 A 和 D 有共享 group
"A點": {"group": "segment_ABCD|A點"},
"B點": {"group": "B點"},  // 缺少 segment_ABCD
"C點": {"group": "C點"},  // 缺少 segment_ABCD
"D點": {"group": "segment_ABCD|D點"}

// ✓ 正確 - 所有節點都有共享 group
"A點": {"group": "segment_ABCD|A點"},
"B點": {"group": "segment_ABCD|B點"},
"C點": {"group": "segment_ABCD|C點"},
"D點": {"group": "segment_ABCD|D點"}
```

---

### 錯誤 3: 修改後未重啟系統

```bash
# ❌ 錯誤 - 修改 pose_table.txt 後不重啟
vim pose_table.txt
# 繼續運行舊設定

# ✓ 正確 - 修改後重啟
vim pose_table.txt
./start.sh restart
```

---

## 📊 監控與日誌

### 檢查路權佔用狀態

```python
# 在程式中加入日誌
self.logger.info('occupied_route: {}'.format(self.occupied_route))
self.logger.info('global_occupied_station: {}'.format(
    {k: v for k, v in global_variables.global_occupied_station.items() if v != ''}
))
```

### 查看阻擋日誌

```bash
# 查看 AMR 被阻擋的記錄
grep "Blocked at" log/vehicle_*.log

# 範例輸出:
# [AMR02] Blocked at ['B點', 'segment_ABCD'] by AMR01
```

### 查看路權釋放

```bash
# 查看路權釋放記錄
grep "Release:" log/vehicle_*.log

# 範例輸出:
# [AMR01] Release: A點
# [AMR01] Release: segment_AB
```

---

## 🎯 最終推薦方案

### 🥇 **最佳方案**: 方案 3 (組合方案)

```json
{
    "A點": {
        "junction": 0,
        "group": "segment_ABCD|A點",
        "type": "stoplocation"
    },
    "B點": {
        "junction": 1,
        "group": "segment_ABCD|B點",
        "type": "trafficcontrolpoint"
    },
    "C點": {
        "junction": 1,
        "group": "segment_ABCD|C點",
        "type": "trafficcontrolpoint"
    },
    "D點": {
        "junction": 0,
        "group": "segment_ABCD|D點",
        "type": "stoplocation"
    }
}
```

### 為什麼選這個方案?

✅ **完整保護**: `segment_ABCD` 確保整條線段受保護
✅ **路徑保留**: `junction: 1` 確保 B, C 在 fromToOnly 模式下被保留
✅ **簡單實用**: 設定簡單,容易維護
✅ **效能平衡**: 在保護和效率之間取得平衡

### 保護效果保證

```
✓ AMR01 在 A-B-C-D 任何位置
  → segment_ABCD 被佔用
  → 其他 AMR 無法進入任何一點

✓ fromToOnly 模式下
  → 路徑 [A, B, C, D] 完整保留
  → 所有節點路權被佔用

✓ 動態保護
  → 即使 A, B 路權被釋放
  → segment_ABCD 仍被 C, D 佔用
  → 整條線段仍受保護
```

---

## 📚 相關文檔

- `fromToOnly功能說明.md` - fromToOnly 模式詳細說明
- `路口節點(Junction)說明.md` - 路口節點設定指南
- `fromToOnly模式路權保護機制分析.md` - 路權保護機制詳解

---

**文檔建立日期**: 2025-11-14
**最後更新**: 2025-11-14
**維護者**: Development Team
**版本**: 1.0
