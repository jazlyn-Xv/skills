#!/usr/bin/env python3
"""
ML Project Initializer - Creates a new ML project from template

Usage:
    init_project.py <project-name> --path <path> [--type <type>]

Examples:
    init_project.py my-training-project --path ./projects
    init_project.py data-pipeline --path ./projects --type data
    init_project.py inference-service --path ./projects --type inference
"""

import sys
import os
from pathlib import Path

# Project types
PROJECT_TYPES = {
    "training": "模型训练项目",
    "inference": "推理服务项目",
    "data": "数据处理项目",
    "full": "完整ML项目（包含所有模块）",
}

# Directory structure templates
STRUCTURES = {
    "training": [
        "configs/",
        "data/raw/",
        "data/processed/",
        "src/data/",
        "src/models/",
        "src/utils/",
        "scripts/",
        "outputs/checkpoints/",
        "outputs/logs/",
    ],
    "inference": [
        "configs/",
        "src/models/",
        "src/utils/",
        "scripts/",
        "outputs/",
    ],
    "data": [
        "configs/",
        "data/input/",
        "data/output/",
        "src/processors/",
        "src/utils/",
        "scripts/",
    ],
    "full": [
        "configs/",
        "data/raw/",
        "data/processed/",
        "src/data/",
        "src/models/",
        "src/utils/",
        "scripts/",
        "outputs/checkpoints/",
        "outputs/logs/",
    ],
}

# Template files
README_TEMPLATE = """# {project_name}

## 项目说明

[TODO: 描述项目目标和功能]

## 目录结构

```
{structure}
```

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行
python scripts/main.py --config configs/default.yaml
```

## 配置说明

见 `configs/default.yaml`
"""

REQUIREMENTS_TEMPLATE = """# Core
torch>=2.0.0
transformers>=4.30.0
accelerate>=0.20.0

# Data processing
pandas>=2.0.0
datasets>=2.12.0
tqdm>=4.65.0

# Utils
pyyaml>=6.0
tenacity>=8.2.0

# Optional: Distributed
# dask>=2023.5.0
# ray>=2.5.0

# Optional: API
# openai>=1.0.0
# aiohttp>=3.8.0
"""

CONFIG_TEMPLATE = """# Project configuration
project:
  name: "{project_name}"
  seed: 42

# Model settings
model:
  name: "bert-base-uncased"
  # Add model-specific settings here

# Data settings
data:
  train_path: "data/processed/train.jsonl"
  val_path: "data/processed/val.jsonl"
  batch_size: 32

# Training settings (if applicable)
training:
  learning_rate: 2e-5
  num_epochs: 3
  warmup_steps: 100

# Output settings
output:
  checkpoint_dir: "outputs/checkpoints"
  log_dir: "outputs/logs"
"""

MAIN_SCRIPT_TEMPLATE = '''#!/usr/bin/env python3
"""
Main script for {project_name}
"""

import argparse
import yaml
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file."""
    with open(config_path) as f:
        return yaml.safe_load(f)


def main(config: dict):
    """Main function."""
    logger.info(f"Starting {config['project']['name']}")
    
    # TODO: Implement main logic
    pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=str, default="configs/default.yaml")
    args = parser.parse_args()
    
    config = load_config(args.config)
    main(config)
'''

INIT_PY_TEMPLATE = '"""Module initialization."""\n'


def create_project(project_name: str, path: str, project_type: str = "full"):
    """Create a new ML project with the specified structure."""
    project_dir = Path(path).resolve() / project_name
    
    if project_dir.exists():
        print(f"❌ Error: Project directory already exists: {project_dir}")
        return None
    
    try:
        # Create directories
        structure = STRUCTURES.get(project_type, STRUCTURES["full"])
        for dir_path in structure:
            (project_dir / dir_path).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created project directory: {project_dir}")
        
        # Create __init__.py files
        for dir_path in structure:
            if dir_path.startswith("src/"):
                init_file = project_dir / dir_path / "__init__.py"
                init_file.write_text(INIT_PY_TEMPLATE)
        
        # Create src/__init__.py
        src_init = project_dir / "src" / "__init__.py"
        if src_init.parent.exists():
            src_init.write_text(INIT_PY_TEMPLATE)
        
        # Create README.md
        structure_str = "\n".join(structure)
        readme_content = README_TEMPLATE.format(
            project_name=project_name,
            structure=structure_str
        )
        (project_dir / "README.md").write_text(readme_content)
        print("✅ Created README.md")
        
        # Create requirements.txt
        (project_dir / "requirements.txt").write_text(REQUIREMENTS_TEMPLATE)
        print("✅ Created requirements.txt")
        
        # Create config file
        config_content = CONFIG_TEMPLATE.format(project_name=project_name)
        (project_dir / "configs" / "default.yaml").write_text(config_content)
        print("✅ Created configs/default.yaml")
        
        # Create main script
        main_content = MAIN_SCRIPT_TEMPLATE.format(project_name=project_name)
        main_script = project_dir / "scripts" / "main.py"
        main_script.write_text(main_content)
        main_script.chmod(0o755)
        print("✅ Created scripts/main.py")
        
        # Create .gitignore
        gitignore_content = """# Data
data/
*.jsonl
*.parquet
*.csv

# Outputs
outputs/
*.pt
*.bin
*.safetensors

# Python
__pycache__/
*.pyc
.env

# IDE
.vscode/
.idea/
"""
        (project_dir / ".gitignore").write_text(gitignore_content)
        print("✅ Created .gitignore")
        
        print(f"\n✅ Project '{project_name}' initialized at {project_dir}")
        print(f"   Type: {PROJECT_TYPES.get(project_type, 'full')}")
        print("\nNext steps:")
        print("1. cd", project_dir)
        print("2. pip install -r requirements.txt")
        print("3. Edit configs/default.yaml")
        print("4. Implement your logic in scripts/main.py")
        
        return project_dir
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def main():
    if len(sys.argv) < 4 or sys.argv[2] != "--path":
        print("Usage: init_project.py <project-name> --path <path> [--type <type>]")
        print("\nProject types:")
        for key, desc in PROJECT_TYPES.items():
            print(f"  {key}: {desc}")
        print("\nExamples:")
        print("  init_project.py my-project --path ./projects")
        print("  init_project.py my-project --path ./projects --type training")
        sys.exit(1)
    
    project_name = sys.argv[1]
    path = sys.argv[3]
    
    # Parse optional --type argument
    project_type = "full"
    if "--type" in sys.argv:
        type_idx = sys.argv.index("--type")
        if type_idx + 1 < len(sys.argv):
            project_type = sys.argv[type_idx + 1]
    
    print(f"🚀 Initializing ML project: {project_name}")
    print(f"   Location: {path}")
    print(f"   Type: {PROJECT_TYPES.get(project_type, 'full')}\n")
    
    result = create_project(project_name, path, project_type)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
