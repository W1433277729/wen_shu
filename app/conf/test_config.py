from dataclasses import dataclass
from pathlib import Path

import yaml
from omegaconf import OmegaConf


# 利用yaml库加载yaml文件
def load_by_yaml():
    # yaml文件路径
    yaml_path = Path(__file__).parents[2] / "conf" / "test_config.yaml"

    # 打开文件流
    with open(yaml_path, "r", encoding="utf-8") as file_stream:
        # 加载yaml文件
        yaml_data = yaml.safe_load(file_stream)

        print(yaml_data, type(yaml_data))
        # 问题：读取对象属性数据时，没有补全提示，写错了没有警告提示
        print(yaml_data["name"])
        # 解决： 关键操作：怎么样能自动转字典数据转换为指定类型的对象  =》omegaconf


@dataclass
class Person:
    name: str
    age: int
    gender: str

    # def __init__(self, name, age, gender):
    #     self.name = name
    #     ...


# 使用omegaconf库来加载yaml文件
def load_by_omegaconf():
    # yaml文件路径
    yaml_path = Path(__file__).parents[2] / "conf" / "test_config.yaml"
    # 加载文件
    yaml_data = OmegaConf.load(yaml_path)
    print(yaml_data, type(yaml_data))
    print(yaml_data.name, yaml_data["name"])

    # 将加载得到的yaml对象数据转换为指定类型Person的对象
    person:Person = OmegaConf.to_object(OmegaConf.merge(Person, yaml_data))
    print(person, type(person))
    print(person.name)

if __name__ == '__main__':
    # load_by_yaml()
    load_by_omegaconf()