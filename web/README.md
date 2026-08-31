# 计调工作台（演示用）

模拟 Java 业务系统的人机协同界面。生产环境由 Java 承担状态机、权限与套打导出。

开发：`npm run dev`（默认 http://127.0.0.1:43123），通过 `/api/gw/*` 反代到 FastAPI `http://127.0.0.1:18766`。

总说明见仓库根目录 README 与 `docs/TECHNICAL_DESIGN.md`。
