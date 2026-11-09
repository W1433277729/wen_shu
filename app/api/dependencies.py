from app.services.query_service import QueryService


# 产生依赖的搜索业务对象的函数
def get_query_service():
    return QueryService()