- 備份python2 的 secsgem套件
    ```bash
    cd ~/.local/lib/python2.7/site-packages/
    zip -rv /home/mcsadmin/secsgem_$(date +%Y%m%d%H%M%S).zip secsgem -x "secsgem/*.pyc" "secsgem/*.log" "secsgem/*.log.*" "secsgem/**/*.pyc" "secsgem/**/*.log" "secsgem/**/*.log.*"
    ```

- 進入FT TSC CODE目錄下
    ```bash
    cd ~/tsc  (注意你的FT TSC CODE 路徑)
    unzip secsgem.zip -d ~/.local/lib/python2.7/site-packages/
    ```
- 