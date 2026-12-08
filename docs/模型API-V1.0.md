# CMLRS 独立模型 API V1.0（候选）
接口直接执行仓库现有 CLI，不调用外部语言模型，不改变预测权重。仅支持八字、紫微与二者合并；六爻、梅花另行接入。北京时间或出生地当地钟表时间按原值传入，不自动进行真太阳时校正。报告保留现有规则出处、解读与免责声明。

## 本地测试及运行
```bash
pip install -r requirements-api.txt
python -m pytest -q
export CMLRS_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn yixue.api:app --host 127.0.0.1 --port 8000 --no-access-log
```
另一个终端使用同一个密钥（勿提交或分享），以下为虚构测试资料：
```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/v1/predict -H "Authorization: Bearer $CMLRS_API_KEY" -H "Content-Type: application/json" -d '{"date":"1990-05-15","time":"10:30","gender":"男","model":"all"}'
```
Docker: docker build -f Dockerfile.api -t cmlrs-api . ; docker run --rm -p 127.0.0.1:8000:8000 -e CMLRS_API_KEY cmlrs-api

## 云端部署验收
使用独立 CMLRS 项目和密钥，HTTPS、访问限制、限流、关闭请求体日志，禁止缓存出生资料；默认不开放公开匿名预测。接入代理前需要用户同意数据传输，禁止上传掌纹或面相照片。密钥仅存服务端。CI 使用虚构资料检查 API 与 CLI 输出完全一致，部署后再验证 /health、未授权拒绝及虚构请求。当前仅提交候选代码，未部署、未验证云端接口，不产生付费服务。
传统术数，仅供学习研究，不作人生、医疗、投资决策依据。
