"""必须先于 deepeval 导入：deepeval 导入时会读取 CWD 的 .env（DEF-AI-004）。"""

import os

os.environ.setdefault("DEEPEVAL_DISABLE_DOTENV", "1")
