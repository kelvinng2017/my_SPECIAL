- 進入tsc/Resources
```
cd ~/tsc/Resources
pip2 install psutil-6.1.1-cp27-cp27mu-manylinux2010_x86_64.whl
```

- 如果無法安裝
- 把監控cpu的那段程式先註解
- 打開tsc/controller.py
 - 查詢 查詢以下的code
    ```
    import psutil
    ```

    把上述的code註解
    ```
    # import psutil
    ```
 - 查詢以下的code
    ```
    cpu_thread = threading.Thread(target=cpu_monitor, args=(30, 30), name='tsc_cpu_monitor')
    cpu_thread.setDaemon(True)
    cpu_thread.start() 
    ```

    把上述的code註解
    ```
    #cpu_thread = threading.Thread(target=cpu_monitor, args=(30, 30), #name='tsc_cpu_monitor')
    #cpu_thread.setDaemon(True)
    #cpu_thread.start() 
    ```