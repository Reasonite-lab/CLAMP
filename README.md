# CLAMP Web 版本

我已将项目重构为可网页端访问的基础结构。

## 本地运行

```bash
python3 app.py
```

然后访问：`http://127.0.0.1:8000`

## 部署建议

可直接部署到 Linux 云服务器：
- 上传项目文件
- 使用 `python3 app.py` 启动
- 配置 Nginx 反向代理到 `8000` 端口
