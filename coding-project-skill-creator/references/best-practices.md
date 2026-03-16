# AI/ML 编码最佳实践

本文档整合了 AI/ML 项目的核心编码原则和最佳实践。

## 目录

- [代码组织](#代码组织)
- [配置管理](#配置管理)
- [大规模处理](#大规模处理)
- [API 调用](#api-调用)
- [可复现性](#可复现性)
- [常见陷阱](#常见陷阱)

---

## 代码组织

### 项目结构

```
project/
├── configs/            # 配置文件
│   ├── train.yaml
│   └── inference.yaml
├── data/               # 数据目录
│   ├── raw/            # 原始数据
│   └── processed/      # 处理后数据
├── src/                # 源代码
│   ├── data/           # 数据处理模块
│   │   ├── __init__.py
│   │   ├── loader.py
│   │   └── processor.py
│   ├── models/         # 模型模块
│   │   ├── __init__.py
│   │   └── model.py
│   └── utils/          # 工具函数
│       ├── __init__.py
│       └── logger.py
├── scripts/            # 运行脚本
│   ├── train.py
│   ├── inference.py
│   └── preprocess.py
├── outputs/            # 输出结果
│   ├── checkpoints/
│   └── logs/
├── requirements.txt
└── README.md
```

### 模块分离原则

```python
# 好: 配置与代码分离
config = load_config("configs/train.yaml")
model = build_model(config.model)
trainer = Trainer(model, config.training)

# 差: 硬编码配置
model = Model(hidden_size=768, num_layers=12)  # 难以修改
```

---

## 配置管理

### YAML 配置文件

```yaml
# configs/train.yaml
model:
  name: "bert-base"
  hidden_size: 768
  num_layers: 12

training:
  batch_size: 32
  learning_rate: 2e-5
  num_epochs: 3
  
data:
  train_path: "data/train.jsonl"
  val_path: "data/val.jsonl"

output:
  checkpoint_dir: "outputs/checkpoints"
  log_dir: "outputs/logs"
```

### 配置加载

```python
import yaml
from dataclasses import dataclass
from typing import Optional

@dataclass
class TrainingConfig:
    batch_size: int = 32
    learning_rate: float = 2e-5
    num_epochs: int = 3

def load_config(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)
```

---

## 大规模处理

### 流式处理

```python
# 好: 流式处理，内存友好
def process_large_file(input_path, output_path):
    with open(input_path) as fin, open(output_path, "w") as fout:
        for line in fin:
            item = json.loads(line)
            result = process(item)
            fout.write(json.dumps(result) + "\n")

# 差: 全部加载到内存
def process_large_file_bad(input_path, output_path):
    with open(input_path) as f:
        data = json.load(f)  # 可能 OOM
    results = [process(item) for item in data]
```

### 检查点机制

```python
import os

def process_with_checkpoint(data, output_path, checkpoint_path):
    # 加载检查点
    processed_ids = set()
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path) as f:
            processed_ids = set(line.strip() for line in f)
    
    with open(output_path, "a") as fout, open(checkpoint_path, "a") as fcp:
        for item in data:
            if item["id"] in processed_ids:
                continue  # 跳过已处理
            
            result = process(item)
            fout.write(json.dumps(result) + "\n")
            fcp.write(item["id"] + "\n")
            fcp.flush()  # 立即写入
```

### 进度监控

```python
from tqdm import tqdm
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_with_progress(data):
    results = []
    for i, item in enumerate(tqdm(data, desc="Processing")):
        result = process(item)
        results.append(result)
        
        if (i + 1) % 1000 == 0:
            logger.info(f"Processed {i+1} items")
    
    return results
```

### 阶段性进度与输出提示（长流程必加）

流程较长的代码（多阶段、耗时 > 1 分钟）**必须**在关键步骤输出进度或状态，避免长时间无输出让用户误以为卡死。

**适用场景**：数据加载、预处理、训练、推理、批量 API 调用、大文件读写。

```python
import logging
from tqdm import tqdm

logger = logging.getLogger(__name__)

def long_pipeline(input_path, output_path):
    # 阶段 1
    logger.info("[1/4] Loading data...")
    data = load_data(input_path)
    logger.info(f"  Loaded {len(data)} items")
    
    # 阶段 2
    logger.info("[2/4] Preprocessing...")
    processed = []
    for item in tqdm(data, desc="Preprocess"):
        processed.append(preprocess(item))
    
    # 阶段 3
    logger.info("[3/4] Running model...")
    results = []
    for i in tqdm(range(0, len(processed), batch_size), desc="Inference"):
        batch = processed[i:i+batch_size]
        results.extend(model(batch))
    
    # 阶段 4
    logger.info("[4/4] Saving results...")
    save_results(results, output_path)
    logger.info("Done.")
```

**推荐方式**：
- 循环内：`tqdm` 进度条
- 阶段切换：`logging.info` 或 `print` 带步骤编号（如 `[1/4]`）
- 关键节点：输出数量、耗时、错误数等摘要

---

## API 调用

### 异步并发

```python
import asyncio
from tqdm.asyncio import tqdm

async def call_api_batch(items, call_fn, concurrency=10):
    semaphore = asyncio.Semaphore(concurrency)
    
    async def call_with_semaphore(item):
        async with semaphore:
            return await call_fn(item)
    
    tasks = [call_with_semaphore(item) for item in items]
    return await tqdm.gather(*tasks, desc="API calls")
```

### 速率限制

```python
import asyncio
import time

class RateLimiter:
    def __init__(self, calls_per_minute: int):
        self.interval = 60.0 / calls_per_minute
        self.last_call = 0
    
    async def wait(self):
        now = time.time()
        wait_time = self.last_call + self.interval - now
        if wait_time > 0:
            await asyncio.sleep(wait_time)
        self.last_call = time.time()

# 使用
limiter = RateLimiter(calls_per_minute=60)

async def call_with_rate_limit(item):
    await limiter.wait()
    return await call_api(item)
```

### 错误处理

```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(min=1, max=10),
    retry=retry_if_exception_type((TimeoutError, ConnectionError))
)
async def call_api_with_retry(item):
    return await call_api(item)
```

---

## 可复现性

### 固定随机种子

```python
import random
import numpy as np
import torch

def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
```

### 记录实验配置

```python
import json
from datetime import datetime

def save_experiment_info(config, output_dir):
    info = {
        "config": config,
        "timestamp": datetime.now().isoformat(),
        "git_commit": get_git_commit(),  # 可选
    }
    with open(f"{output_dir}/experiment_info.json", "w") as f:
        json.dump(info, f, indent=2)
```

---

## 常见陷阱

### 内存泄漏

```python
# 差: GPU 内存泄漏
for batch in dataloader:
    loss = model(batch)
    losses.append(loss)  # loss 保留计算图

# 好: 及时释放
for batch in dataloader:
    loss = model(batch)
    losses.append(loss.item())  # 转为 Python 数值
```

### 数据泄露

```python
# 差: 先处理后划分（数据泄露）
data = normalize(all_data)  # 使用了全部数据的统计量
train, val = split(data)

# 好: 先划分后处理
train, val = split(all_data)
train = normalize(train, fit=True)  # 只用训练集统计量
val = normalize(val, fit=False)     # 使用训练集统计量
```

### 路径问题

```python
from pathlib import Path

# 好: 使用 Path，跨平台兼容
data_path = Path("data") / "train.jsonl"

# 差: 字符串拼接
data_path = "data\\" + "train.jsonl"  # Windows 专用
```
