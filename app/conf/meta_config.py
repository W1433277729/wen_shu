from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from omegaconf import OmegaConf

# ==================== 字段信息配置模型 ====================
@dataclass
class ColumnConfig:
    name: str
    column_type: str
    role: str
    description: str
    alias: list[str]
    sync: bool

# ==================== 表信息配置模型 ====================
@dataclass
class TableConfig:
    name: str
    role: str
    description: str
    columns: list[ColumnConfig]

# ==================== 指标信息配置模型 ====================
@dataclass
class MetricConfig:
    name: str
    description: str
    relevant_columns: list[str]
    alias: list[str]
    formula: Optional[str] = None
    default_time_column: Optional[str] = None

# ==================== 表关联信息配置模型 ====================
@dataclass
class JoinConfig:
    left_table: str
    left_column: str
    right_table: str
    right_column: str
    join_type: str = "LEFT"

# ==================== 元数据的总配置模型 ====================
@dataclass
class MetaConfig:
    tables: list[TableConfig]
    metrics: list[MetricConfig]
    joins: list[JoinConfig] = field(default_factory=list)

# 得到yaml配置文件的绝对路径
_yaml_path = Path(__file__).parents[2] / "conf" / "meta_config.yaml"

# 根据路径加载配置文件数据 =》DictConfig对象
_yaml_data = OmegaConf.load(_yaml_path)

# 将数据转换为MetaConfig类型的对象
meta_config: MetaConfig = OmegaConf.to_object(OmegaConf.merge(MetaConfig, _yaml_data))

if __name__ == "__main__":
    print(meta_config)
    print(meta_config.metrics[0].description)
