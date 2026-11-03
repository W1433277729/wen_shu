from pathlib import Path

import yaml

# yaml文件路径
yaml_path = Path(__file__).parents[2] / "conf" / "test_config.yaml"

# 打开文件流
with open(yaml_path, "r", encoding="utf-8") as file_stream:

    # 加载yaml文件
    yaml_data = yaml.safe_load(file_stream)

    print(yaml_data, type(yaml_data))
    # 问题：读取对象属性数据时，没有补全提示，写错了没有警告提示
    print(yaml_data["name2"])
    # 解决： 关键操作：怎么样能自动转字典数据转换为指定类型的对象  =》omegaconf
