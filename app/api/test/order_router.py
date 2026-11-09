# 用来管理order模块的所有路由的路由器模块

from fastapi import APIRouter

# 创建order模块的路由器
order_router = APIRouter()

# 注册路由
@order_router.get("/order/xxx")
def test_get():
    print("处理对/order/xxx的get请求")
    return {"data": "/order/xxx路由的响应数据。。。"}

# 还可以定义其它路由