1. 抓取到.service的路徑
    - 例如 /home/mcsadmin/tsc_8.31.12_FT/Resources

2. cd 到 service路徑
    - cd /home/mcsadmin/tsc_8.31.12_FT/Resources

3. 使用sudo 將.service 複製到systemd
    - sudo cp -r tsc_KHFT.service /etc/systemd/system/

4. 讓 systemctl reload
    - sudo systemctl daemon-reload

5. 設定service enable(如果是模擬器建議不要設定)
    - sudo systemctl enable tsc_KHFT.service