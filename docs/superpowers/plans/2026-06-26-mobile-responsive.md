# MedGraph Mobile Responsive Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 MedGraph 在手机端以单栏对话和侧滑历史/图谱抽屉完整运行，同时保持桌面端布局不变。

**Architecture:** 在现有 `App.tsx` 内增加一个轻量的移动抽屉状态，不改变数据流；在 `styles.css` 中用 900px 媒体查询将固定三栏切换为单栏和 fixed 抽屉。使用 Playwright 以 390×844 视口验证无横向溢出和抽屉交互。

**Tech Stack:** React 18、TypeScript、Vite、CSS Media Queries、Python Playwright

---

### Task 1: 建立移动端回归测试

**Files:**
- Create: `frontend/tests/mobile_layout_test.py`

- [x] 编写测试，断言 390×844 下无横向溢出，存在“历史”“图谱”入口，并验证左右抽屉开关。
- [x] 在修改生产代码前运行测试，确认因页面宽度 1180px、视口宽度 390px 而失败。

### Task 2: 增加移动抽屉交互

**Files:**
- Modify: `frontend/src/App.tsx`

- [x] 增加 `mobilePanel` 状态和历史/图谱按钮。
- [x] 为左右侧栏添加移动端打开状态、关闭按钮和遮罩。
- [x] 新建或打开历史会话后自动收起历史抽屉。

### Task 3: 完成响应式样式

**Files:**
- Modify: `frontend/src/styles.css`

- [x] 移除 `body` 的 1180px 最小宽度。
- [x] 在 900px 以下切换单栏主界面和左右 fixed 抽屉。
- [x] 调整消息、常见问题、输入框和安全区。
- [x] 在 480px 以下进一步收紧排版。

### Task 4: 验证与打包

**Files:**
- Create: `Law/deploy-output/neo4j-mobile-frontend.tar.gz`

- [x] 运行 `npm run build`。
- [x] 运行移动端 Playwright 回归测试。
- [x] 生成只包含 `frontend` 的部署包，避免覆盖服务器数据库与编排配置。
