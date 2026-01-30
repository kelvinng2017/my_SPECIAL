- 單HOST 使用S1F3帶360(UnitAlarmList) e88_mirle_equipment.py需要回复以下結果
    - HOST-->e88_mirle_equipment.py
    ```
    S1F3 W
    <L [1]
        <U4 360 >
    > .
    ```
    - e88_mirle_equipment.py-->HOST (設備離線 alarm 範例)
    ```
    S1F4
    <L[1]
        <L[1]
            <L[4]
            <A[11] "ERACK21-1-1">#UnitID
            <U2[1] 20051>#AlarmID
            <A[14] "Erack off line">#AlarmTex
            <A[1] "2">#MaintState固定2
            >
        >
    > .
    ```
    - e88_mirle_equipment.py-->HOST (連線相關 alarms 範例)
    ```
    S1F4
    <L[1]
        <L[4]
            <L[4]
            <A[11] "ERACK21-1-1">#UnitID
            <U2[1] 30001>#ConnectWarning AlarmID
            <A[18] "Rack connect fail">#AlarmText
            <A[1] "2">#MaintState固定2
            >
            <L[4]
            <A[11] "ERACK21-1-1">#UnitID
            <U2[1] 30002>#SocketNullStringWarning AlarmID
            <A[29] "receive null string from socket">#AlarmText
            <A[1] "2">#MaintState固定2
            >
            <L[4]
            <A[11] "ERACK21-1-1">#UnitID
            <U2[1] 30003>#LinkLostWarning AlarmID
            <A[15] "linking timeout">#AlarmText
            <A[1] "2">#MaintState固定2
            >
            <L[4]
            <A[11] "ERACK21-1-1">#UnitID
            <U2[1] 30004>#SocketFormatWarning AlarmID
            <A[32] "receive format error from socket">#AlarmText
            <A[1] "2">#MaintState固定2
            >
        >
    > .
    ```

## 需求說明
- 需要改成不管是 warning 還是 error alarm 都要記錄到 UnitAlarmList
- 只有活躍狀態的 alarms (alarm.set=True) 才會顯示在 UnitAlarmList 中
- 如果 warning 或 error alarm 被清除要從 UnitAlarmList 清除
- MaintState 固定為 2 (Warning state)

## 連線 Alarm 自動清除機制
- 當設備重新連線時，連線相關的 alarms (30001-30004) 會自動清除
- 清除後這些 alarms 不會出現在 UnitAlarmList 的 S1F4 回應中
- 確保 alarm 狀態與實際連線狀態一致

