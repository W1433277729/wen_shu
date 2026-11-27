---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
节点12：validate_sql 安全护栏与EXPLAIN校验 ^ttn12001x

接收原始SQL
与用户权限上下文 ^txn12003x

SQLGuard校验
白名单/RLS/Limit ^txn12005x

安全/权限拦截
推送error并END ^txn12007x

DW库EXPLAIN
校验语法与表列 ^txn12009x

校验通过写safeSQL
推sql事件去执行 ^txn12011x

失败计数加1
判L1或重试上限 ^txn12013x

L1回退提取意图
或转纠错/超限END ^txn12015x

进入关口 ^txn12017x

违规短路 ^txn12019x

安全通过 ^txn12021x

EXPLAIN通过 ^txn12023x

EXPLAIN报错 ^txn12025x

路由分流 ^txn12027x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttn12001x",
      "type": "text",
      "x": 70,
      "y": 25,
      "width": 691.2,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "节点12：validate_sql 安全护栏与EXPLAIN校验",
      "fontSize": 24,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "节点12：validate_sql 安全护栏与EXPLAIN校验",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12002x",
      "type": "rectangle",
      "x": 70.0,
      "y": 336.0,
      "width": 220,
      "height": 88,
      "angle": 0,
      "strokeColor": "#1e1e1e",
      "backgroundColor": "#b2f2bb",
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
          "id": "txn12003x",
          "type": "text"
        },
        {
          "id": "arn12016x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12003x",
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "接收原始SQL\n与用户权限上下文",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12002x",
      "originalText": "接收原始SQL\n与用户权限上下文",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12004x",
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
          "id": "txn12005x",
          "type": "text"
        },
        {
          "id": "arn12016x",
          "type": "arrow"
        },
        {
          "id": "arn12018x",
          "type": "arrow"
        },
        {
          "id": "arn12020x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12005x",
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "SQLGuard校验\n白名单/RLS/Limit",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12004x",
      "originalText": "SQLGuard校验\n白名单/RLS/Limit",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12006x",
      "type": "rectangle",
      "x": 410.0,
      "y": 136.0,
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
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn12007x",
          "type": "text"
        },
        {
          "id": "arn12018x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12007x",
      "type": "text",
      "x": 420.0,
      "y": 157.5,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "安全/权限拦截\n推送error并END",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12006x",
      "originalText": "安全/权限拦截\n推送error并END",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12008x",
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
          "id": "txn12009x",
          "type": "text"
        },
        {
          "id": "arn12020x",
          "type": "arrow"
        },
        {
          "id": "arn12022x",
          "type": "arrow"
        },
        {
          "id": "arn12024x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12009x",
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "DW库EXPLAIN\n校验语法与表列",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12008x",
      "originalText": "DW库EXPLAIN\n校验语法与表列",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12010x",
      "type": "rectangle",
      "x": 1090.0,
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
          "id": "txn12011x",
          "type": "text"
        },
        {
          "id": "arn12022x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12011x",
      "type": "text",
      "x": 1100.0,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "校验通过写safeSQL\n推sql事件去执行",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12010x",
      "originalText": "校验通过写safeSQL\n推sql事件去执行",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12012x",
      "type": "ellipse",
      "x": 745.0,
      "y": 531.0,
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
          "id": "txn12013x",
          "type": "text"
        },
        {
          "id": "arn12024x",
          "type": "arrow"
        },
        {
          "id": "arn12026x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12013x",
      "type": "text",
      "x": 755.0,
      "y": 557.5,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "失败计数加1\n判L1或重试上限",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12012x",
      "originalText": "失败计数加1\n判L1或重试上限",
      "lineHeight": 1.25
    },
    {
      "id": "ndn12014x",
      "type": "rectangle",
      "x": 1090.0,
      "y": 536.0,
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
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn12015x",
          "type": "text"
        },
        {
          "id": "arn12026x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false
    },
    {
      "id": "txn12015x",
      "type": "text",
      "x": 1100.0,
      "y": 557.5,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "L1回退提取意图\n或转纠错/超限END",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn12014x",
      "originalText": "L1回退提取意图\n或转纠错/超限END",
      "lineHeight": 1.25
    },
    {
      "id": "arn12016x",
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
          "id": "txn12017x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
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
        "elementId": "ndn12002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12017x",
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "进入关口",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12016x",
      "originalText": "进入关口",
      "lineHeight": 1.25
    },
    {
      "id": "arn12018x",
      "type": "arrow",
      "x": 520.0,
      "y": 327.0,
      "width": 0,
      "height": 99.0,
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
          "id": "txn12019x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          -99.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn12004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12006x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12019x",
      "type": "text",
      "x": 487.0,
      "y": 268.12,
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
      "seed": 2751,
      "version": 1,
      "versionNonce": 5027,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "违规短路",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12018x",
      "originalText": "违规短路",
      "lineHeight": 1.25
    },
    {
      "id": "arn12020x",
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
          "id": "txn12021x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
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
        "elementId": "ndn12004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12021x",
      "type": "text",
      "x": 657.0,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "安全通过",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12020x",
      "originalText": "安全通过",
      "lineHeight": 1.25
    },
    {
      "id": "arn12022x",
      "type": "arrow",
      "x": 979.0,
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
      "seed": 3162,
      "version": 1,
      "versionNonce": 5780,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn12023x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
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
        "elementId": "ndn12008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12023x",
      "type": "text",
      "x": 965.75,
      "y": 370.62,
      "width": 133.5,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "EXPLAIN通过",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12022x",
      "originalText": "EXPLAIN通过",
      "lineHeight": 1.25
    },
    {
      "id": "arn12024x",
      "type": "arrow",
      "x": 860.0,
      "y": 433.0,
      "width": 0,
      "height": 94.0,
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
          "id": "txn12025x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          0.0,
          94.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn12008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12012x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12025x",
      "type": "text",
      "x": 793.25,
      "y": 470.62,
      "width": 133.5,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "EXPLAIN报错",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12024x",
      "originalText": "EXPLAIN报错",
      "lineHeight": 1.25
    },
    {
      "id": "arn12026x",
      "type": "arrow",
      "x": 979.0,
      "y": 580.0,
      "width": 107.0,
      "height": 0,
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
          "id": "txn12027x",
          "type": "text"
        }
      ],
      "updated": 1795782769246,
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
        "elementId": "ndn12012x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn12014x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn12027x",
      "type": "text",
      "x": 999.5,
      "y": 570.62,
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
      "updated": 1795782769246,
      "link": null,
      "locked": false,
      "text": "路由分流",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn12026x",
      "originalText": "路由分流",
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
