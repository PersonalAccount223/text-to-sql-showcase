from app.entities.value_info import ValueInfo
from app.entities.metric_info import MetricInfo
from app.entities.column_info import ColumnInfo
from typing import TypedDict

class MetricInfoState(TypedDict):
    name:str
    description:str
    alias:list[str]
    revelant_columns:list[str]

class ColumnInfoState(TypedDict):
    name:str
    type:str
    role:str
    examples:list
    description:str
    alias:list[str]
    

class TableInfoState(TypedDict):
    name:str
    role:str
    description:str
    columns:list[ColumnInfoState]

class DateInfoState(TypedDict):
    date:str
    weekday:str
    quarter:str

class DBInfoState(TypedDict):
    dialect:str
    version:str

class DataAgentState(TypedDict):
    query: str  #用户输入的问题
    error: str  #校验SQL时出现的错误信息
    keywords: list[str]  #提取的关键词
    retrieved_column_infos:list[ColumnInfo] #检索到的字段信息
    retrieved_metric_infos:list[MetricInfo] #检索到的指标信息
    retrieved_value_infos:list[ValueInfo] #检索到的值信息

    table_infos:list[TableInfoState] #检索到的表信息
    metric_infos:list[MetricInfoState] #检索到的指标信息

    date_info: DateInfoState #检索到的日期信息
    db_info: DBInfoState #检索到的数据库信息

    sql:str #生成的sql语句

    error:str #错误信息

    
