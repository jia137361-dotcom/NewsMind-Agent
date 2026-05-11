# 这些导入用于 SQLAlchemy 2.0+ 的 ORM 声明式基类和类型注解映射
# DeclarativeBase: 声明式基类，所有模型类需继承此类以映射到数据库表
# Mapped: 用于类型提示，标明属性是数据库列的映射关系
# mapped_column: 用于定义数据库列的具体属性（如类型、约束等）
# 这段代码导入了 Python 标准库中的 `datetime` 模块以及 SQLAlchemy 的 `DateTime` 类型。
#
# 1.  `from datetime import datetime`: 导入 `datetime` 类，用于在模型中获取当前时间（如 `datetime.now()`）以及作为类型提示。
# 2.  `from sqlalchemy import DateTime`: 导入 SQLAlchemy 的 `DateTime` 类型，用于定义数据库列的数据类型为日期时间格式。
#
# 这些导入是后续定义 `Base` 类中 `create_at` 和 `update_at` 字段所必需的依赖。

from datetime import datetime
from sqlalchemy import DateTime, Integer, String, Text, ForeignKey, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column





class Base(DeclarativeBase):# 继承DeclarativeBase
    created_at:Mapped[datetime]=mapped_column(
        DateTime,
        default=datetime.now,
        comment="创建时间"
    )
    updated_at:Mapped[ datetime]=mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,# 更新时自动更新
        comment="更新时间"
    )
class Category(Base):# 继承Base
    __tablename__ = "news_category"
    # 定义主键 id：整数类型，作为主键 (primary_key)，自动递增 (autoincrement)，注释为“分类ID”
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="分类ID")
    # 定义名称 name：字符串类型，最大长度50，唯一约束 (unique)，非空约束 (nullable=False)，注释为“分类名称”
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="分类名称")
    sort_order:Mapped[int]=mapped_column(Integer,default=0,unique=False,comment="排序")
    def __repr__(self):
        """返回对象的字符串表示，用于调试和日志记录"""
        return f"<Category(id={self.id}, name='{self.name}', sort_order={self.sort_order})>"

class News(Base):
    __tablename__ = "news"
    __table_args__ = (
        Index('fk_news_category_idx','category_id'),
        Index('idx_publish_time','publish_time'),
    )
    id: Mapped[ int]=mapped_column(Integer, primary_key=True, autoincrement=True,comment="新闻ID")
    title: Mapped[ str]=mapped_column(String(255),nullable=False,comment="新闻标题")
    description:Mapped[ str]=mapped_column(String(500),comment="新闻描述")
    content:Mapped[str]=mapped_column(Text,nullable=False,comment="新闻内容")
    image:Mapped[str]=mapped_column(String(255),comment="封面图片url")
    author:Mapped[ str]=mapped_column(String(50),comment="作者")
    category_id:Mapped[int]=mapped_column(Integer,ForeignKey('news_category.id'), nullable=False,comment="分类ID")# 外键关联
    views:Mapped[int]=mapped_column(Integer,default=0,comment="浏览量")
    publish_time:Mapped[datetime]=mapped_column(DateTime,default=datetime.now,comment="发布时间")
    def __repr__(self):
        return f"<News(id={self.id}, title='{self.title}', views={self.views})>"
