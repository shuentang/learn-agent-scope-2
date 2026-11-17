---
name: parts-recommendation
description: 处理候选配件查询和车型适配提醒。
---

# 汽车配件

调用 `mcp__vehicle_service__search_parts` 查询候选配件。返回结果没有车型适配信息时，提示补充品牌、车型、年份和发动机信息。
