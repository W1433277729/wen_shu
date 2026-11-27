---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
节点11：generate_sql L3自由SQL与受控ReAct ^ttn11001x

渲染Prompt
含FewShot/上下文 ^txn11003x

检查ReAct开关
决定执行模式 ^txn11005x

单次sql_llm调用
直接输出SQL ^txn11007x

绑定3只读工具
执行<=3轮循环 ^txn11009x

抽样/枚举/预检
受SQLGuard约束 ^txn11011x

第4步强制收敛
禁工具输出纯SQL ^txn11013x

写回SQL与计数
流向校验节点 ^txn11015x

进入L3 ^txn11017x

关闭ReAct ^txn11019x

启用ReAct ^txn11021x

探查 ^txn11023x

结果 ^txn11025x

超3轮未产出 ^txn11027x

收口SQL ^txn11029x

单次完成 ^txn11031x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttn11001x",
      "type": "text",
      "x": 70,
      "y": 25,
      "width": 712.8,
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "节点11：generate_sql L3自由SQL与受控ReAct",
      "fontSize": 24,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "节点11：generate_sql L3自由SQL与受控ReAct",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11002x",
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
          "id": "txn11003x",
          "type": "text"
        },
        {
          "id": "arn11016x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11003x",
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "渲染Prompt\n含FewShot/上下文",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11002x",
      "originalText": "渲染Prompt\n含FewShot/上下文",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11004x",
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
          "id": "txn11005x",
          "type": "text"
        },
        {
          "id": "arn11016x",
          "type": "arrow"
        },
        {
          "id": "arn11018x",
          "type": "arrow"
        },
        {
          "id": "arn11020x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11005x",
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "检查ReAct开关\n决定执行模式",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11004x",
      "originalText": "检查ReAct开关\n决定执行模式",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11006x",
      "type": "rectangle",
      "x": 410.0,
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
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11007x",
          "type": "text"
        },
        {
          "id": "arn11018x",
          "type": "arrow"
        },
        {
          "id": "arn11030x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11007x",
      "type": "text",
      "x": 420.0,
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
      "seed": 1107,
      "version": 1,
      "versionNonce": 2015,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "单次sql_llm调用\n直接输出SQL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11006x",
      "originalText": "单次sql_llm调用\n直接输出SQL",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11008x",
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
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11009x",
          "type": "text"
        },
        {
          "id": "arn11020x",
          "type": "arrow"
        },
        {
          "id": "arn11022x",
          "type": "arrow"
        },
        {
          "id": "arn11024x",
          "type": "arrow"
        },
        {
          "id": "arn11026x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11009x",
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
      "seed": 1381,
      "version": 1,
      "versionNonce": 2517,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "绑定3只读工具\n执行<=3轮循环",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11008x",
      "originalText": "绑定3只读工具\n执行<=3轮循环",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11010x",
      "type": "rectangle",
      "x": 750.0,
      "y": 146.0,
      "width": 220,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#a5d8ff",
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
          "id": "txn11011x",
          "type": "text"
        },
        {
          "id": "arn11022x",
          "type": "arrow"
        },
        {
          "id": "arn11024x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11011x",
      "type": "text",
      "x": 760.0,
      "y": 167.5,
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "抽样/枚举/预检\n受SQLGuard约束",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11010x",
      "originalText": "抽样/枚举/预检\n受SQLGuard约束",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11012x",
      "type": "ellipse",
      "x": 1085.0,
      "y": 331.0,
      "width": 230,
      "height": 98,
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
        "type": 2
      },
      "seed": 1792,
      "version": 1,
      "versionNonce": 3270,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11013x",
          "type": "text"
        },
        {
          "id": "arn11026x",
          "type": "arrow"
        },
        {
          "id": "arn11028x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11013x",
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
      "seed": 1929,
      "version": 1,
      "versionNonce": 3521,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "第4步强制收敛\n禁工具输出纯SQL",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11012x",
      "originalText": "第4步强制收敛\n禁工具输出纯SQL",
      "lineHeight": 1.25
    },
    {
      "id": "ndn11014x",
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
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11015x",
          "type": "text"
        },
        {
          "id": "arn11028x",
          "type": "arrow"
        },
        {
          "id": "arn11030x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false
    },
    {
      "id": "txn11015x",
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
      "seed": 2203,
      "version": 1,
      "versionNonce": 4023,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "写回SQL与计数\n流向校验节点",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn11014x",
      "originalText": "写回SQL与计数\n流向校验节点",
      "lineHeight": 1.25
    },
    {
      "id": "arn11016x",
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
      "seed": 2340,
      "version": 1,
      "versionNonce": 4274,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11017x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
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
        "elementId": "ndn11002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11017x",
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
      "seed": 2477,
      "version": 1,
      "versionNonce": 4525,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "进入L3",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11016x",
      "originalText": "进入L3",
      "lineHeight": 1.25
    },
    {
      "id": "arn11018x",
      "type": "arrow",
      "x": 520.0,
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
      "seed": 2614,
      "version": 1,
      "versionNonce": 4776,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11019x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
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
        "elementId": "ndn11004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11019x",
      "type": "text",
      "x": 466.75,
      "y": 468.12,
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "关闭ReAct",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11018x",
      "originalText": "关闭ReAct",
      "lineHeight": 1.25
    },
    {
      "id": "arn11020x",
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
      "seed": 2888,
      "version": 1,
      "versionNonce": 5278,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11021x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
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
        "elementId": "ndn11004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11021x",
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
      "seed": 3025,
      "version": 1,
      "versionNonce": 5529,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "启用ReAct",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11020x",
      "originalText": "启用ReAct",
      "lineHeight": 1.25
    },
    {
      "id": "arn11022x",
      "type": "arrow",
      "x": 825,
      "y": 327.0,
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
          "id": "txn11023x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0,
          -89.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn11008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11023x",
      "type": "text",
      "x": 805.5,
      "y": 273.12,
      "width": 39.0,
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "探查",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11022x",
      "originalText": "探查",
      "lineHeight": 1.25
    },
    {
      "id": "arn11024x",
      "type": "arrow",
      "x": 895,
      "y": 238.0,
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
      "seed": 3436,
      "version": 1,
      "versionNonce": 6282,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11025x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0,
          89.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn11010x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11025x",
      "type": "text",
      "x": 875.5,
      "y": 273.12,
      "width": 39.0,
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
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "结果",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11024x",
      "originalText": "结果",
      "lineHeight": 1.25
    },
    {
      "id": "arn11026x",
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
      "seed": 3710,
      "version": 1,
      "versionNonce": 6784,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11027x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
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
        "elementId": "ndn11008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11027x",
      "type": "text",
      "x": 983.5,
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
      "seed": 3847,
      "version": 1,
      "versionNonce": 7035,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "超3轮未产出",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11026x",
      "originalText": "超3轮未产出",
      "lineHeight": 1.25
    },
    {
      "id": "arn11028x",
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
      "seed": 3984,
      "version": 1,
      "versionNonce": 7286,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11029x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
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
        "elementId": "ndn11012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11029x",
      "type": "text",
      "x": 1332.75,
      "y": 370.62,
      "width": 79.5,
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
      "seed": 4121,
      "version": 1,
      "versionNonce": 7537,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "收口SQL",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11028x",
      "originalText": "收口SQL",
      "lineHeight": 1.25
    },
    {
      "id": "arn11030x",
      "type": "arrow",
      "x": 634.0,
      "y": 560,
      "width": 851.0,
      "height": 132.0,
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
      "seed": 4258,
      "version": 1,
      "versionNonce": 7788,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn11031x",
          "type": "text"
        }
      ],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          486.0,
          -25
        ],
        [
          851.0,
          -132.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn11006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn11014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn11031x",
      "type": "text",
      "x": 844.0,
      "y": 538.12,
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
      "seed": 4395,
      "version": 1,
      "versionNonce": 8039,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769245,
      "link": null,
      "locked": false,
      "text": "单次完成",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn11030x",
      "originalText": "单次完成",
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
