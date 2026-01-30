# TSC_8.31.12_FT 專案文件

## 目錄
- [專案概述](#專案概述)
- [系統架構](#系統架構)
- [技術棧與依賴](#技術棧與依賴)
- [開發規範](#開發規範)
- [E88 通信機制](#e88-通信機制)
- [Alarm 處理機制](#alarm-處理機制)
- [開發指南](#開發指南)
- [更新日誌](#更新日誌)

---

## 專案概述

TSC_8.31.12_FT（Transport System Controller）是一個用於半導體製造業的自動化物料搬運系統控制器，版本號為 9.0.19。該系統主要用於控制 AGV（自動導引車）和 AMR（自主移動機器人）車隊，實現晶圓載體在不同設備之間的自動化運輸。

**這是一個成熟的工業自動化系統，專為半導體製造環境設計，具有高度的可靠性和可擴展性。**

---

## 系統架構

### 1. 核心架構層次

#### 控制層
- `controller.py` - 系統主控制器，負責初始化和管理各個子系統
- `tsc.py` - TSC 核心線程，處理運輸調度邏輯

#### 通信層
- **SECS/GEM 協議**（E82/E88）- 與半導體設備通信
- **ZeroMQ** - 進程間通信
- **Socket.IO** - Web 界面實時通信
- **支援多種客戶定制協議**（CHIPMOS、KHCP、Qualcomm 等）

#### 設備管理層
- **車輛管理**（`/vehicles`）- AGV/AMR 適配器和管理
- **設備管理**（`/workstation`）- 生產設備接口
- **存儲架管理**（`/erack`）- 各種廠商的料架適配器
- **IoT 設備**（`/iot`）- 電梯、閘門、烤箱等輔助設備

### 2. 核心功能模組

#### 運輸調度算法（`/algorithm`）
- 基於 Dijkstra 算法的路徑規劃
- 多種調度策略：
  - 按優先級（`schedule_by_priority`）
  - 按成本（`schedule_by_better_cost`）
  - 按點位成本（`schedule_by_point_cost`）
  - 混合策略（`schedule_by_mix_lowest_cost_priority`）
- C++ 庫優化關鍵性能（`dijkstra_lib.so`）

#### 區域管理
- 多區域交通控制
- 動態路權管理
- 防碰撞機制
- 區域間協調

#### 批量處理
- 支援批量載體傳輸
- 可配置的批量大小和超時時間
- 自動分組優化

### 3. 通信協議設計

#### SEMI 標準協議
- **E82** - 載體管理通信
- **E88** - 存儲器控制通信
- 支援多個協議版本和客戶定制

#### 內部通信
- **ZeroMQ** - 高性能進程間通信
- **Bridge 服務器** - 系統間橋接
- **WebSocket** - 實時狀態更新

### 4. 配置管理系統

#### 參數檔案（`/param`）
- `TSCSettings.txt` - 核心控制參數
- `VehicleSettings.txt` - 車輛配置
- `MapSettings.txt` - 地圖佈局
- `ZoneSettings.txt` - 區域定義
- `eRackSettings.txt` - 料架配置

#### 關鍵配置特性
- 批量運行參數
- 載體類型敏感控制
- 命令檢查規則
- 調度策略選擇

---

## 技術棧與依賴

### 程式語言
- **Python 2.7/3.x**（正在遷移到 Python 3）
- **C++**（性能關鍵算法）

### 主要依賴套件
- `pyzmq` - 消息隊列
- `psutil` - 系統監控
- `pymodbus` - Modbus 通信
- `pyserial` - 串口通信
- `secsgem` - SECS/GEM 協議
- `Beautiful Soup` - 資料解析
- `colorlog` - 日誌美化

### 系統特點
1. **高可用性設計** - 支援 24/7 工業級運行
2. **模組化架構** - 易於擴展新設備類型
3. **多廠商支援** - 適配多種設備供應商
4. **即時監控** - Web 界面和詳細日誌系統
5. **故障處理** - 完善的報警管理系統
6. **模擬支援** - 內建模擬器便於測試

---

## 開發規範

### 基本要求
1. **語言使用**：所有程式碼、註解和文檔必須使用 **英文**
2. **輸出格式**：所有輸出/日誌語句必須使用 `.format()` 方法
   - **禁止**：f-strings、`%` 格式化、字串串接
   - **允許**：`"Hello {}, value is {}".format(name, value)`
3. **互動語言**：Claude Code 回覆使用繁體中文

### Python 編碼風格
- 單個等號不使用空格：`a=b+c`
- 雙等號前後使用空格：`if a == b`
- 文檔的 markdown 主要語言為繁體中文

### 代碼審查標準
作為高級 Python 代碼審查員，需確保：
- 審查代碼的正確性、清晰度和風格
- 強制使用英文註解和文檔字串
- 確保所有打印/日誌語句使用 `.format()`
- 對違反規則的代碼提出修正建議並清楚解釋

---

## E88 通信機制

### 通信流程架構

E88 Mirle Equipment 處理 HOST 與 erack 系統之間的通信：

```
HOST → secsgem套件 → semi/e88_mirle_equipment.py → 
erack/KHCPMirleMCSErackAapter.py → simulator/KHCP_GuiErackSimulator.py
```

### 核心組件

#### secsgem 套件
- 安裝位置：`/home/mcsadmin/.local/lib/python2.7/site-packages/secsgem`
- 提供 SECS/GEM 協議支援

#### 關鍵檔案
- `e88_mirle_equipment.py` - E88 設備主要處理邏輯
- `KHCPMirleMCSErackAapter.py` - KHCP Mirle MCS 料架適配器
- `GuiErackSimulator.py` - GUI 料架模擬器
- `e88_spec/` - 存放相關需求文件

### 連接機制

#### 初始化連接
- KHCPMirleMCSErackAapter 在初始化時接收 `secsgem_e88_h` 參數（E88MirleEquipment 實例）
- 儲存為 `self.secsgem_e88_h`，作為與 e88_mirle_equipment.py 通信的橋樑

#### 地圖資料來源
- `pose_table.txt` 和 `dijkstra_map.txt` 來源於 `controller.py` 的多執行緒處理
- UI_Mgmt 透過 config sio 傳送地圖設定

---

## Alarm 處理機制

### Alarm 分類處理

系統採用兩種不同的 Alarm 處理機制，根據嚴重程度選擇適當的 SECS/GEM 事件類型。

#### 1. Warning Alarm（使用 UnitAlarmSet）

**觸發方式**：`trigger_alarm_by_type()` 方法識別以下 Warning 類型：

- ErackLevelEmptyWarning (20055) - Erack water level empty
- ErackLevelLowWarning (20054) - Erack water level low
- ErackLevelHighWarning (20052) - Erack water level high
- ErackLevelFullWarning (20053) - Erack water level full
- ConnectWarning (30001) - Rack connect fail
- SocketFormatWarning (30004) - receive format error from socket
- SocketNullStringWarning (30002) - receive null string from socket
- LinkLostWarning (30003) - linking timeout

**發送流程**：
```python
# KHCPMirleMCSErackAapter.py
if hasattr(self.secsgem_e88_h, 'unit_alarm_set'):
    self.secsgem_e88_h.unit_alarm_set(alid, unit_id, altx)
```

**接收處理**：
```python
# E88MirleEquipment.unit_alarm_set()
self.trigger_collection_events([UnitAlarmSet])  # CEID 503
```

#### 2. Error Alarm（使用 AlarmSet）

**觸發方式**：非 Warning 類型的 alarm 直接創建實例並觸發

**發送流程**：透過 alarm 類別的 `notify()` 方法

**接收處理**：
```python
# E88MirleEquipment.set_alarm()
self.trigger_collection_events([AlarmSet])  # CEID 51
```

### 通信架構圖

```
KHCPMirleMCSErackAapter.py
         ↓ (secsgem_e88_h)
    trigger_alarm_by_type()
         ↓
    ┌─────────────────┬─────────────────┐
    │  Warning Alarms │   Error Alarms  │
    │                 │                 │
    ↓ unit_alarm_set  ↓ notify/set_alarm
E88MirleEquipment.py
    │                 │
    ↓ CEID 503        ↓ CEID 51
 UnitAlarmSet      AlarmSet
    │                 │
    ↓                 ↓
   HOST System (透過 SECS/GEM 協議)
```

### 實際調用案例

程式碼中的實際使用位置包括：
- 第2419行：設備離線 warning
- 第2454行：連接錯誤 warning
- 第2496行：Socket 格式錯誤 warning
- 第2561行：Socket null string warning
- 第2573行：連接丟失 warning

### Alarm Code 20002 特殊處理

#### 基本資訊
- **定義**："Carrier check by operator"（操作員檢查載具）
- **類型**：Error Alarm（不是 Warning 類型）
- **處理方式**：使用標準的 AlarmSet/AlarmCleared 機制

#### 處理流程

**1. 初始化**
```python
# 第126行
self.alarm_table = {20002:[], 20003:[], 20051:0, 20005:[]}
```

**2. 觸發條件**
- **設定 Alarm**：載具狀態為 "Check by operator" 且該位置不在 `alarm_table[20002]` 中
- **清除 Alarm**：載具狀態改變且該位置在 `alarm_table[20002]` 中

**3. 雙重處理機制**

*A. Zone Level Alarm*
```python
# 透過 E88_Zones 觸發區域級 alarm
self.E88_Zones.Data[zonename].zone_alarm_set(20002, True/False, datasets)
```

*B. Slot Status 更新*
```python
# 更新對應儲位的視覺狀態
self.handle_slot_alarm_status(20002, idx, 'Carrier check by operator', True/False)
```

**Slot 狀態變更**：
- **設定時**：`status_no=5`, `status_name='alarm'`, 背景色變為警報色
- **清除時**：恢復為 Idle 狀態

#### 通信路徑

```
KHCPMirleMCSErackAapter.py
├── E88_Zones.Data[zone].zone_alarm_set(20002, is_set, datasets)
│   ├── Zone.zone_alarm_set() [line 821]
│   │   └── alarm_set() [line 70-91] 
│   │       ├── secsgem_h.set_alarm(alid, UnitID)   [if is_set=True]
│   │       └── secsgem_h.clear_alarm(alid)         [if is_set=False]
│   │
│   └── E88MirleEquipment.set_alarm() [line 2148-2192]
│       └── trigger_collection_events([AlarmSet])  # CEID 51
│
└── handle_slot_alarm_status(20002, idx, message, is_set)
    └── 更新 lots[idx] 的狀態和背景色
```

#### 資料傳遞內容

設定 20002 alarm 時的資料集：
```python
datasets = {
    'SubCode': 20002,
    'ZoneName': zone_name,
    'CarrierLoc': carrier_location,
    'ALSV': 'SubCode:20002, ZoneName:..., CarrierLoc:...',
    'ALTX': AlarmTable[20002]['text']
}
```

#### 關鍵差異

**20002 vs Warning Alarms**：
- **20002**：使用 AlarmSet Event (CEID 51)，透過 `set_alarm()` 方法
- **Warning Alarms**：使用 UnitAlarmSet Event (CEID 503)，透過 `unit_alarm_set()` 方法

---

## 開發指南

### 檔案排除規則
```
# Exclude: log/,*.pyc
```

### 主要關注點
- **AMR 行走邏輯處理**
- **FromToOnly 開啟後的路徑規劃機制**

### 開發限制
1. **不能刪除舊的 readme.txt 內容**，只能把新的內容加到 readme.txt 頂部，依照 readme.txt 格式
2. **不能修改 version.txt**，只能讀取其內容作為版本號參考

### PR 文件編寫需求

當執行 `/write_comint readme.txt` 指令時：

#### 1. 版本號處理
- 必須依據 `version.txt` 檔案中的版本號，不可自行遞增
- 如 version.txt 顯示 `8.31.12`，則 PR 版本號使用 `8.31.12`

#### 2. 日期時間格式
- 使用完整的時間戳格式：`YYYYMMDDHHMMSS`
- 例如：`Date:20250902103213`

#### 3. PR 內容結構
- 格式依據 readme.txt 現有格式
- 新 PR 內容寫在檔案頂部
- 不可刪除檔案中原有的內容
- 必須保持 `add:`、`mod:`、`fix:` 的分類結構

#### 4. 格式範例
```
8.31.12 by claude Date:20250902040010
add:
1. add version control file with timestamp
  - SubVersion.txt - version timestamp file containing detailed timestamp (20250902100000)
mod:
1. update date format in version control
  - readme.txt - enhance date format from YYYYMMDD to YYYYMMDDHHMMSS for more precise version tracking
fix:
```

---

## 更新日誌

系統活躍維護中，最近更新（2025年7月）包括：
- 增強料架系統錯誤處理
- KHCP 客戶需求支援
- 改進報警管理
- 修復機器人路線鎖定問題

### 版本資訊來源
- **8.31.12** 來源於 `version.txt`
- **Date** 的時間戳來源於當前時間，並同時更新 `SubVersion.txt`