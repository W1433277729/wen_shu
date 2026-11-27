# 定义实体类
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from omegaconf import OmegaConf
from pydantic_settings import BaseSettings, SettingsConfigDict


# ==================== 日志配置模型 ====================
@dataclass
class File:
    enable: bool
    level: str
    path: str
    rotation: str
    retention: str


@dataclass
class Console:
    enable: bool
    level: str

@dataclass
class LoggingConfig:
    file: File
    console: Console


# ==================== database配置模型 ====================

@dataclass
class DBConfig:
    host: str
    port: int
    user: str
    database: str
    password: str = ""

# ==================== Qdrant 配置模型 ====================

@dataclass
class QdrantConfig:
    host: str
    port: int
    embedding_size: int


# ==================== Embedding 配置模型 ====================

@dataclass
class EmbeddingConfig:
    host: str
    port: int
    model: str


# ==================== ES 配置模型 ====================

@dataclass
class ESConfig:
    host: str
    port: int
    index_name: str


# ==================== LLM 配置模型 ====================

@dataclass
class LLMConfig:
    strong_model: str
    fast_model: str
    model_provider: str = "openai"
    base_url: str = ""
    api_key: str = ""
    temperature: float = 0.0
    sql_model: Optional[str] = None
    sql_base_url: Optional[str] = None
    sql_api_key: Optional[str] = None


# ==================== 应用总配置模型 ====================

@dataclass
class AppConfig:
    logging: LoggingConfig
    db_meta: DBConfig
    db_dw: DBConfig
    qdrant: QdrantConfig
    embedding: EmbeddingConfig
    es: ESConfig
    llm: LLMConfig


class EnvSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_meta_password: Optional[str] = None
    db_dw_password: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_base_url: Optional[str] = None
    llm_model_provider: Optional[str] = None
    llm_strong_model: Optional[str] = None
    llm_fast_model: Optional[str] = None
    llm_sql_model: Optional[str] = None
    llm_sql_base_url: Optional[str] = None
    llm_sql_api_key: Optional[str] = None
    dashscope_api_key: Optional[str] = None
    dashscope_base_url: Optional[str] = None


# yaml文件路径
_yaml_path = Path(__file__).parents[2] / "conf" / "app_config.yaml"

# 加载yaml文件得到文件数据
_yaml_data = OmegaConf.load(_yaml_path)

# 将文件数据转换为指定类型AppConfig的对象
app_config: AppConfig = OmegaConf.to_object(OmegaConf.merge(AppConfig, _yaml_data))

_env = EnvSettings()
if _env.db_meta_password:
    app_config.db_meta.password = _env.db_meta_password
if _env.db_dw_password:
    app_config.db_dw.password = _env.db_dw_password

if _env.llm_model_provider:
    app_config.llm.model_provider = _env.llm_model_provider
if _env.llm_strong_model:
    app_config.llm.strong_model = _env.llm_strong_model
if _env.llm_fast_model:
    app_config.llm.fast_model = _env.llm_fast_model

if _env.llm_api_key:
    app_config.llm.api_key = _env.llm_api_key
elif _env.dashscope_api_key and not app_config.llm.api_key:
    app_config.llm.api_key = _env.dashscope_api_key

if _env.llm_base_url:
    app_config.llm.base_url = _env.llm_base_url
elif _env.dashscope_base_url and not app_config.llm.base_url:
    app_config.llm.base_url = _env.dashscope_base_url

if _env.llm_sql_model is not None:
    app_config.llm.sql_model = _env.llm_sql_model or None
elif app_config.llm.sql_model == "":
    app_config.llm.sql_model = None

if _env.llm_sql_base_url is not None:
    app_config.llm.sql_base_url = _env.llm_sql_base_url or None
elif app_config.llm.sql_base_url == "":
    app_config.llm.sql_base_url = None

if _env.llm_sql_api_key is not None:
    app_config.llm.sql_api_key = _env.llm_sql_api_key or None
elif app_config.llm.sql_api_key == "":
    app_config.llm.sql_api_key = None

if __name__ == '__main__':
    print(app_config)
    print(app_config.logging.console.level)