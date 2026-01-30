import random

# 生產4位數字（1000-9999）
four_digit = random.randint(1000, 9999)
carrierID = "F{}".format(four_digit)
print(carrierID)

old_carrider="F001"

result = random.choice([carrierID , old_carrider])
print(result)




