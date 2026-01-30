# E-Rack 儲位狀態顯示對照表

## 系統說明

關於顏色顯示的部分如果有多重狀態同時在同一個儲格上，會是Alarm→ Prohibit→Remark(指客戶對該儲格額外指定的備註)→Other(泛指一般狀態的預約和上貨、下貨)

## 儲位狀態對照表

| Mirle ShelfStatus | 有CarrierID(顏色) | 無CarrierID(顏色) | 有Remark(顏色) | 狀態說明 |
|:---:|:---:|:---:|:---:|:---|
| 1 | 99 | 0 | - | **可用 (AVAIL)** - 正常可用狀態 |
| 2 | 6 | 6 | - | **禁用 (PROHIBIT)** - 儲位被禁用 |
| 3 | 7 | - | 1 | **人員預約取 (PICKUP Manual)** - 預約給人員取貨 |
| 4 | - | 8 | - | **人員預約放 (RESERVED Manual)** - 預約給人員放貨 |
| 5 | 2 | 3 | 9 | **機器預約(無論取放) (RESERVED AUTO)** - 自動化設備預約 |

## VID 204 - ShelfState 定義

根據SECS通訊協定定義：

- **1: AVAIL** - 可用狀態
- **2: PROHIBIT** - 禁用狀態  
- **3: PICKUP (Manual)** - 人員預約取貨
- **4: RESERVED(Manual)** - 人員預約放貨
- **5: RESERVED(AUTO)** - 自動化設備預約
- **`<L[n]`** - 列表格式資料結構

## 狀態顏色編碼說明

### 顏色對應 (數字代碼)
- **0**: 無貨狀態 (預設)
- **1**: 有Remark時的特殊標記
- **2**: 自動預約有貨狀態
- **3**: 自動預約無貨狀態
- **6**: 禁用狀態 (紅色警示)
- **7**: 人員預約取貨 (黃色警示)
- **8**: 人員預約放貨 (藍色標記)
- **9**: 自動預約有Remark
- **99**: 正常有貨狀態 (綠色顯示)

## 注意事項

1. **顯示優先順序**：Alarm → Prohibit → Remark → Other
2. **數字編碼**：代表不同的顏色編碼，用於系統顯示識別
3. **Remark功能**：有Remark的儲位會顯示客戶指定的特殊備註資訊
4. **自動預約**：機器預約狀態(5)涵蓋自動化設備的取貨和放貨預約
5. **SECS協定**：VID 204 ShelfState 是SECS通訊協定中定義的變數識別碼

## 系統整合對應

| SECS協定 | Mirle內部編碼 | 功能描述 |
|:---|:---|:---|
| VID 204 ShelfState 1 (AVAIL) | Mirle ShelfStatus 1 | 正常可用狀態 |
| VID 204 ShelfState 2 (PROHIBIT) | Mirle ShelfStatus 2 | 儲位禁用狀態 |
| VID 204 ShelfState 3 (PICKUP Manual) | Mirle ShelfStatus 3 | 人員預約取貨 |
| VID 204 ShelfState 4 (RESERVED Manual) | Mirle ShelfStatus 4 | 人員預約放貨 |
| VID 204 ShelfState 5 (RESERVED AUTO) | Mirle ShelfStatus 5 | 自動化設備預約 |

---

*本文件基於Mirle E-RACK Common SPEC V1.3規格書製作*