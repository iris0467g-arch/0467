
import torch
import yaml
from model import RawNet

torch.set_printoptions(precision=8, sci_mode=False)

device = "cuda" if torch.cuda.is_available() else "cpu"

with open("model_config_RawNet2.yaml", "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

model = RawNet(config["model"], device).to(device)
model.eval()

# 准备三种不同输入：静音、随机波形、较大振幅的波形
noise = torch.randn(1, 64600, device=device)

x = torch.cat([
    torch.zeros_like(noise),
    noise,
    noise * 3
], dim=0)

with torch.inference_mode():
    logits = model(x)

print("三种输入的原始输出：")
print(logits.cpu())

print(
    "静音与随机波形的最大输出差异：",
    torch.max(torch.abs(logits[0] - logits[1])).item()
)

print(
    "随机波形与放大波形的最大输出差异：",
    torch.max(torch.abs(logits[1] - logits[2])).item()
)
