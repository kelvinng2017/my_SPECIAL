# LightGateState 上報事件和 GRATINGCMD 相關需求

## 1. LightGateState 上報事件

### 1.1 VID定義 (VID 207)

```
VID: 207 - LightGateState
數據類型: U2
值定義:
- 0: LightGate Trigger (光柵被觸發)
- 1: LightGate is not Trigger (光柵未被觸發)
```

### 1.2 事件定義 (CEID 267)

```
CEID: 267 - LighGate State Change Report
觸發條件: 光柵狀態發生變化時
```

### 1.3 事件報告格式 (S6F11)

```
S6F11 Event Report Send
CEID: 267
RPTID: 267
VID內容:
- VID 370: CarrierZoneName (載體區域名稱)
- VID 207: LightGateState (光柵狀態)
```

### 1.4 使用場景

在5.13節E-RACK ⇔ AGV自動位置選擇場景中，光柵狀態變化事件用於：

- `S6F11: LightGateStateChanged (Trigger)` - 光柵觸發
- `S6F11: LightGateStateChanged (By Pass)` - 光柵通過

## 2. GRATINGCMD 遠程命令

### 2.1 命令格式 (S2F41)

```
S2F41 W
<L[2]
  <A 'GRATINGCMD'>
  <L[2]
    <L[2]
      <A 'CPNAME1'>  /* 控制參數名稱 */
      <A CPVAL1>     /* 控制參數值 */
    >
    <L[2]
      <A 'ZONEID'>   /* 區域ID */
      <A ZONEID>     /* 區域ID值 */
    >
  >
>
```

### 2.2 控制參數定義

| CPNAME1 | 功能 | CPVAL1 值 |
|---------|------|-----------|
| GRATINGREST | 控制光柵I/O重置 | 0: Reset<br>1: Stop Reset |
| GRAINGPASS | 控制光柵I/O檢測 | 0: Stop<br>1: Stop grating pass |
| GRAINSTS | 查詢光柵狀態 | - |

### 2.3 回應格式 (S2F42)

```
S2F42
<L[2]
  <B 0x04>  /* HCACK */
  <L[0]>
>
```

### 2.4 功能說明

- **重置控制**: 通過GRATINGREST參數控制光柵的重置操作
- **檢測控制**: 通過GRAINGPASS參數控制光柵的檢測功能
- **狀態查詢**: 通過GRAINSTS參數查詢當前光柵狀態
- **區域指定**: 通過ZONEID參數指定操作的具體區域

### 2.5 應用場景

光柵命令主要用於：

- **故障重置**: 當光柵出現故障時進行重置
- **檢測控制**: 啟動或停止光柵的檢測功能
- **狀態監控**: 查詢光柵的當前工作狀態
- **區域管理**: 對特定區域的光柵進行獨立控制

## 3. 總結

這兩個功能配合使用，可以實現對E-RACK系統中光柵設備的完整監控和控制：

1. **主動監控**: 通過LightGateState事件實時監控光柵狀態變化
2. **遠程控制**: 通過GRATINGCMD命令對光柵進行遠程操作
3. **故障處理**: 支援光柵故障的重置和恢復操作
4. **精確控制**: 可以針對特定區域進行獨立的光柵控制