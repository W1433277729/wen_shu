# 用来管理product模块的所有路由的路由器模块
from fastapi import APIRouter

# 创建product模块的路由器
product_router = APIRouter()

# 注册路由
@product_router.get("/product/xxx")
def test_get():
    print("处理对/product/xxx的get请求")
    return {"data": "/product/xxx路由的响应数据。。。"}

# 还可以定义其它路由