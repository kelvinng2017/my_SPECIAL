# fromToOnly 功能說明

## 功能概述

`fromToOnly` 是車輛路徑規劃器（vehicleRoutePlanner.py）中的一個重要功能開關，主要控制車輛在行駛過程中如何處理路徑中的節點，特別是路口（junction）節點的通行權取得。

### 🎯 核心功能：雷達自由行走

**fromToOnly 的主要功能是讓 AMR 在一段路的兩個點之間靠雷達進行自由行走**:

- **'K' (Keep going) 指令**: 在 fromToOnly 模式下，路口節點會被標記為 'K' 指令（第 612 行）
- **自由導航**: AMR 只需知道起點和終點，中間路徑由 AMR 的雷達系統自主導航
- **減少路權管理負擔**: 不需要為每個中間點都取得路權，只需要關鍵節點的路權
- **適用於新型 AMR**: 特別為具備高級雷達導航能力的新型 AMR 設計

## 功能開啟時的行為（fromToOnly = "yes"）

當 `fromToOnly` 功能開啟時，系統會對原始路徑進行特殊處理，**只下發關鍵節點給 AMR**：

### 📋 路徑處理流程示例

#### 原始規劃路徑（fromToOnly = "no"）:
```
起點(A) → 點1 → 點2(路口) → 點3 → 點4 → 點5(路口) → 點6 → 終點(B)

下發給 AMR 的路徑:
路徑: [A, 點1, 點2, 點3, 點4, 點5, 點6, B]
指令: [G,  G,   G,   G,   G,   G,   G,  G]
說明: AMR 必須依序經過每一個點
```

#### fromToOnly 處理後（fromToOnly = "yes"）:
```
起點(A) → [跳過點1] → 點2(路口) → [跳過點3,4] → 點5(路口) → [跳過點6] → 終點(B)

下發給 AMR 的路徑:
路徑: [A,    點2(路口),    點5(路口),    B]
指令: [G,       K,            K,         G]
說明:
- A → 點2: AMR 使用雷達自由導航
- 點2 → 點5: AMR 使用雷達自由導航
- 點5 → B: AMR 使用雷達自由導航
- 中間的點1, 點3, 點4, 點6 全部被跳過！
```

**關鍵差異**:
- ❌ **fromToOnly = "no"**: 下發 8 個點，AMR 必須嚴格遵循
- ✅ **fromToOnly = "yes"**: 只下發 4 個點（起點 + 2個路口 + 終點），AMR 自由導航

### 1. 路口節點處理與雷達自由行走
- 系統會將路徑中的所有路口（junction）節點明確加入到實際執行的路徑中
- **路口節點標記為 'K' (Keep going) 指令**，允許 AMR 使用雷達自由導航
- 車輛取得路口節點的通行權後，在兩個路口節點之間可以**自由行走**
- **關鍵特性**:
  - 起點到路口：AMR 自主導航
  - 路口到路口：AMR 自主導航
  - 路口到終點：AMR 自主導航
  - 只需在關鍵路口取得路權，中間路徑完全由雷達控制

### 2. 特殊節點處理
除了路口節點外，以下類型的節點也會被特別處理：
- **停靠節點（go point）**：設定了 `go` 屬性的節點
- **導引節點（guidance point）**：設定了 `Guidance` 屬性的節點

### 3. 路徑重組邏輯與雷達自由導航

程式碼實現位於 `algorithm/vehicleRoutePlanner.py` 的第 605-632 行：

```python
if self.adapter.fromToOnly:
    is_last_junction = False
    if len(self.current_route[0]) > 1:
        for idx, point in enumerate(self.current_route[0][1:-1]):
            if PoseTable.mapping[point]['junction']:
                if not is_last_junction:
                    # First junction node: use 'K' for radar free navigation
                    junction_routes.append(point)
                    junction_go_list.append('K')  # Line 612: Enable radar navigation
                elif PoseTable.mapping[point]['go']:
                    # Go point: precise positioning required
                    junction_routes.append(point)
                    junction_go_list.append('G')
                elif point in global_variables.global_guidance_nodes:
                    # Guidance point: precise positioning required
                    junction_routes.append(point)
                    junction_go_list.append('A')
                is_last_junction = True
            elif PoseTable.mapping[point]['go']:
                # Go point after junction: reset junction flag
                is_last_junction = False
                junction_routes.append(point)
                junction_go_list.append('G')
            elif is_last_junction or point in global_variables.global_guidance_nodes:
                # First point after junction or guidance point
                is_last_junction = False
                junction_routes.append(point)
                junction_go_list.append('A')  # Use Anchor/Guidance mode
            else:
                # Other points: skip (enable radar free navigation between key points)
                pass
```

**關鍵邏輯說明**:
- **第 612 行**: 路口節點標記為 'K'，啟用 AMR 雷達自由導航
- **'K' 指令的作用**: AMR 從當前位置使用雷達自主導航到下一個路口
- **路徑簡化**: 中間的非關鍵點被跳過（else: pass），AMR 自主規劃路徑
- **關鍵點保留**: 只保留路口、停靠點、導引點等需要精確控制的節點

### 4. 實際路徑下發範例

#### 範例 1: 簡單路徑（無特殊節點）

**原始規劃路徑**:
```
A → B → C → D → E → F
所有點都是普通路徑點
```

**fromToOnly = "no" 下發給 AMR**:
```
路徑: [A, B, C, D, E, F]
指令: [G, G, G, G, G, G]
```

**fromToOnly = "yes" 下發給 AMR**:
```
路徑: [A, F]          ← 只剩起點和終點！
指令: [G, G]
AMR 自己用雷達從 A 導航到 F
```

---

#### 範例 2: 包含路口節點

**原始規劃路徑**:
```
A → B → C(路口) → D → E(路口) → F → G
```

**fromToOnly = "no" 下發給 AMR**:
```
路徑: [A, B, C, D, E, F, G]
指令: [G, G, G, G, G, G, G]
```

**fromToOnly = "yes" 下發給 AMR**:
```
路徑: [A, C(路口), E(路口), G]    ← 保留路口節點
指令: [G,    K,        K,     G]
      ↓     ↓         ↓      ↓
    精確  雷達導航  雷達導航  精確
    定位  到C      到E      定位

執行過程:
1. AMR 精確定位到 A
2. AMR 使用雷達自由導航到 C（系統會取得 C 的路權）
3. AMR 使用雷達自由導航到 E（系統會取得 E 的路權）
4. AMR 使用雷達自由導航到 G 並精確定位
```

---

#### 範例 3: 包含停靠點（go point）

**原始規劃路徑**:
```
A → B(路口) → C → D(停靠點) → E(路口) → F
```

**fromToOnly = "yes" 下發給 AMR**:
```
路徑: [A, B(路口), D(停靠點), E(路口), F]
指令: [G,    K,        G,         K,     G]
      ↓     ↓         ↓          ↓      ↓
    精確  雷達導航   精確停靠   雷達導航  精確
    定位  到B       到D        到E      定位

說明:
- 停靠點(D)使用 'G' 指令，必須精確到達
- 路口(B,E)使用 'K' 指令，可雷達導航
```

---

#### 範例 4: 包含導引點（Guidance node）

**原始規劃路徑**:
```
A → B(路口) → C(導引點) → D → E(路口) → F
```

**fromToOnly = "yes" 下發給 AMR**:
```
路徑: [A, B(路口), C(導引點), E(路口), F]
指令: [G,    K,        A,         K,     G]
      ↓     ↓         ↓          ↓      ↓
    精確  雷達導航   導引模式   雷達導航  精確
    定位  到B       精確定位   到E      定位

說明:
- 導引點(C)使用 'A' 指令，需要精確導引定位
- 通常用於需要精確方向調整的位置
```

---

#### 範例 5: 連續路口的處理

**原始規劃路徑**:
```
A → B(路口) → C(路口) → D(路口) → E → F
```

**fromToOnly = "yes" 下發給 AMR**:
```
路徑: [A, B(路口), D(導引點), F]
指令: [G,    K,        A,       G]
                      ↑
                   第610行邏輯:
                   連續路口只保留第一個(B)
                   第一個非路口點(D)標記為'A'

說明:
- 連續路口 B,C,D 只保留第一個 B（第610行）
- D 是路口後第一個可能的非路口點，標記為 'A'（第624-627行）
```

## 功能關閉時的行為（fromToOnly = "no"）

當 `fromToOnly` 功能關閉時：
- 系統使用原始的路徑規劃結果
- 不會特別處理路口節點
- 車輛可能會跳過某些中間節點，直接從起點到終點
- 適用於路徑較簡單、交通衝突較少的場景

## 配置方式

`fromToOnly` 功能可在 `param/VehicleSettings.txt` 中進行配置：

```json
{
    "Route": {
        "autoRerouting": "no",
        "fromToOnly": "yes",  // "yes" 開啟，"no" 關閉
        "warningBlockTime": 180
    }
}
```

配置會在車輛初始化時讀取：
- `vehicles/vehicle.py` 第 186 行
- `vehicles/transporter.py` 第 186 行

```python
self.adapter.fromToOnly = setting.get('Route', {}).get('fromToOnly', 'no') == 'yes'
```

## 使用場景建議

### 建議開啟 fromToOnly 的場景：
1. **新型 AMR 配備先進雷達系統**：
   - AMR 具備高級雷達導航能力
   - 可以自主避障和路徑規劃
   - 根據 readme.txt，此功能特別為新型 AMR 設計
2. **複雜路口環境**：
   - 當系統中有多個車輛需要通過相同的路口時
   - 需要精確的路口通行權管理
3. **高密度交通**：
   - 車輛密度較高，容易發生路徑衝突時
   - 利用雷達自主導航可提高靈活性
4. **動態環境**：
   - 環境中可能有臨時障礙物
   - AMR 雷達可以自主繞過障礙物
   - 減少因路徑阻塞而需要重新規劃的情況

### 建議關閉 fromToOnly 的場景：
1. **舊型 AMR 或雷達功能有限**：
   - AMR 雷達導航能力不足
   - 需要精確遵循預定路徑點
2. **簡單路徑**：
   - 點對點直線行駛，沒有複雜路口
   - 路徑固定且不需要自主導航
3. **低密度交通**：
   - 車輛數量少，衝突機率低
   - 不需要複雜的路權管理
4. **精確度要求極高**：
   - 需要 AMR 嚴格遵循每個路徑點
   - 不允許 AMR 自主偏離規劃路線

## 實際影響

開啟 `fromToOnly` 後，車輛的行為特性：

### 正面影響：
1. **雷達自由導航**：
   - AMR 可以靈活選擇路徑，不受固定路徑點限制
   - 自主避障能力提升，減少因障礙物造成的停滯
   - 適應動態環境變化的能力增強
2. **路權管理優化**：
   - 只需管理關鍵路口的路權，減少路權鎖定數量
   - 降低路權衝突和死鎖的風險
   - 提高多車輛環境下的通行效率
3. **系統靈活性**：
   - AMR 可以根據實際情況調整行駛路徑
   - 減少因小範圍障礙物需要重新規劃整條路徑的情況

### 注意事項：
1. **AMR 能力需求**：
   - 需要 AMR 具備可靠的雷達系統
   - 雷達導航算法必須成熟穩定
2. **路徑可預測性**：
   - AMR 實際路徑可能與規劃路徑有偏差
   - 需要在監控系統中考慮這種偏差
3. **特殊區域處理**：
   - 在需要精確定位的區域（如停靠站）仍使用 'G' 指令
   - 導引節點使用 'A' 指令確保精確定位

## 版本歷史

根據 readme.txt 記錄：
- 8.23.15：首次加入 fromToOnly 功能
- 8.24.8：為新型 AMR 加入 fromToOnly 功能
- 8.25.6：在 fromToOnly 模式下將路口加入路徑，使車輛需要取得路口通行權才能通過

## 技術細節

### 行駛指令對應：
- **'K'：保持行駛（Keep going）** - **fromToOnly 核心指令**
  - 在 fromToOnly 模式下，路口節點使用 'K' 指令（第 612 行）
  - 表示 AMR 可以使用雷達自由導航到下一個節點
  - 不需要精確遵循預定路徑點，AMR 自主避障
  - 適合新型 AMR 的雷達導航系統
- 'G'：一般行駛（Go）
  - 停靠節點（go point）使用 'G' 指令
  - 需要精確到達指定位置
  - 通常用於起點、終點、停靠站等關鍵位置
- 'C'：繼續行駛（Continue）
  - 從 'K' 指令轉換而來，維持連續行駛
- 'A'：導引模式（Anchor/Guidance）
  - 導引節點使用，需要精確定位
- 'W'：等待（Wait）
  - 需要等待特定條件才能繼續

### 路口判斷邏輯：
- 連續的路口節點只會記錄第一個（第 610 行）
- **第一個路口節點標記為 'K'**，啟用雷達自由行走
- 路口後的第一個非路口節點會被標記為 'A' (Guidance) 或 'G' 指令（第 624-627 行）
- 確保車輛在通過路口後能正確恢復行駛或精確定位

### 雷達自由行走的實現：
```
起點 ─── [K] ──→ 路口1 ─── [K] ──→ 路口2 ─── [K] ──→ 終點
 [G]              [K]               [K]               [G]

說明：
- [G]: 精確定位，需要到達指定座標
- [K]: 雷達自由導航，AMR 自主路徑規劃
- 路口節點：只需取得通行權，不需要精確停靠
- 起點/終點：必須精確到達
```

## 注意事項

1. 更改 `fromToOnly` 設定後需要重啟系統才能生效
2. 所有車輛應該使用相同的 `fromToOnly` 設定，避免行為不一致
3. 開啟此功能可能會增加系統的計算負擔，特別是在路徑複雜的情況下
4. **AMR 雷達系統的可靠性至關重要**，在啟用 fromToOnly 前應充分測試 AMR 的自主導航能力
5. 監控系統需要適應 AMR 可能的路徑偏差，不應僅依賴規劃路徑進行監控

---

## 📝 總結

### fromToOnly 的設計理念

**fromToOnly 功能的本質是"From-To-Only"（僅起終點）的路徑規劃模式**：

```
傳統模式 (fromToOnly = "no"):
規劃: 起點 → 點1 → 點2 → 點3 → 點4 → 終點
下發: [起點, 點1, 點2, 點3, 點4, 終點]  ← 6個點
指令: [G,    G,   G,   G,   G,   G]     ← 全部精確定位
說明: 每個點都需要精確到達，每個點都需要取得路權

fromToOnly 模式 (fromToOnly = "yes"):
規劃: 起點 → 點1 → 路口1 → 點3 → 路口2 → 點4 → 終點
            (跳過)        (跳過)        (跳過)
下發: [起點, 路口1, 路口2, 終點]        ← 只有4個點！
指令: [G,    K,     K,     G]           ← K=雷達自由導航
      ↓     ↓      ↓      ↓
    精確  雷達   雷達   精確
          自由   自由
          導航   導航

執行:
  起點 ─────[AMR雷達自主導航]────→ 路口1
              (系統取得路口1路權)
       ─────[AMR雷達自主導航]────→ 路口2
              (系統取得路口2路權)
       ─────[AMR雷達自主導航]────→ 終點

優勢:
✓ 只需要管理關鍵節點的路權
✓ AMR 可以自主避障
✓ 路徑更靈活
✓ 減少路權衝突
```

### 核心價值

1. **充分利用新型 AMR 的雷達導航能力**
2. **減少系統路權管理的複雜度**
3. **提高 AMR 在動態環境中的適應能力**
4. **在保證安全的前提下提升系統靈活性**

### 適用對象

✅ **強烈建議使用**：新型 AMR + 高級雷達系統 + 動態環境
⚠️ **謹慎使用**：舊型 AMR + 基礎雷達系統
❌ **不建議使用**：無自主導航能力的 AGV 或需要極高精確度的應用

---

**文檔建立日期**: 2025-11-14
**最後更新**: 2025-11-14
**相關文檔**:
- `路權釋放角度計算邏輯說明.md`
- `vehicleRoutePlanner_FromToOnly模式技術說明.md`
- `route_rights_release_analysis.md`