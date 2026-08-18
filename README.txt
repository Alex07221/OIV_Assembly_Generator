OIV Assembly.xml Generator v8
================================

【使用方法】
直接双击运行 oiv_gen_v8.py 即可（需要系统已安装 Python 3 + tkinter）。
无需安装任何第三方库。

【目录结构】
OIV_Assembly_Generator/
├── oiv_gen_v8.py     主程序，双击运行这个文件
├── lang/              界面语言文件（JSON 格式），每个文件对应一种语言
│   ├── zh.json         简体中文
│   ├── en.json         English
│   ├── fr.json         Français
│   ├── ja.json         日本語
│   ├── ru.json         Русский
│   └── es.json         Español
└── README.txt         本说明文件

请始终保持 oiv_gen_v8.py 和 lang 文件夹在同一目录下（就像本压缩包解压出来的样子），
不要把它们拆开放到不同地方。

【运行时会额外生成】
oiv_gen_log.txt   程序运行日志，出现问题时可通过界面右下角"查看日志"按钮打开，
                  或直接在本文件夹里用记事本打开查看，方便排查问题。

【如何新增一种界面语言】
1. 复制 lang/en.json，重命名为对应的语言代码，例如德语用 de.json
2. 打开该文件，把每一条的值翻译成目标语言（key 本身不要改）
3. 文件开头的 "__display_name__" 是该语言在切换菜单里显示的名字，
   比如 de.json 里可以写 "Deutsch"
4. 保存后重启程序，新语言会自动出现在右上角的语言切换菜单里，
   不需要修改 oiv_gen_v8.py 里的任何代码

如果某条翻译暂时没填，程序会自动用英文文案顶替，不会报错或留空。

【关于 OpenIV Package Format 2.2】
本工具生成的 assembly.xml 严格遵循 OpenIV 官方 2.2 版规范：
https://github.com/OpenIV-Team/OpenIV-PackageFormat/blob/master/specification/versions/2.2.md
