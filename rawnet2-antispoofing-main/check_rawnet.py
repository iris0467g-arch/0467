
import torch
import yaml
from model import RawNet

# 1. 读取 RawNet2 的配置文件
with open("model_config_RawNet2.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

# 2. 检查运行设备
device = "cuda" if torch.cuda.is_available() else "cpu"
print("运行设备：", device)

if device == "cuda":
    print("显卡名称：", torch.cuda.get_device_name(0))

# 3. 创建 RawNet2 模型
model = RawNet(config["model"], device)
model = model.to(device)
model.eval()

# 4. 查看模型参数量
params = sum(p.numel() for p in model.parameters())
print("模型参数量：", f"{params:,}")

# 5. 创建两条模拟语音波形
# 注意：这里是随机数据，不是真实语音
x = torch.randn(2, 64600, device=device)

print("输入形状：", tuple(x.shape))

# 6. 执行前向计算
with torch.inference_mode():
    logits = model(x)
    probs = torch.softmax(logits, dim=1)

print("输出形状：", tuple(logits.shape))
print("模型原始输出：")
print(logits.cpu())

print("归一化后的输出分数：")
print(probs.cpu())

print("测试结束")
