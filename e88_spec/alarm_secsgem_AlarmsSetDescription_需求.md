- 單HOST 使用S1F3帶40(AlarmsSetDescription) e88_mirle_equipment.py需要回复以下結果
    - HOST-->e88_mirle_equipment.py
    ```
    S1F3 W
    <L [1]
        <U4 40 >
    > .
    ```
    - e88_mirle_equipment.py-->HOST
    ```
    S1F4
    <L [1]
        <L [4]
        <L [3]
            <U2 30001 >#ALID
            <L [2]#UnitInfo
                <A "ERACK21">
                <U2 3 >
            >
            <A "Erack Rack connect fail">#AlarmText
        >
        <L [3]
            <U2 20053 >
            <L [2]
                <A "ERACK21">
                <U2 3 >
            >
            <A "Erack water level full">
        >
        <L [3]
            <U2 20054 >
            <L [2]
                <A "ERACK21">
                <U2 3 >
            >
            <A "Erack water level low">
        >
        <L [3]
            <U2 20055 >
            <L [2]
                <A "ERACK21">
                <U2 3 >
            >
            <A "Erack water level empty">
        >
        >
    > .
    ```
    - 需要改成不過是warning還是error alarm都要記錄到EnhancedALID
    - 如果warning或error alarm被清除要從EnhancedALID清楚

