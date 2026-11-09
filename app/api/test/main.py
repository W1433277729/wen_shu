import asyncio
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.params import Depends
from pydantic import BaseModel
from starlette.responses import StreamingResponse

from app.api.test.order_router import order_router
from app.api.test.product_router import product_router
from app.clients.es_client_manager import es_client_manager
from app.models.es.value_info_es import ValueInfoES
from app.repositories.es.value_es_repository import ValueESRepository

# 技术点1: 处理不同类型的请求
# 技术点2：获取不同类型的参数
# 技术点3：使用路由器
# 技术点4：SSE流式响应
# 技术点5：生命周期
# 技术点6：中间件
# 技术点7：依赖注入


"""
技术点5：生命周期
"""
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("在应用启动时执行一次，一般用来做一次性的初始化工作，比如：初始化客户端")
    es_client_manager.init_client()
    yield
    print("在应用结束前执行一次，一般用来做一些收尾的工作，比如：关闭客户端")
    await es_client_manager.close()

# 创建应用对象
app = FastAPI(lifespan=lifespan)


# 技术点7：依赖注入
# 通用理解：将当前模块依赖的对象通过参数注入到当前模块中来
# FastAPI的依赖注入：将路由函数需要的对象通过函数的形参注入进来（自动注入）
# FastAPI的依赖注入参数：默认值是Depends的对象， 指定用于返回依赖对象的函数

# 接口： 根据关键词参数来搜索匹配的字段值信息列表

# 返回依赖对象的函数  => 每次路由函数处理请求时执行
def get_value_es_repo():
    print("get_value_es_repo()")
    return ValueESRepository(es_client_manager.client)

@app.get("/value_infos")
async def search_value_infos(keyword: str, value_es_repo: ValueESRepository=Depends(get_value_es_repo)):

    print("处理对/value_infos的get请求")
    value_infos:list[ValueInfoES] = await value_es_repo.search(keyword)

    return {"data": value_infos}



"""
测试6：中间件
"""
@app.middleware("http")
async def middleware_fun(request: Request, call_next):
    print("在路由函数处理请求前执行")  # 为所有请求创建请求id并保存到 context对象中
    # 调用下一个中间件或者目标路由，得到响应对象
    response = await call_next(request)
    print("在路由函数处理请求后执行")
    # 返回响应对象
    return response

# 技术点4：SSE流式响应

async def fake_stream():
    for i in range(10):
        yield 'data: {"data": "abc"} \n\n'
        await asyncio.sleep(1)

async def call_async_generator():
    async for chunk in fake_stream():
        print('---', chunk)

@app.get("/sse")
def test_sse():
    print("处理对/sse的get请求")
    return StreamingResponse(fake_stream(), media_type="text/event-stream")



# 技术点3：使用路由器
# 一个项目包含多个功能模块 product模块（6）  、 订单模块（7）。。。
# 问题： 如果所有接口定义在一个文件中，太大，根据功能模块拆分到不同的模块文件中
# 解决：使用路由器来管理各个模块的路由
# 注册路由器
app.include_router(product_router, prefix="/v1")
app.include_router(order_router, prefix="/v2")




# 技术点2：获取不同类型的参数
"""
- 3种携带文本参数的方式
  - query参数：请求路径？后面的参数，如：/xxx?name=tom&age=12
  - path参数：看似像路径，与路由路径占位对应的部分，如：路由路径：/xxx/{id}，请求：/xxx/2
  - body参数：请求体参数，一般是json格式，如：{"name": "tom", "age": 12}
- 路由函数接收3种不同的参数
  - 接收 body参数：BaseModel子类型的形参
  - 接收path参数：与路由路径中占位同名的形参
  - 接收query参数：其它形参
"""
class BodyParams(BaseModel):
    name: str
    age: int
@app.post("/params/{id}")
def test_params(body_params: BodyParams, id: int, sex:str):
    print("处理对/params的POST请求", id, body_params.name, body_params.age, sex)
    return {"id": id, "name": body_params.name, "age": body_params.age, "sex": sex}


# 技术点1: 处理不同类型的请求
@app.get("/xxx")
def test_get():
    print("处理对/xxx的GET请求")
    return {"message": "GET请求的响应数据。。。"}

@app.post("/xxx")
def test_post():
    print("处理对/xxx的POST请求")
    return {"message": "POST请求的响应数据。。。"}



# 运行应用
if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=8000)
    # asyncio.run(call_async_generator())