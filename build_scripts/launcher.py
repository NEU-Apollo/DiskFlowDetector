"""py2app 打包入口启动器。

py2app 会把 APP 指定的脚本作为顶层 __main__ 运行。若直接用 src/app.py 作入口，
它内部的包内相对导入（如 from .config import ...）会因脱离 src 包而报
"attempted relative import with no known parent package"。

因此这里作为一个瘦启动器：以「包」的方式导入 src.app 再调用其 main()，
相对导入即可正常解析。开发模式仍照常使用 `python -m src.app`，不受影响。
"""

import sys

from src.app import main

if __name__ == "__main__":
    sys.exit(main())
