from typing import TypedDict

# 保存到ES库中字段值信息
class ValueInfoES(TypedDict):
    id:str
    value:str
    type:str
    column_id:str
    column_name:str
    table_id:str
    table_name:str