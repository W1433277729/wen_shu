---

excalidraw-plugin: parsed
tags: [excalidraw]

---
==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠==


# Excalidraw Data

## Text Elements
节点14：execute_sql 安全SQL执行与序列化 ^ttn14001x

读取safe_sql
推送执行阶段 ^txn14003x

兜底只读检查
并执行DW查询 ^txn14005x

MySQL dw2
返回行映射 ^txn14007x

Decimal/日期/
bytes序列化 ^txn14009x

推result事件
流向结果总结 ^txn14011x

执行查询 ^txn14013x

原始行集 ^txn14015x

提取列名 ^txn14017x

写result_rows ^txn14019x

%%
## Drawing
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin/releases/tag/2.0.0",
  "elements": [
    {
      "id": "ttn14001x",
      "type": "text",
      "x": 70,
      "y": 25,
      "width": 604.8,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "节点14：execute_sql 安全SQL执行与序列化",
      "fontSize": 24,
      "fontFamily": 1,
      "textAlign": "left",
      "verticalAlign": "top",
      "containerId": null,
      "originalText": "节点14：execute_sql 安全SQL执行与序列化",
      "lineHeight": 1.25
    },
    {
      "id": "ndn14002x",
      "type": "rectangle",
      "x": 90.0,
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
          "id": "txn14003x",
          "type": "text"
        },
        {
          "id": "arn14012x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false
    },
    {
      "id": "txn14003x",
      "type": "text",
      "x": 100.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "读取safe_sql\n推送执行阶段",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn14002x",
      "originalText": "读取safe_sql\n推送执行阶段",
      "lineHeight": 1.25
    },
    {
      "id": "ndn14004x",
      "type": "ellipse",
      "x": 445.0,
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
          "id": "txn14005x",
          "type": "text"
        },
        {
          "id": "arn14012x",
          "type": "arrow"
        },
        {
          "id": "arn14014x",
          "type": "arrow"
        },
        {
          "id": "arn14016x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false
    },
    {
      "id": "txn14005x",
      "type": "text",
      "x": 455.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "兜底只读检查\n并执行DW查询",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn14004x",
      "originalText": "兜底只读检查\n并执行DW查询",
      "lineHeight": 1.25
    },
    {
      "id": "ndn14006x",
      "type": "rectangle",
      "x": 450.0,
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
      "seed": 970,
      "version": 1,
      "versionNonce": 1764,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn14007x",
          "type": "text"
        },
        {
          "id": "arn14014x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false
    },
    {
      "id": "txn14007x",
      "type": "text",
      "x": 460.0,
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
      "seed": 1107,
      "version": 1,
      "versionNonce": 2015,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "MySQL dw2\n返回行映射",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn14006x",
      "originalText": "MySQL dw2\n返回行映射",
      "lineHeight": 1.25
    },
    {
      "id": "ndn14008x",
      "type": "ellipse",
      "x": 805.0,
      "y": 331.0,
      "width": 230,
      "height": 98,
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
        "type": 2
      },
      "seed": 1244,
      "version": 1,
      "versionNonce": 2266,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn14009x",
          "type": "text"
        },
        {
          "id": "arn14016x",
          "type": "arrow"
        },
        {
          "id": "arn14018x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false
    },
    {
      "id": "txn14009x",
      "type": "text",
      "x": 815.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "Decimal/日期/\nbytes序列化",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn14008x",
      "originalText": "Decimal/日期/\nbytes序列化",
      "lineHeight": 1.25
    },
    {
      "id": "ndn14010x",
      "type": "rectangle",
      "x": 1170.0,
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
          "id": "txn14011x",
          "type": "text"
        },
        {
          "id": "arn14018x",
          "type": "arrow"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false
    },
    {
      "id": "txn14011x",
      "type": "text",
      "x": 1180.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "推result事件\n流向结果总结",
      "fontSize": 18,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "ndn14010x",
      "originalText": "推result事件\n流向结果总结",
      "lineHeight": 1.25
    },
    {
      "id": "arn14012x",
      "type": "arrow",
      "x": 314.0,
      "y": 380.0,
      "width": 127.0,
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
      "seed": 1792,
      "version": 1,
      "versionNonce": 3270,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn14013x",
          "type": "text"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          127.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn14002x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn14004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn14013x",
      "type": "text",
      "x": 344.5,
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
      "seed": 1929,
      "version": 1,
      "versionNonce": 3521,
      "isDeleted": false,
      "boundElements": [],
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "执行查询",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn14012x",
      "originalText": "执行查询",
      "lineHeight": 1.25
    },
    {
      "id": "arn14014x",
      "type": "arrow",
      "x": 560.0,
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
      "seed": 2066,
      "version": 1,
      "versionNonce": 3772,
      "isDeleted": false,
      "boundElements": [
        {
          "id": "txn14015x",
          "type": "text"
        }
      ],
      "updated": 1795782769247,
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
        "elementId": "ndn14006x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn14004x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn14015x",
      "type": "text",
      "x": 527.0,
      "y": 273.12,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "原始行集",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn14014x",
      "originalText": "原始行集",
      "lineHeight": 1.25
    },
    {
      "id": "arn14016x",
      "type": "arrow",
      "x": 679.0,
      "y": 380.0,
      "width": 122.0,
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
          "id": "txn14017x",
          "type": "text"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          122.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn14004x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn14008x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn14017x",
      "type": "text",
      "x": 707.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "提取列名",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn14016x",
      "originalText": "提取列名",
      "lineHeight": 1.25
    },
    {
      "id": "arn14018x",
      "type": "arrow",
      "x": 1039.0,
      "y": 380.0,
      "width": 127.0,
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
          "id": "txn14019x",
          "type": "text"
        }
      ],
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "points": [
        [
          0.0,
          0.0
        ],
        [
          127.0,
          0.0
        ]
      ],
      "lastCommittedPoint": null,
      "startBinding": {
        "elementId": "ndn14008x",
        "focus": 0,
        "gap": 4
      },
      "endBinding": {
        "elementId": "ndn14010x",
        "focus": 0,
        "gap": 4
      },
      "startArrowhead": null,
      "endArrowhead": "arrow"
    },
    {
      "id": "txn14019x",
      "type": "text",
      "x": 1015.5,
      "y": 370.62,
      "width": 174.0,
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
      "updated": 1795782769247,
      "link": null,
      "locked": false,
      "text": "写result_rows",
      "fontSize": 15,
      "fontFamily": 1,
      "textAlign": "center",
      "verticalAlign": "middle",
      "containerId": "arn14018x",
      "originalText": "写result_rows",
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
