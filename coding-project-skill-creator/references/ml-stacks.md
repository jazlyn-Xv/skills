# ML 技术栈参考

本文档提供 AI/ML 项目常用技术栈的快速参考。

## 目录

- [PyTorch Lightning (推荐)](#pytorch-lightning-推荐)
- [Wandb 监控 (必须)](#wandb-监控-必须)
- [分布式训练](#分布式训练)
- [HuggingFace Transformers](#huggingface-transformers)
- [大规模数据处理](#大规模数据处理)
- [模型调用](#模型调用)
- [训练数据构造](#训练数据构造)

---

## PyTorch Lightning (推荐)

**训练框架首选**，优点：
- 自动处理训练循环、梯度、设备管理
- 内置分布式支持（DDP、FSDP）
- 原生集成 wandb、tensorboard
- 自动混合精度、梯度累积

### LightningModule 模板

```python
import pytorch_lightning as pl
import torch
import torch.nn as nn

class MyModel(pl.LightningModule):
    def __init__(self, config):
        super().__init__()
        self.save_hyperparameters()  # 自动保存超参数
        self.model = nn.Sequential(...)
        self.loss_fn = nn.CrossEntropyLoss()
    
    def forward(self, x):
        return self.model(x)
    
    def training_step(self, batch, batch_idx):
        x, y = batch
        logits = self(x)
        loss = self.loss_fn(logits, y)
        
        # 自动记录到 wandb
        self.log("train/loss", loss, prog_bar=True)
        self.log("train/acc", accuracy, prog_bar=True)
        return loss
    
    def validation_step(self, batch, batch_idx):
        x, y = batch
        logits = self(x)
        loss = self.loss_fn(logits, y)
        self.log("val/loss", loss, prog_bar=True)
    
    def configure_optimizers(self):
        optimizer = torch.optim.AdamW(self.parameters(), lr=self.hparams.config.lr)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=10)
        return [optimizer], [scheduler]
```

### LightningDataModule 模板

```python
class MyDataModule(pl.LightningDataModule):
    def __init__(self, config):
        super().__init__()
        self.config = config
    
    def prepare_data(self):
        # 下载数据（仅在单进程执行）
        pass
    
    def setup(self, stage=None):
        # 加载数据集（每个进程执行）
        if stage == "fit" or stage is None:
            self.train_dataset = ...
            self.val_dataset = ...
    
    def train_dataloader(self):
        return DataLoader(
            self.train_dataset,
            batch_size=self.config.batch_size,
            shuffle=True,
            num_workers=4,
            pin_memory=True,
        )
    
    def val_dataloader(self):
        return DataLoader(
            self.val_dataset,
            batch_size=self.config.batch_size,
            num_workers=4,
        )
```

---

## Wandb 监控 (必须)

**所有训练任务必须集成 wandb**。

### 基础配置

```python
from pytorch_lightning.loggers import WandbLogger
import wandb

# 初始化 wandb logger
wandb_logger = WandbLogger(
    project="my-project",
    name="experiment-v1",
    config=config,  # 自动记录超参数
)

# Trainer 集成
trainer = pl.Trainer(
    logger=wandb_logger,
    ...
)
```

### 常用日志方法

```python
# 在 LightningModule 中
self.log("train/loss", loss)                    # 标量
self.log_dict({"loss": loss, "acc": acc})       # 多个标量

# 直接使用 wandb
wandb.log({"images": [wandb.Image(img)]})       # 图片
wandb.log({"table": wandb.Table(data=df)})      # 表格
wandb.log({"histogram": wandb.Histogram(arr)})  # 直方图
```

### Callbacks 集成

```python
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping

callbacks = [
    # 自动保存最佳模型
    ModelCheckpoint(
        monitor="val/loss",
        mode="min",
        save_top_k=3,
        filename="{epoch}-{val_loss:.4f}",
    ),
    # 早停
    EarlyStopping(
        monitor="val/loss",
        patience=5,
        mode="min",
    ),
]
```

---

## 分布式训练

### 单机多卡 (DDP)

```python
trainer = pl.Trainer(
    accelerator="gpu",
    devices=4,              # 使用 4 张 GPU
    strategy="ddp",         # 分布式数据并行
    precision="16-mixed",   # 混合精度
)
```

### 多机多卡

```python
trainer = pl.Trainer(
    accelerator="gpu",
    devices=8,              # 每台机器 8 张 GPU
    num_nodes=4,            # 4 台机器
    strategy="ddp",
)

# 启动命令（每台机器执行）
# Node 0: torchrun --nproc_per_node=8 --nnodes=4 --node_rank=0 --master_addr=MASTER_IP train.py
# Node 1: torchrun --nproc_per_node=8 --nnodes=4 --node_rank=1 --master_addr=MASTER_IP train.py
```

### 大模型训练 (FSDP)

```python
from pytorch_lightning.strategies import FSDPStrategy

trainer = pl.Trainer(
    accelerator="gpu",
    devices=8,
    strategy=FSDPStrategy(
        sharding_strategy="FULL_SHARD",
        cpu_offload=True,  # 内存不足时启用
    ),
)
```

### 分布式策略选择

| 策略 | 适用场景 | 内存效率 |
|------|----------|----------|
| DDP | 模型可放入单卡 | 低 |
| FSDP | 大模型，需要分片 | 高 |
| DeepSpeed | 超大模型，ZeRO优化 | 最高 |

---

## HuggingFace Transformers

```python
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

# 加载模型
model = AutoModelForCausalLM.from_pretrained("model_name")
tokenizer = AutoTokenizer.from_pretrained("model_name")

# 微调
training_args = TrainingArguments(
    output_dir="./output",
    per_device_train_batch_size=4,
    gradient_accumulation_steps=4,
    num_train_epochs=3,
    learning_rate=2e-5,
    fp16=True,
    save_strategy="epoch",
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
)
trainer.train()
```

### vLLM 高效推理

```python
from vllm import LLM, SamplingParams

llm = LLM(model="model_name", tensor_parallel_size=2)
sampling_params = SamplingParams(temperature=0.7, max_tokens=512)

prompts = ["Hello, ", "How are you?"]
outputs = llm.generate(prompts, sampling_params)
```

### 分布式训练 (Accelerate)

```python
from accelerate import Accelerator

accelerator = Accelerator()
model, optimizer, dataloader = accelerator.prepare(model, optimizer, dataloader)

for batch in dataloader:
    loss = model(batch)
    accelerator.backward(loss)
    optimizer.step()
    optimizer.zero_grad()
```

---

## 大规模数据处理

### pandas (单机小数据 < 10GB)

```python
import pandas as pd

df = pd.read_json("data.jsonl", lines=True)
df = df[df["score"] > 0.8]  # 过滤
df["processed"] = df["text"].apply(process_fn)  # 处理
df.to_parquet("output.parquet")
```

### Dask (单机大数据 10GB-100GB)

```python
import dask.dataframe as dd

# 延迟计算，不会立即加载到内存
df = dd.read_parquet("data/*.parquet")
df = df[df["score"] > 0.8]
df = df.map_partitions(process_partition)

# 触发计算
df.to_parquet("output/", write_index=False)
```

### Ray Data (分布式 100GB+)

```python
import ray

ray.init()

ds = ray.data.read_parquet("s3://bucket/data/")
ds = ds.filter(lambda x: x["score"] > 0.8)
ds = ds.map(process_fn)
ds.write_parquet("s3://bucket/output/")
```

### 数据格式选择

| 格式 | 适用场景 | 优点 | 缺点 |
|------|----------|------|------|
| JSONL | 文本数据、灵活schema | 可读性好、易调试 | 体积大、读取慢 |
| Parquet | 结构化数据、大规模 | 压缩好、列式读取 | 不可直接查看 |
| HF Dataset | ML训练数据 | 与transformers集成 | 依赖HF生态 |

---

## 模型调用

### 本地模型 (transformers)

```python
from transformers import pipeline

pipe = pipeline("text-generation", model="model_name", device="cuda")
result = pipe("Hello, how are you?", max_new_tokens=100)
```

### OpenAI API

```python
from openai import OpenAI

client = OpenAI(api_key="sk-xxx")

response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello"}],
    temperature=0.7,
)
print(response.choices[0].message.content)
```

### 批量 API 调用 (异步)

```python
import asyncio
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key="sk-xxx")

async def call_api(prompt, semaphore):
    async with semaphore:
        response = await client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

async def batch_call(prompts, concurrency=10):
    semaphore = asyncio.Semaphore(concurrency)
    tasks = [call_api(p, semaphore) for p in prompts]
    return await asyncio.gather(*tasks)

# 使用
results = asyncio.run(batch_call(prompts, concurrency=20))
```

### 重试机制

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
def call_with_retry(prompt):
    return client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
    )
```

---

## 训练数据构造

### 数据格式

**对话格式 (ChatML)**
```json
{"messages": [
  {"role": "system", "content": "You are a helpful assistant."},
  {"role": "user", "content": "Hello"},
  {"role": "assistant", "content": "Hi there!"}
]}
```

**指令格式**
```json
{"instruction": "翻译成英文", "input": "你好", "output": "Hello"}
```

### 数据质量控制

```python
def quality_filter(item):
    # 长度过滤
    if len(item["text"]) < 10 or len(item["text"]) > 10000:
        return False
    # 语言过滤
    if not is_target_language(item["text"]):
        return False
    # 重复过滤
    if is_duplicate(item["text"]):
        return False
    return True

# 应用过滤
filtered_data = [item for item in data if quality_filter(item)]
```

### LLM 辅助标注

```python
LABELING_PROMPT = """
请对以下文本进行分类，返回 JSON 格式：
{{"category": "类别", "confidence": 0.0-1.0}}

文本：{text}
"""

async def label_data(items, client):
    prompts = [LABELING_PROMPT.format(text=item["text"]) for item in items]
    results = await batch_call(prompts)
    
    labeled = []
    for item, result in zip(items, results):
        try:
            label = json.loads(result)
            item["label"] = label
            labeled.append(item)
        except:
            pass  # 解析失败跳过
    return labeled
```

### 数据去重

```python
from datasketch import MinHash, MinHashLSH

def deduplicate(texts, threshold=0.8):
    lsh = MinHashLSH(threshold=threshold, num_perm=128)
    unique_indices = []
    
    for i, text in enumerate(texts):
        mh = MinHash(num_perm=128)
        for word in text.split():
            mh.update(word.encode())
        
        if not lsh.query(mh):
            lsh.insert(str(i), mh)
            unique_indices.append(i)
    
    return unique_indices
```
