# vehicleRoutePlanner.py FromToOnly 模式技術說明

## 概述

本文件詳細說明當 FromToOnly 功能打勾（啟用）後，`algorithm/vehicleRoutePlanner.py` 中的路徑規劃器如何改變其行為，以及相關的技術實現細節。

## 系統架構概覽

```
UI_Mgmt (地圖設定) 
    ↓ Socket 傳輸
controller.py (@sio.on('config'))
    ↓ 地圖資訊轉換 (generate_routes)
    ↓ 生成 pose_table.txt, dijkstra_map.txt
vehicleRoutePlanner.py
    ↓ FromToOnly 模式路徑處理
實際車輛路徑執行
```

## FromToOnly 功能位置與觸發條件

### 程式碼位置
- 檔案：`algorithm/vehicleRoutePlanner.py`
- 主要邏輯：第 600-629 行的路徑重組處理
- 函數：`get_right` 方法內的路徑規劃邏輯

### 觸發條件
```python
if self.adapter.fromToOnly:
    # FromToOnly 模式的特殊路徑處理邏輯
```

此條件由車輛的配置設定控制：
- 配置檔案：`param/VehicleSettings.txt`
- 設定路徑：`Route.fromToOnly = "yes"`

## 技術實現分析

### 1. 核心演算法流程

#### 第一階段：初始化與條件檢查
```python
if self.adapter.fromToOnly:
    is_last_junction = False  # 標記上一個節點是否為路口
    if len(self.current_route[0]) > 1:
```

#### 第二階段：路徑節點逐一分析
```python
for idx, point in enumerate(self.current_route[0][1:-1]):
    # 跳過起點和終點，只處理中間節點
```

#### 第三階段：路口節點特殊處理
```python
if PoseTable.mapping[point]['junction']:
    if not is_last_junction:
        # 記錄第一個路口節點
        junction_routes.append(point)
        junction_go_list.append(self.current_go_list[0][idx+1])
    # 檢查特殊屬性節點
    elif PoseTable.mapping[point]['go']:
        junction_routes.append(point)
        junction_go_list.append('G')
    elif point in global_variables.global_guidance_nodes:
        junction_routes.append(point)
        junction_go_list.append('A')
    is_last_junction = True
```

### 2. 連續路口處理邏輯

FromToOnly 模式的核心特色是**連續路口去重**：

```python
原始路徑: A → J1 → J2 → J3 → B → C
處理後路徑: A → J1 → B → C
```

#### 處理規則：
1. **第一個路口節點**：必須保留
2. **連續路口節點**：只保留第一個，後續跳過
3. **特殊屬性路口**：即使連續也要保留
4. **路口後節點**：第一個非路口節點強制保留

### 3. 特殊節點識別與處理

#### 3.1 停靠節點 (Go Point)
```python
elif PoseTable.mapping[point]['go']:
    junction_routes.append(point)
    junction_go_list.append('G')
```
- **條件**：`PoseTable.mapping[point]['go'] == True`
- **行為**：強制加入路徑，使用 'G' 指令

#### 3.2 導引節點 (Guidance Point)
```python
elif point in global_variables.global_guidance_nodes:
    junction_routes.append(point)
    junction_go_list.append('A')
```
- **條件**：節點在全域導引節點清單中
- **行為**：強制加入路徑，使用 'A' 指令

#### 3.3 路口後節點處理
```python
elif is_last_junction:
    is_last_junction = False
    junction_routes.append(point)
    junction_go_list.append('G')
```
- **目的**：確保車輛正確離開路口區域
- **行為**：路口後第一個非路口節點必須保留

### 4. 路徑重組機制

#### 4.1 最終路徑構建
```python
self.current_route[0] = [self.current_route[0][0]] + junction_routes + [self.current_route[0][-1]]
self.current_go_list[0] = [self.current_go_list[0][0]] + junction_go_list + [self.current_go_list[0][-1]]
```

構建規則：
- **起點**：保持原始起點
- **中間節點**：使用篩選後的 junction_routes
- **終點**：保持原始終點

#### 4.2 日誌輸出
```python
self.logger.info('{} {} {} {} {}'.format('[{}] '.format(self.id), 
    'new route:', self.current_route[0], 
    'new go:', self.current_go_list[0]))
```

## 行駛指令系統

### 指令類型與含義
| 指令 | 英文全稱 | 中文含義 | 使用時機 |
|------|----------|----------|----------|
| 'G' | Go | 一般行駛 | 大部分節點 |
| 'K' | Keep | 保持行駛 | 起始節點 |
| 'C' | Continue | 繼續行駛 | 路徑接續 |
| 'A' | Anchor/Guidance | 導引模式 | 導引節點 |
| 'W' | Wait | 等待 | 特殊情況 |

### FromToOnly 模式下的指令選擇
- **路口節點**：使用原始路徑的對應指令
- **停靠節點**：強制使用 'G'
- **導引節點**：強制使用 'A'
- **路口後節點**：強制使用 'G'

## 與現有系統的整合

### 1. 地圖資訊來源
FromToOnly 功能依賴於以下地圖資訊：
- **PoseTable.mapping**：節點屬性表
  - `junction`：是否為路口節點
  - `go`：是否為停靠節點
  - `Guidance`：是否有導引屬性
- **global_variables.global_guidance_nodes**：全域導引節點清單

### 2. 配置資訊傳遞鏈
```
VehicleSettings.txt
    ↓
controller.py 配置載入
    ↓
vehicles/vehicle.py 初始化
    ↓
self.adapter.fromToOnly 設定
    ↓
vehicleRoutePlanner.py 使用
```

### 3. 與路徑規劃演算法的關係
- **路徑計算**：仍使用原始的 A* 或 Dijkstra 演算法
- **路徑優化**：在計算結果上進行 FromToOnly 處理
- **通行權管理**：優化後的路徑用於通行權取得

## 實際使用案例分析

### 案例 1: 基本連續路口場景
```
輸入路徑: Start → J1 → J2 → J3 → End
FromToOnly 處理後: Start → J1 → End

說明:
- J1: 第一個路口，保留
- J2, J3: 連續路口，被跳過
- End: 終點，保留
```

### 案例 2: 含特殊屬性節點
```
輸入路徑: Start → J1 → J2(go=true) → J3 → Normal → End
FromToOnly 處理後: Start → J1 → J2 → Normal → End

說明:
- J1: 第一個路口，保留
- J2: 連續路口但有 go 屬性，保留
- J3: 連續路口，被跳過
- Normal: 路口後第一個非路口節點，保留
```

### 案例 3: 複雜混合場景
```
輸入路徑: Start → J1 → J2 → N1 → N2(go=true) → J3 → J4 → End
FromToOnly 處理後: Start → J1 → N1 → N2 → J3 → End

處理邏輯:
1. J1: 第一個路口，保留 (is_last_junction = True)
2. J2: 連續路口，跳過 (is_last_junction = True)
3. N1: 路口後第一個非路口節點，保留 (is_last_junction = False)
4. N2: 有 go 屬性，保留
5. J3: 前面是非路口，作為新的第一個路口保留 (is_last_junction = True)
6. J4: 連續路口，跳過
7. End: 終點，保留
```

## 除錯與診斷

### 1. 日誌資訊
關鍵日誌位於 vehicleRoutePlanner.py:629 行：
```python
self.logger.info('{} {} {} {} {}'.format('[{}] '.format(self.id), 
    'new route:', self.current_route[0], 
    'new go:', self.current_go_list[0]))
```

### 2. 常見問題診斷
| 問題現象 | 可能原因 | 檢查方法 |
|----------|----------|----------|
| 車輛跳過重要路口 | 路口未設定 junction 屬性 | 檢查 pose_table.txt |
| 車輛在路口停留過久 | 連續路口都被保留 | 檢查節點的 go/Guidance 屬性設定 |
| 路徑與預期不符 | FromToOnly 邏輯錯誤 | 查看處理後的路徑日誌 |

### 3. 效能影響分析
- **計算複雜度**：O(n)，n 為原始路徑長度
- **記憶體使用**：創建臨時的 junction_routes 和 junction_go_list
- **執行效率**：對短路徑影響微小，長路徑可顯著減少節點數

## 技術限制與注意事項

### 1. 系統限制
- 必須在車輛初始化時設定，運行時無法動態切換
- 所有車輛應使用相同的 FromToOnly 設定
- 依賴正確的地圖節點屬性設定

### 2. 配置注意事項
- 路口節點必須正確標記 `junction: 1`
- 重要停靠點應設定 `go: 1` 屬性
- 導引節點需加入 global_guidance_nodes 清單

### 3. 相容性考量
- 與舊版地圖格式相容
- 不影響非 FromToOnly 模式的路徑規劃
- 支援多車輛混合模式運行

## 最佳實踐建議

### 1. 建議啟用情境
- 路網包含大量連續路口
- 多車輛高密度運行環境
- 需要精確控制車輛路徑的場景
- 安全性要求高於效率的應用

### 2. 地圖設計建議
- 合理規劃路口節點位置
- 適當設定停靠點和導引點
- 避免過度複雜的連續路口設計
- 定期檢查和更新節點屬性

### 3. 系統配置建議
- 統一車輛 FromToOnly 設定
- 建立完整的測試路徑
- 監控路徑處理日誌
- 定期評估和優化路網設計

## 相關文檔參考

- [`docs/fromToOnly功能說明.md`](./fromToOnly功能說明.md) - 功能概述和使用方法
- [`docs/連續路口節點處理邏輯說明.md`](./連續路口節點處理邏輯說明.md) - 連續路口處理細節
- `param/VehicleSettings.txt` - 配置檔案範例
- `algorithm/vehicleRoutePlanner.py:600-629` - 核心實現程式碼

## 版本資訊

- **文件版本**：v1.0
- **對應系統版本**：TSC 8.31.12_FT
- **最後更新**：2025-01-27
- **撰寫目的**：提供 FromToOnly 功能的深度技術說明

---

**注意**：本文件專注於技術實現細節，如需功能使用指引，請參考 `fromToOnly功能說明.md`。