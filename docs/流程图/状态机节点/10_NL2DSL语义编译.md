---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
节点10：generate_dsl 语义层编译与降级 ^ttn10001x

检查NL2DSL开关
组装YAML上下文 ^txn10003x

fast_llm生成
SemanticDSL ^txn10005x

校验can_compile
指标与列白名单 ^txn10007x

BFS最短JOIN寻路
sqlglot编AST ^txn10009x

L2编译成功
直达校验SQL ^txn10011x

降级free_sql
流向L3生成SQL ^txn10013x

开关开启 ^txn10015x

开关关闭 ^txn10017x

LLM计数+1 ^txn10019x

允许编译 ^txn10021x

不可编译 ^txn10023x

nl2dsl ^txn10025x

编译异常 ^txn10027x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttn10001x",
      "type": "text",
      "x": 70,
      "y": 25,
      "width": 561.6,
      "height": 30.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 285,
      "version": 1,
      "versionNonce": 509,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "节点10：generate_dsl 语义层编译与降级",
      "fontSize": 24,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "节点10：generate_dsl 语义层编译与降级",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10002x",
      "type": "rectangle",
      "x": 70.0,
      "y": 336.0,
      "width": 220,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e9d8d0",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 422,
      "version": 1,
      "versionNonce": 760,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10003x",
          "type": "text"
        },
        {
          "id": "arn10014x",
          "type": "arrow"
        },
        {
          "id": "arn10016x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10003x",
      "type": "text",
      "x": 80.0,
      "y": 357.5,
      "width": 200,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 559,
      "version": 1,
      "versionNonce": 1011,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "检查NL2DSL开关\n组装YAML上下文",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10002x",
      "originalText": "检查NL2DSL开关\n组装YAML上下文",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10004x",
      "type": "ellipse",
      "x": 405.0,
      "y": 331.0,
      "width": 230,
      "height": 98,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 696,
      "version": 1,
      "versionNonce": 1262,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10005x",
          "type": "text"
        },
        {
          "id": "arn10014x",
          "type": "arrow"
        },
        {
          "id": "arn10018x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10005x",
      "type": "text",
      "x": 415.0,
      "y": 357.5,
      "width": 210,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 833,
      "version": 1,
      "versionNonce": 1513,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "fast_llm生成\nSemanticDSL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10004x",
      "originalText": "fast_llm生成\nSemanticDSL",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10006x",
      "type": "ellipse",
      "x": 745.0,
      "y": 331.0,
      "width": 230,
      "height": 98,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10007x",
          "type": "text"
        },
        {
          "id": "arn10018x",
          "type": "arrow"
        },
        {
          "id": "arn10020x",
          "type": "arrow"
        },
        {
          "id": "arn10022x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10007x",
      "type": "text",
      "x": 755.0,
      "y": 357.5,
      "width": 210,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 1107,
      "version": 1,
      "versionNonce": 2015,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "校验can_compile\n指标与列白名单",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10006x",
      "originalText": "校验can_compile\n指标与列白名单",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10008x",
      "type": "ellipse",
      "x": 1085.0,
      "y": 331.0,
      "width": 230,
      "height": 98,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffffff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10009x",
          "type": "text"
        },
        {
          "id": "arn10020x",
          "type": "arrow"
        },
        {
          "id": "arn10024x",
          "type": "arrow"
        },
        {
          "id": "arn10026x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10009x",
      "type": "text",
      "x": 1095.0,
      "y": 357.5,
      "width": 210,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 1381,
      "version": 1,
      "versionNonce": 2517,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "BFS最短JOIN寻路\nsqlglot编AST",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10008x",
      "originalText": "BFS最短JOIN寻路\nsqlglot编AST",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10010x",
      "type": "rectangle",
      "x": 1430.0,
      "y": 336.0,
      "width": 220,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#ffc9c9",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 1518,
      "version": 1,
      "versionNonce": 2768,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10011x",
          "type": "text"
        },
        {
          "id": "arn10024x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10011x",
      "type": "text",
      "x": 1440.0,
      "y": 357.5,
      "width": 200,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 1655,
      "version": 1,
      "versionNonce": 3019,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "L2编译成功\n直达校验SQL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10010x",
      "originalText": "L2编译成功\n直达校验SQL",
      "lineHeight": 1.25
    },
    {
      "id": "ndn10012x",
      "type": "rectangle",
      "x": 750.0,
      "y": 526.0,
      "width": 220,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#e5dbff",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 3
      },
      "seed": 1792,
      "version": 1,
      "versionNonce": 3270,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10013x",
          "type": "text"
        },
        {
          "id": "arn10016x",
          "type": "arrow"
        },
        {
          "id": "arn10022x",
          "type": "arrow"
        },
        {
          "id": "arn10026x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false
    },
    {
      "id": "txn10013x",
      "type": "text",
      "x": 760.0,
      "y": 547.5,
      "width": 200,
      "height": 45.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 1929,
      "version": 1,
      "versionNonce": 3521,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "降级free_sql\n流向L3生成SQL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn10012x",
      "originalText": "降级free_sql\n流向L3生成SQL",
      "lineHeight": 1.25
    },
    {
      "id": "arn10014x",
      "type": "arrow",
      "x": 294.0,
      "y": 380.0,
      "width": 107.0,
      "height": 0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10015x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          107.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10015x",
      "type": "text",
      "x": 314.5,
      "y": 370.62,
      "width": 66.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 2203,
      "version": 1,
      "versionNonce": 4023,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "开关开启",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10014x",
      "originalText": "开关开启",
      "lineHeight": 1.25
    },
    {
      "id": "arn10016x",
      "type": "arrow",
      "x": 245,
      "y": 428.0,
      "width": 501.0,
      "height": 130.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 2340,
      "version": 1,
      "versionNonce": 4274,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10017x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          501.0,
          130.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10017x",
      "type": "text",
      "x": 462.5,
      "y": 483.62,
      "width": 66.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 2477,
      "version": 1,
      "versionNonce": 4525,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "开关关闭",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10016x",
      "originalText": "开关关闭",
      "lineHeight": 1.25
    },
    {
      "id": "arn10018x",
      "type": "arrow",
      "x": 639.0,
      "y": 380.0,
      "width": 102.0,
      "height": 0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 2614,
      "version": 1,
      "versionNonce": 4776,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10019x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          102.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10019x",
      "type": "text",
      "x": 636.75,
      "y": 370.62,
      "width": 106.5,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 2751,
      "version": 1,
      "versionNonce": 5027,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "LLM计数+1",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10018x",
      "originalText": "LLM计数+1",
      "lineHeight": 1.25
    },
    {
      "id": "arn10020x",
      "type": "arrow",
      "x": 979.0,
      "y": 380.0,
      "width": 102.0,
      "height": 0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 2888,
      "version": 1,
      "versionNonce": 5278,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10021x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          102.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10021x",
      "type": "text",
      "x": 997.0,
      "y": 370.62,
      "width": 66.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 3025,
      "version": 1,
      "versionNonce": 5529,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "允许编译",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10020x",
      "originalText": "允许编译",
      "lineHeight": 1.25
    },
    {
      "id": "arn10022x",
      "type": "arrow",
      "x": 860.0,
      "y": 433.0,
      "width": 0,
      "height": 89.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 3162,
      "version": 1,
      "versionNonce": 5780,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10023x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          89.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10023x",
      "type": "text",
      "x": 827.0,
      "y": 468.12,
      "width": 66.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 3299,
      "version": 1,
      "versionNonce": 6031,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "不可编译",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10022x",
      "originalText": "不可编译",
      "lineHeight": 1.25
    },
    {
      "id": "arn10024x",
      "type": "arrow",
      "x": 1319.0,
      "y": 380.0,
      "width": 107.0,
      "height": 0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 3436,
      "version": 1,
      "versionNonce": 6282,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10025x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          107.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10025x",
      "type": "text",
      "x": 1326.0,
      "y": 370.62,
      "width": 93.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 3573,
      "version": 1,
      "versionNonce": 6533,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "nl2dsl",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10024x",
      "originalText": "nl2dsl",
      "lineHeight": 1.25
    },
    {
      "id": "arn10026x",
      "type": "arrow",
      "x": 1140,
      "y": 433.0,
      "width": 166.0,
      "height": 125.0,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "dashed",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": {
        "type": 2
      },
      "seed": 3710,
      "version": 1,
      "versionNonce": 6784,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn10027x",
          "type": "text"
        }
      ],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          -166.0,
          125.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn10008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn10012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn10027x",
      "type": "text",
      "x": 1024.0,
      "y": 486.12,
      "width": 66.0,
      "height": 18.75,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "transparent",
      "fillStyle": "solid",
      "strokeWidth": 2,
      "strokeStyle": "solid",
      "roughness": 1,
      "opacity": 100,
      "groupIds": [],
      "frameId": null,
      "roundness": null,
      "seed": 3847,
      "version": 1,
      "versionNonce": 7035,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769244,
      "link": null,
      "locked": false,
      "text": "编译异常",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn10026x",
      "originalText": "编译异常",
      "lineHeight": 1.25
    }
  ],
  "appState": {
    "gridSize": null,
    "viewBackgroundColor": "#ffffff"
  },
  "files": {}
}
```
%%
