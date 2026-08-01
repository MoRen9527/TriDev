# TriDev 项目模板

本目录存放 `project_scaffold` CLI 使用的可复用模板文件。

## 当前状态

模板当前直接内联在 `project_scaffold.py` 的 `SIX_LAYER_FILES` 和 `EXTRA_ROOT_FILES`
字典中。未来迭代可将模板抽取到此目录的独立文件中，支持：

- `.jinja2` — Jinja2 模板（支持条件、循环）
- `.md` — 纯 Markdown 模板（支持 Python `.format()` 键替换）

## 文件清单

待迁移的模板：
- `project.template.md`
- `readme.template.md`
- `agents.template.md`
- `product/` — 产品层模板
- `engineering/` — 技术层模板
- `execution/` — 执行层模板
- `registry/` — Registry 层模板
- `workflow/` — Workflow 层模板
- `training/` — Training 层模板

## 使用方式

```python
from tridev.templates import load_template

content = load_template("project.template.md", project_name="MyModule")
```
