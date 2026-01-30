- 正常GuiErackSimlatory.py 如果改erack port有carrierID 會透過socket送一下
```
ERACK==>TSC,idx:0,port:{u'status': u'IDENTIFIED', u'carrierID': u'12-F01', u'lotID': u'', u'order': u'', u'stage': u''}
```
## 收到 rmcd install 後
- e88_mirle_equipment.py 要發訊號給 erack_mgr.py 要發訊號給 KHCPMirleMCSErackAapter.py 要發訊號給 GuiErackSimlatory.py 並把改對於的Port的slotdate的訊息轉成下面的資料
```
ERACK==>TSC,idx:0,port:{u'status': u'ERROR', u'carrierID': u'', u'lotID': u'', u'order': u'', u'stage': u''}
```