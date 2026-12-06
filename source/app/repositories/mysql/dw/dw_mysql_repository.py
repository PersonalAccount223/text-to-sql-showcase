from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class DWMySQLRepository:
    """
    数据仓库 MySQL 仓储类

    负责与数据仓库数据库交互，提供表结构查询和数据查询功能。
    主要用于获取表的列信息和列值，支持数据分析和元数据管理场景。

    Attributes:
        session (AsyncSession): SQLAlchemy 异步会话对象，用于执行数据库操作
    """

    def __init__(self, session: AsyncSession):
        """
        初始化数据仓库仓储实例

        Args:
            session (AsyncSession): SQLAlchemy 异步会话对象，由依赖注入提供
        """
        self.session = session

    async def get_column_types(
        self, table_name: str, column_name: str
    ) -> dict[str, str]:
        """
        获取指定表的所有列及其数据类型

        查询表结构信息，返回字段名到数据类型的映射。注意：column_name 参数当前未使用。

        Args:
            table_name (str): 目标表名，需要查询结构的表
            column_name (str): 列名参数（当前未使用，可能为预留参数）

        Returns:
            dict[str, str]: 字段名到数据类型的字典映射
                例如: {'id': 'bigint(20)', 'name': 'varchar(100)', 'created_at': 'datetime'}

        Example:
            >>> repo = DWMySQLRepository(session)
            >>> column_types = await repo.get_column_types('dw_user_info', 'user_id')
            >>> print(column_types)
            {'user_id': 'bigint(20)', 'user_name': 'varchar(50)', ...}

        Note:
            - 使用 SHOW COLUMNS FROM 语句获取表结构
            - 返回表的所有列信息，不受 column_name 参数影响
            - SQL 注入风险：table_name 应由调用方验证，避免直接拼接用户输入
        """
        sql = f"show columns from {table_name}"
        result = await self.session.execute(text(sql))
        result_dict = result.mappings().fetchall()
        return {row["Field"]: row["Type"] for row in result_dict}

    async def get_column_values(
        self, table_name: str, column_name: str, limit: int = 10
    ):
        """
        获取指定表指定列的不重复值列表

        查询列的去重值，通常用于数据探查、生成筛选选项或数据质量分析。

        Args:
            table_name (str): 目标表名
            column_name (str): 目标列名
            limit (int, optional): 返回结果的最大数量，默认为 10

        Returns:
            list: 列的不重复值列表，按数据库返回顺序
                例如: ['北京', '上海', '广州', '深圳', ...]

        Example:
            >>> repo = DWMySQLRepository(session)
            >>> cities = await repo.get_column_values('dw_user_info', 'city', limit=5)
            >>> print(cities)
            ['北京', '上海', '广州', '深圳', '杭州']

        Note:
            - 使用 SELECT DISTINCT 查询去重值
            - limit 控制返回数量，避免大数据量影响性能
            - SQL 注入风险：table_name 和 column_name 应由调用方验证
            - 对于大表，建议配合索引使用以提升查询性能
        """
        sql = f"select distinct {column_name} from {table_name} limit {limit}"
        result = await self.session.execute(text(sql))
        return [row[0] for row in result.fetchall()]

    async def get_db_info(self):  # 获取数据库信息
        sql = "select version()"
        result = await self.session.execute(text(sql))
        version = result.scalar()

        dialect = self.session.bind.dialect.name
        return {"dialect": dialect, "version": version}

    async def validate_sql(self, sql: str):
        sql = f"explain {sql}"
        await self.session.execute(text(sql))

    async def run_sql(self, sql: str)-> list[dict]:
        result = await self.session.execute(text(sql))
        return [dict(row) for row in result.mappings().fetchall()]