#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OIV Assembly.xml Generator v8
------------------------------------------------------------------
- 严格遵循 OpenIV Package Format 2.2 规范
  https://github.com/OpenIV-Team/OpenIV-PackageFormat/blob/master/specification/versions/2.2.md
- 单页现代化 UI（3 个 Tab 合并为一屏）
- v7 新增：多语言界面（中文 / English / Français / 日本語 / Русский / Español）
  启动时自动识别系统语言，并可在右上角随时切换（切换时保留已填写的数据）
- v8 新增：PyInstaller 打包为独立 exe 发布，支持 GitHub Releases
- 多归档节点（每个 .rpf 一个 <archive>，子归档正确包裹）
- 归档类型按目标游戏自动限定（Five=RPF7 / IV,EFLC=IMG3,RPF2,RPF3 / Payne=RPF4）
- createIfNotExist 归档属性可在 UI 中编辑
- description 为规范必填项，使用 CDATA 输出；largeDescription / licence 可选，同样使用 CDATA
- author 支持 displayName(必填) / web / actionLink / facebook / twitter / youtube(linkKind)
- 选文件夹自动遍历所有文件；操作类型 add / replace / delete
- 目标路径可编辑，默认源文件名；双击直接修改源文件和目标路径
- 颜色选择器（系统颜色对话框）+ 预设方案
- 自绘居中弹窗（替代 simpledialog，避免部分 Windows 环境下定位错误）
- 文件日志 + 崩溃兜底日志
"""

import os
import sys
import uuid
import traceback
import datetime
import locale
import json


def _application_base_dir():
    """推断"应用所在目录"，兼容 3 种运行场景：
    1. 直接 .py 脚本运行  → os.path.dirname(__file__)
    2. PyInstaller onefile 打包的 exe 运行（sys.frozen=True）  → sys.executable 所在目录
    3. PyInstaller onedir 打包的 exe 运行                      → sys.executable 所在目录
    """
    if getattr(sys, "frozen", False):
        # onefile / onedir 场景：可执行文件所在目录
        return os.path.dirname(os.path.abspath(sys.executable))
    # 脚本场景
    return os.path.dirname(os.path.abspath(__file__))


# ==================== 日志系统（最先初始化，内部日志固定使用中文，便于开发者排查）====================

LOG_PATH = os.path.join(_application_base_dir(), "oiv_gen_log.txt")


def write_log(msg):
    """写入日志文件（追加模式，UTF-8）"""
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{ts}] {msg}\n")
    except Exception:
        pass  # 日志写入失败也不影响主程序


def log_exception(context="未捕获异常"):
    """记录完整异常堆栈到日志"""
    exc_type, exc_val, exc_tb = sys.exc_info()
    tb_lines = traceback.format_exception(exc_type, exc_val, exc_tb)
    write_log(f"===== {context} =====")
    for line in tb_lines:
        write_log(line.rstrip())
    write_log("=" * 50)


write_log("=" * 50)
write_log("OIV Generator v8 启动")
write_log(f"Python: {sys.version}")
write_log(f"可执行文件: {sys.executable}")
write_log(f"工作目录: {os.getcwd()}")
write_log(f"应用路径: {os.path.join(_application_base_dir(), 'OIV-Assembly-Generator.exe' if getattr(sys, 'frozen', False) else 'oiv_gen_v8.py')}")
write_log(f"运行模式: {'PyInstaller frozen exe' if getattr(sys, 'frozen', False) else 'Python script (.py)'}")

for name in ["tkinter.py", "tkinter.pyc", "xml.py", "xml.pyc", "uuid.py", "os.py"]:
    p = os.path.join(_application_base_dir(), name)
    if os.path.exists(p):
        write_log(f"⚠️ 警告：发现可能遮蔽标准库的文件: {p}")

# ==================== 防御性导入 tkinter ====================

write_log("正在导入 tkinter...")
try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, colorchooser, font as tkfont
    tk_file = getattr(tk, '__file__', 'unknown')
    write_log(f"tkinter 导入成功，__file__={tk_file}")
except ImportError as e:
    write_log(f"tkinter 导入失败: {e}")
    log_exception("tkinter ImportError")
    print("=" * 60)
    print("错误：tkinter 未安装或不可用！")
    print(f"详细日志已写入: {LOG_PATH}")
    print("请查看日志文件了解具体原因。")
    print("常见解决：重新安装 Python 并勾选 'tcl/tk and IDLE'")
    print("=" * 60)
    input("按回车退出...")
    sys.exit(1)

if tk is None or not hasattr(tk, 'Tk'):
    write_log("⚠️ tk 为 None 或缺少 Tk 属性")
    log_exception("tk 对象异常")
    print("=" * 60)
    print("错误：tkinter 模块加载异常（tk 为 None）")
    print(f"详细日志已写入: {LOG_PATH}")
    print("可能原因：当前目录存在 tkinter.py 文件遮蔽了标准库")
    print("解决：删除脚本目录下的 tkinter.py / tkinter.pyc")
    print("=" * 60)
    input("按回车退出...")
    sys.exit(1)

write_log("tkinter 验证通过")

write_log("正在导入其他标准库...")
try:
    from xml.dom import minidom
    from xml.etree import ElementTree as ET
    write_log("xml.dom.minidom 和 xml.etree.ElementTree 导入成功")
except ImportError as e:
    write_log(f"xml 导入失败: {e}")
    log_exception("xml ImportError")
    print(f"错误：xml 模块不可用，日志: {LOG_PATH}")
    input("按回车退出...")
    sys.exit(1)

write_log("所有依赖导入完成，开始构建 GUI")


# ==================== OpenIV 2.2 规范常量 ====================

GAME_IDS = ["Five", "IV", "EFLC", "Payne"]
GAME_LABELS = {
    "Five": "Grand Theft Auto V (Five)",
    "IV": "Grand Theft Auto IV (IV)",
    "EFLC": "Episodes from Liberty City (EFLC)",
    "Payne": "Max Payne 3 (Payne)",
}
GAME_ARCHIVE_TYPES = {
    "Five": ["RPF7"],
    "IV": ["IMG3", "RPF2", "RPF3"],
    "EFLC": ["IMG3", "RPF2", "RPF3"],
    "Payne": ["RPF4"],
}
YOUTUBE_LINK_KINDS = ["channel", "user"]
FILE_OPS = ["add", "replace", "delete"]


# ==================== 多语言支持（外部语言文件，可扩展） ====================
# 语言文件位于脚本同级目录下的 lang/ 文件夹，每个语言一个 JSON 文件，
# 文件名（去掉 .json 后缀）即为语言代码，例如：
#     lang/zh.json  lang/en.json  lang/fr.json  lang/ja.json  lang/ru.json  lang/es.json
# 文件内容格式：
#     {
#       "__display_name__": "在语言切换菜单中显示的名称，如 简体中文",
#       "app_title": "...",
#       "field_mod_name": "...",
#       ...
#     }
# 【扩展新语言】只需在 lang/ 目录下新增一个 <代码>.json 文件（可参考已有文件复制翻译），
# 重新启动程序即会自动出现在右上角的语言切换菜单中，完全不需要修改本 .py 文件。
#
# 下面的 _FALLBACK_EN 是内置在脚本里的最后一道英文兜底文案：
# 仅当 lang/ 目录缺失、为空、或语言文件加载失败/缺少某些词条时才会被用到，
# 用来保证程序在极端情况下（例如用户误删了 lang 文件夹）依然能正常启动运行。

PREFERRED_LANG_ORDER = ["zh", "en", "fr", "ja", "ru", "es"]

_FALLBACK_EN = {
    "app_title": "OIV Assembly.xml Generator v8",
    "header_title": "OIV Assembly.xml Generator",
    "header_subtitle": "OpenIV Package Format 2.2 · For mod developers",
    "card_basic_title": "Basic Info",
    "card_basic_subtitle": "Mod name, version and target game",
    "field_mod_name": "Mod Name *",
    "default_mod_name": "My Mod",
    "field_version": "Version *",
    "version_tag_hint": "Tag (optional, e.g. Beta)",
    "field_target_game": "Target Game *",
    "hint_target_game": "Determines which archive types are available (e.g. RPF7 is GTA V only)",
    "card_author_title": "Author Info",
    "card_author_subtitle": "displayName is required by the spec; the rest are optional",
    "field_author_name": "Author Name *",
    "field_author_web": "Website (web)",
    "field_author_action_link": "Action Link (actionLink)",
    "field_author_facebook": "Facebook",
    "field_author_twitter": "Twitter",
    "field_author_youtube": "YouTube account/channel name",
    "field_youtube_kind": "Kind",
    "card_description_title": "Description",
    "card_description_subtitle": "description is required by the spec; it is wrapped in CDATA automatically",
    "field_description": "Description *",
    "field_large_description": "Extended notes (largeDescription, optional — e.g. changelog)",
    "field_licence": "Licence (optional)",
    "card_colors_title": "Installer Appearance Colors",
    "card_colors_subtitle": "Corresponds to the <colors> node in assembly.xml",
    "field_header_bg": "Header Background (headerBackground)",
    "field_icon_bg": "Icon Background (iconBackground)",
    "btn_pick_color": "Pick",
    "check_header_black_text": "Use black title text (useBlackTextColor)",
    "label_presets": "Presets",
    "preset_default_blue": "Default Blue",
    "preset_dark_red": "Dark Red",
    "preset_dark_gold": "Dark Gold",
    "preset_dark_green": "Dark Green",
    "preset_purple": "Purple",
    "preset_black": "Black",
    "preview_text": "  Installer title bar preview  ",
    "card_content_title": "Content / Archive Configuration",
    "card_content_subtitle": "Corresponds to the <content> node; supports nested <archive> elements",
    "btn_add_top_archive": "+ Top Archive",
    "btn_add_child_archive": "+ Child Archive",
    "btn_delete": "Delete",
    "field_archive_path": "Archive Path (path — full in-game path)",
    "btn_browse_folder": "Browse Folder",
    "field_archive_type": "Archive Type (type)",
    "check_create_if_not_exist": "Create automatically if missing",
    "label_file_ops_list": "File Operations (add / replace / delete)",
    "col_source": "Source Path (source)",
    "col_op": "Operation",
    "col_target": "Target Path",
    "btn_add_file": "+ Add File",
    "btn_delete_selected": "Delete Selected",
    "btn_reset_targets": "Reset Target Paths",
    "status_ready": "Ready. Please fill in the basic info and add an archive node.",
    "btn_generate": "Generate assembly.xml",
    "btn_view_log": "View Log",
    "tree_unnamed": "(Unnamed)",
    "dlg_cancel": "Cancel",
    "dlg_confirm": "OK",
    "dlg_add_top_title": "Top-level Archive",
    "dlg_add_top_prompt": "Enter the archive path (e.g. update/update.rpf):",
    "dlg_add_child_title": "Child Archive",
    "dlg_add_child_prompt": "Enter the child archive path:",
    "msg_warning_title": "Warning",
    "msg_select_parent_first": "Please select a parent node first",
    "msg_select_archive_first": "Please select an archive node first",
    "msg_error_title": "Error",
    "msg_success_title": "Success",
    "msg_please_complete": "Please complete the required info",
    "msg_generate_failed": "Generation failed: {error}\n\nSee the log for details:\n{log_path}",
    "msg_save_failed": "Save failed: {error}",
    "msg_saved_to": "Saved to:\n{path}",
    "msg_log_path_title": "Log Location",
    "msg_log_path_body": "Log file location:\n{log_path}",
    "dialog_select_folder": "Select Folder",
    "dialog_select_file": "Select File",
    "dialog_save_assembly": "Save assembly.xml",
    "status_scanned_files": "Scanned {count} file(s)",
    "status_generated_to": "Generated: {path}",
    "err_name_required": "Mod name cannot be empty",
    "err_description_required": "The description is required by the spec and cannot be empty",
    "err_author_required": "Author name (displayName) is required by the spec and cannot be empty",
    "err_no_archives": "Please add at least one archive node or content operation",
    "err_unknown_target": "Unknown target game ID: {target}",
    "err_archive_no_path": "One or more archive nodes are missing a path",
    "err_archive_type_mismatch": "Archive '{path}' has type {type}, which is not valid for target game {target} (allowed: {allowed})"
}


def _lang_search_dirs():
    """依次尝试的语言文件查找目录（越靠后优先级越高，可覆盖前面同名语言）：
    1. 应用所在目录本身 —— 兼容用户把 json 误放在 exe/脚本旁边、没有建 lang 子文件夹的情况
    2. 应用所在目录下的 lang/ 子文件夹 —— 推荐的标准项目结构
    3. 当前工作目录下的 lang/ 子文件夹 —— 兼容从其他路径启动脚本/exe 的情况
    """
    base_dir = _application_base_dir()
    dirs = [
        base_dir,
        os.path.join(base_dir, "lang"),
    ]
    cwd_lang = os.path.join(os.getcwd(), "lang")
    if cwd_lang not in dirs:
        dirs.append(cwd_lang)
    return dirs


def load_languages():
    """依次扫描候选目录，加载所有 *.json 语言文件（详见 _lang_search_dirs 的优先级说明）。

    返回 (translations, display_names)：
      translations[语言代码][文案key] = 文案文本
      display_names[语言代码] = 语言切换菜单中显示的名称
    """
    translations = {}
    display_names = {}
    search_dirs = _lang_search_dirs()
    write_log(f"语言文件查找目录（按优先级从低到高）: {search_dirs}")

    any_dir_found = False
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        any_dir_found = True
        for fname in sorted(os.listdir(d)):
            if not fname.lower().endswith('.json'):
                continue
            code = os.path.splitext(fname)[0].strip()
            if not code:
                continue
            fpath = os.path.join(d, fname)
            try:
                with open(fpath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    raise ValueError("语言文件根节点必须是 JSON 对象 {...}")
                data = dict(data)
                display = data.pop('__display_name__', code)
                if code in translations:
                    write_log(f"语言代码 '{code}' 已存在，将被更高优先级目录中的 {fpath} 覆盖")
                translations[code] = {k: v for k, v in data.items() if isinstance(v, str)}
                display_names[code] = display
                write_log(f"已加载语言文件: {fpath} -> 代码='{code}' 显示名='{display}' 共{len(translations[code])}条")
            except Exception as e:
                write_log(f"⚠️ 语言文件加载失败，已跳过: {fpath} -> {e}")
                log_exception(f"加载语言文件失败: {fpath}")

    if not any_dir_found:
        write_log("⚠️ 未找到任何语言文件目录（将仅使用内置英文兜底文案）")
    elif not translations:
        write_log("⚠️ 找到了目录但未加载到任何有效语言文件（将仅使用内置英文兜底文案）")

    if 'en' not in translations:
        write_log("⚠️ 未加载到外部 en.json，使用内置英文兜底文案作为英语语言包")
        translations['en'] = dict(_FALLBACK_EN)
        display_names.setdefault('en', 'English')
    else:
        # 外部 en.json 中缺失的词条用内置兜底补全，保证英文文案任何情况下都完整
        merged = dict(_FALLBACK_EN)
        merged.update(translations['en'])
        translations['en'] = merged

    write_log(f"语言加载完成，共 {len(translations)} 种语言: {sorted(translations.keys())}")
    return translations, display_names


LANGS, LANG_DISPLAY_NAMES = load_languages()
LANG_NAME_TO_CODE = {v: k for k, v in LANG_DISPLAY_NAMES.items()}


def ordered_lang_codes():
    """语言切换菜单里的显示顺序：常用语言在前，扩展新增的语言按代码排序追加在后面"""
    codes = list(LANGS.keys())
    head = [c for c in PREFERRED_LANG_ORDER if c in codes]
    tail = sorted(c for c in codes if c not in PREFERRED_LANG_ORDER)
    return head + tail


def detect_system_language():
    """识别操作系统当前语言，匹配到已加载的语言文件之一，无法识别时回退英文"""
    available = list(LANGS.keys())
    candidates = []
    try:
        loc = locale.getdefaultlocale()
        if loc and loc[0]:
            candidates.append(loc[0])
    except Exception:
        pass
    try:
        loc2 = locale.getlocale()
        if loc2 and loc2[0]:
            candidates.append(loc2[0])
    except Exception:
        pass
    for env_key in ("LANG", "LANGUAGE", "LC_ALL"):
        v = os.environ.get(env_key)
        if v:
            candidates.append(v)

    for raw in candidates:
        code_str = (raw or "").lower().replace('-', '_')
        for lang_code in sorted(available, key=len, reverse=True):
            if code_str.startswith(lang_code.lower()):
                write_log(f"系统语言识别: 原始值='{raw}' -> 匹配='{lang_code}'")
                return lang_code

    fallback = 'en' if 'en' in available else (sorted(available)[0] if available else 'en')
    write_log(f"系统语言识别失败，回退为: {fallback}")
    return fallback


def t(lang, key, **kwargs):
    """翻译查找：当前语言文件 -> 英语语言文件 -> 内置英文兜底 -> 原始 key"""
    text = LANGS.get(lang, {}).get(key)
    if text is None:
        text = LANGS.get('en', {}).get(key)
    if text is None:
        text = _FALLBACK_EN.get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


# ==================== 核心逻辑 ====================

def scan_folder(folder_path):
    """递归扫描文件夹，返回所有文件的相对路径列表（正斜杠）"""
    write_log(f"扫描文件夹: {folder_path}")
    results = []
    for root, dirs, files in os.walk(folder_path):
        for f in files:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, folder_path).replace('\\', '/')
            results.append(rel)
    write_log(f"扫描完成，共 {len(results)} 个文件")
    return results


def new_file_entry(rel_path):
    """创建文件条目：默认操作 add，目标路径 = 源文件名"""
    return {'source': rel_path, 'target': os.path.basename(rel_path), 'op': 'add'}


def new_archive(path='', type_='RPF7'):
    return {'path': path, 'type': type_, 'create': False, 'files': [], 'children': []}


def _cdata_safe(text):
    """CDATA 区块不能直接包含 ']]>'，需要拆分转义"""
    return (text or '').replace(']]>', ']]]]><![CDATA[>')


def _make_cdata_token(idx):
    return f"@@OIV_CDATA_{idx}@@"


class ValidationError(Exception):
    pass


def generate_assembly(data, archives, lang='en'):
    """生成符合 OpenIV 2.2 规范的 assembly.xml 内容

    data: dict，包含 metadata / colors / target 等字段
    archives: 顶层归档列表（含嵌套 children）
    lang: 用于校验错误信息的界面语言
    """
    write_log("开始生成 assembly.xml...")

    if not data.get('name', '').strip():
        raise ValidationError(t(lang, 'err_name_required'))
    if not data.get('description', '').strip():
        raise ValidationError(t(lang, 'err_description_required'))
    if not data.get('author', '').strip():
        raise ValidationError(t(lang, 'err_author_required'))
    if not archives:
        raise ValidationError(t(lang, 'err_no_archives'))

    target_game = data.get('target', 'Five')
    if target_game not in GAME_IDS:
        raise ValidationError(t(lang, 'err_unknown_target', target=target_game))

    def check_archive(a):
        if not a.get('path', '').strip():
            raise ValidationError(t(lang, 'err_archive_no_path'))
        allowed = GAME_ARCHIVE_TYPES.get(target_game, [])
        if a.get('type') not in allowed:
            raise ValidationError(t(lang, 'err_archive_type_mismatch', path=a['path'],
                                     type=a.get('type'), target=target_game,
                                     allowed=', '.join(allowed)))
        for c in a.get('children', []):
            check_archive(c)

    for a in archives:
        check_archive(a)

    root = ET.Element('package')
    root.set('version', '2.2')
    root.set('id', '{' + str(uuid.uuid4()) + '}')
    root.set('target', target_game)

    cdata_map = {}
    cdata_counter = [0]

    def alloc_cdata(text):
        cdata_counter[0] += 1
        token = _make_cdata_token(cdata_counter[0])
        cdata_map[token] = _cdata_safe(text)
        return token

    # ---- metadata ----
    meta = ET.SubElement(root, 'metadata')
    ET.SubElement(meta, 'name').text = data['name'].strip()

    ver = ET.SubElement(meta, 'version')
    ET.SubElement(ver, 'major').text = str(data.get('ver_major') or '1')
    ET.SubElement(ver, 'minor').text = str(data.get('ver_minor') or '0')
    if data.get('ver_tag', '').strip():
        ET.SubElement(ver, 'tag').text = data['ver_tag'].strip()

    author = ET.SubElement(meta, 'author')
    ET.SubElement(author, 'displayName').text = data['author'].strip()
    if data.get('author_action_link', '').strip():
        ET.SubElement(author, 'actionLink').text = data['author_action_link'].strip()
    if data.get('author_web', '').strip():
        ET.SubElement(author, 'web').text = data['author_web'].strip()
    if data.get('author_facebook', '').strip():
        ET.SubElement(author, 'facebook').text = data['author_facebook'].strip()
    if data.get('author_twitter', '').strip():
        ET.SubElement(author, 'twitter').text = data['author_twitter'].strip()
    if data.get('author_youtube', '').strip():
        yt = ET.SubElement(author, 'youtube')
        yt.set('linkKind', data.get('author_youtube_kind') or 'channel')
        yt.text = data['author_youtube'].strip()

    desc = ET.SubElement(meta, 'description')
    desc.text = alloc_cdata(data['description'])

    if data.get('large_description', '').strip():
        ld = ET.SubElement(meta, 'largeDescription')
        if data.get('large_description_name', '').strip():
            ld.set('displayName', data['large_description_name'].strip())
        ld.text = alloc_cdata(data['large_description'])

    if data.get('licence', '').strip():
        lic = ET.SubElement(meta, 'licence')
        lic.text = alloc_cdata(data['licence'])

    # ---- colors ----
    colors = data.get('colors', {})
    colors_elem = ET.SubElement(root, 'colors')
    hb = ET.SubElement(colors_elem, 'headerBackground')
    hb.set('useBlackTextColor', 'True' if colors.get('header_black_text') else 'False')
    hb.text = colors.get('header_bg', '$FF23366A')
    ib = ET.SubElement(colors_elem, 'iconBackground')
    ib.text = colors.get('icon_bg', '$FF3b5998')

    # ---- content ----
    content = ET.SubElement(root, 'content')

    def build_archive(parent, archive):
        arch = ET.SubElement(parent, 'archive')
        arch.set('path', archive['path'])
        arch.set('createIfNotExist', 'True' if archive.get('create') else 'False')
        arch.set('type', archive.get('type', 'RPF7'))

        for f in archive.get('files', []):
            op = f.get('op', 'add')
            if op == 'delete':
                elem = ET.SubElement(arch, 'delete')
                elem.text = f['target']
            else:
                elem = ET.SubElement(arch, op)
                elem.set('source', f['source'])
                elem.text = f['target']

        for child in archive.get('children', []):
            build_archive(arch, child)

    for arch in archives:
        build_archive(content, arch)

    rough = ET.tostring(root, encoding='unicode')
    parsed = minidom.parseString(rough)
    pretty = parsed.toprettyxml(indent='  ')
    lines = [l for l in pretty.splitlines() if l.strip()]
    lines = [l for l in lines if not l.startswith('<?xml')]
    result = '<?xml version="1.0" encoding="UTF-8"?>\n' + '\n'.join(lines)

    for token, safe_text in cdata_map.items():
        result = result.replace(token, f'<![CDATA[{safe_text}]]>')

    write_log(f"assembly.xml 生成完成，共 {len(lines)} 行")
    return result


# ==================== 视觉样式 ====================

class Theme:
    BG = "#eef1f8"
    CARD = "#ffffff"
    BORDER = "#e2e6ef"
    ACCENT = "#4f6df5"
    ACCENT_HOVER = "#3d5ce0"
    ACCENT_SOFT = "#eaefff"
    TEXT = "#1f2430"
    SUBTEXT = "#75798a"
    DANGER = "#e5484d"
    DANGER_HOVER = "#cf3d42"
    SUCCESS = "#1f9d55"
    HEADER_BG = "#181c2b"
    HEADER_FG = "#ffffff"

    FAMILY = "Segoe UI"
    FAMILY_MONO = "Consolas"

    @classmethod
    def resolve_family(cls):
        try:
            families = set(tkfont.families())
        except Exception:
            families = set()
        for candidate in ["Microsoft YaHei UI", "Microsoft YaHei", "Yu Gothic UI", "Meiryo",
                           "PingFang SC", "Segoe UI", "Helvetica Neue", "Arial"]:
            if candidate in families:
                cls.FAMILY = candidate
                break


def build_style(root):
    Theme.resolve_family()
    style = ttk.Style(root)
    try:
        style.theme_use('clam')
    except Exception:
        pass

    root.configure(bg=Theme.BG)

    style.configure('.', font=(Theme.FAMILY, 10), background=Theme.BG, foreground=Theme.TEXT)

    style.configure('Card.TFrame', background=Theme.CARD)
    style.configure('Bg.TFrame', background=Theme.BG)

    style.configure('CardTitle.TLabel', background=Theme.CARD, foreground=Theme.TEXT,
                     font=(Theme.FAMILY, 12, 'bold'))
    style.configure('CardSub.TLabel', background=Theme.CARD, foreground=Theme.SUBTEXT,
                     font=(Theme.FAMILY, 9))
    style.configure('Field.TLabel', background=Theme.CARD, foreground=Theme.TEXT,
                     font=(Theme.FAMILY, 10))
    style.configure('Header.TLabel', background=Theme.HEADER_BG, foreground=Theme.HEADER_FG,
                     font=(Theme.FAMILY, 15, 'bold'))
    style.configure('HeaderSub.TLabel', background=Theme.HEADER_BG, foreground='#aab0c8',
                     font=(Theme.FAMILY, 9))
    style.configure('Status.TLabel', background='#dfe4f2', foreground=Theme.SUBTEXT,
                     font=(Theme.FAMILY, 9), padding=(10, 6))

    style.configure('Modern.TEntry', fieldbackground='#f7f8fc', foreground=Theme.TEXT,
                     bordercolor=Theme.BORDER, lightcolor=Theme.BORDER, darkcolor=Theme.BORDER,
                     borderwidth=1, relief='solid', padding=6)
    style.map('Modern.TEntry',
              fieldbackground=[('focus', '#ffffff')],
              bordercolor=[('focus', Theme.ACCENT)])

    style.configure('Modern.TCombobox', fieldbackground='#f7f8fc', foreground=Theme.TEXT,
                     bordercolor=Theme.BORDER, arrowsize=12, padding=6)
    style.map('Modern.TCombobox', fieldbackground=[('readonly', '#f7f8fc')])

    style.configure('Lang.TCombobox', fieldbackground=Theme.HEADER_BG, foreground='#ffffff',
                     bordercolor='#333955', arrowsize=11, padding=5)
    style.map('Lang.TCombobox', fieldbackground=[('readonly', '#242a3f')],
              foreground=[('readonly', '#ffffff')])

    style.configure('Modern.TCheckbutton', background=Theme.CARD, foreground=Theme.TEXT,
                     font=(Theme.FAMILY, 10))

    style.configure('Modern.Treeview', background='#ffffff', fieldbackground='#ffffff',
                     foreground=Theme.TEXT, rowheight=26, borderwidth=0, font=(Theme.FAMILY, 10))
    style.configure('Modern.Treeview.Heading', background='#f1f3f9', foreground=Theme.SUBTEXT,
                     font=(Theme.FAMILY, 9, 'bold'), relief='flat', padding=6)
    style.map('Modern.Treeview.Heading', background=[('active', '#e7eaf5')])
    style.map('Modern.Treeview', background=[('selected', Theme.ACCENT_SOFT)],
              foreground=[('selected', Theme.TEXT)])

    style.layout('Modern.Treeview', [('Modern.Treeview.treearea', {'sticky': 'nswe'})])

    style.configure('Vertical.TScrollbar', background='#dfe3ee', troughcolor=Theme.BG,
                     bordercolor=Theme.BG, arrowsize=12, relief='flat')

    return style


class RoundButton(tk.Canvas):
    """轻量“现代扁平按钮”：无第三方依赖，圆角矩形 + hover/press 高亮"""

    KIND_COLORS = {
        'primary': (Theme.ACCENT, Theme.ACCENT_HOVER, '#ffffff'),
        'secondary': ('#eef1f8', '#e2e6f5', Theme.TEXT),
        'danger': (Theme.DANGER, Theme.DANGER_HOVER, '#ffffff'),
        'ghost': (Theme.CARD, '#f1f3f9', Theme.SUBTEXT),
    }

    def __init__(self, parent, text, command=None, kind='secondary', width=None, height=34, radius=9):
        base, hover, fg = self.KIND_COLORS.get(kind, self.KIND_COLORS['secondary'])
        bg_parent = parent['bg'] if isinstance(parent, tk.Frame) else Theme.CARD
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=bg_parent)
        self.command = command
        self.base_color = base
        self.hover_color = hover
        self.fg_color = fg
        self.radius = radius
        self.text = text
        self._font = (Theme.FAMILY, 10, 'bold' if kind == 'primary' else 'normal')
        self._text_width = tkfont.Font(family=Theme.FAMILY, size=10).measure(text)
        self.width = width or (self._text_width + 36)
        self.configure(width=self.width, height=height)
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw(hover=False))
        self.bind("<ButtonRelease-1>", self._on_click)
        self.configure(cursor='hand2')
        self._draw()

    def _round_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                  x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(points, smooth=True, **kwargs)

    def _draw(self, hover=False):
        self.delete('all')
        w = self.winfo_width() or self.width
        h = self.winfo_height() or 34
        color = self.hover_color if hover else self.base_color
        self._round_rect(1, 1, w - 1, h - 1, self.radius, fill=color, outline=color)
        self.create_text(w / 2, h / 2, text=self.text, fill=self.fg_color, font=self._font)

    def _on_click(self, event=None):
        if self.command:
            self.command()

    def set_text(self, text):
        self.text = text
        self._draw()


def card(parent, title=None, subtitle=None, padx=18, pady=16):
    """创建带圆角描边观感的白色卡片容器，返回内部可放置控件的 frame"""
    outer = tk.Frame(parent, bg=Theme.BORDER)
    outer.pack_propagate(True)
    inner = tk.Frame(outer, bg=Theme.CARD)
    inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
    body = tk.Frame(inner, bg=Theme.CARD, padx=padx, pady=pady)
    body.pack(fill=tk.BOTH, expand=True)
    if title:
        ttk.Label(body, text=title, style='CardTitle.TLabel').pack(anchor=tk.W)
        if subtitle:
            ttk.Label(body, text=subtitle, style='CardSub.TLabel').pack(anchor=tk.W, pady=(2, 10))
        else:
            tk.Frame(body, bg=Theme.CARD, height=10).pack()
    return outer, body


def labeled_entry(parent, label, var, width=None, hint=None):
    wrap = tk.Frame(parent, bg=Theme.CARD)
    ttk.Label(wrap, text=label, style='Field.TLabel').pack(anchor=tk.W)
    e = ttk.Entry(wrap, textvariable=var, style='Modern.TEntry', width=width)
    e.pack(fill=tk.X, pady=(4, 0))
    if hint:
        ttk.Label(wrap, text=hint, style='CardSub.TLabel').pack(anchor=tk.W, pady=(2, 0))
    return wrap, e


# ==================== GUI ====================

class App:
    def __init__(self, root):
        write_log("App.__init__ 开始")
        self.root = root
        self.lang = detect_system_language()
        write_log(f"初始界面语言: {self.lang}")

        build_style(root)

        self.archives = []
        self.tree_items = {}
        self.current_archive = None

        self.colors = {
            'header_bg': '$FF23366A',
            'icon_bg': '$FF3b5998',
            'header_black_text': False
        }

        self._init_vars()
        self.root.title(self.t('app_title'))
        self.root.geometry("1280x820")
        self.root.minsize(1080, 680)

        self.setup_ui()
        self.refresh_tree()
        write_log("App.__init__ 完成，GUI 已就绪")

    def t(self, key, **kwargs):
        return t(self.lang, key, **kwargs)

    # ---------------------------------------------------------------
    def _init_vars(self):
        # 仅在首次启动时创建这些数据变量；语言切换重建界面时会复用，不会清空已填写内容
        self.name_var = tk.StringVar(value=self.t('default_mod_name'))
        self.ver_major = tk.StringVar(value="1")
        self.ver_minor = tk.StringVar(value="0")
        self.ver_tag = tk.StringVar(value="")
        self.target_var = tk.StringVar(value="Five")
        self.target_display_var = tk.StringVar(value="Five")

        self.author_var = tk.StringVar()
        self.author_web_var = tk.StringVar()
        self.author_action_var = tk.StringVar()
        self.author_fb_var = tk.StringVar()
        self.author_tw_var = tk.StringVar()
        self.author_yt_var = tk.StringVar()
        self.author_yt_kind = tk.StringVar(value="channel")

        self.header_bg_var = tk.StringVar(value="$FF23366A")
        self.icon_bg_var = tk.StringVar(value="$FF3b5998")
        self.header_black_var = tk.BooleanVar(value=False)

        self.large_desc_name_var = tk.StringVar()

        self.arch_path_var = tk.StringVar()
        self.arch_type_var = tk.StringVar()
        self.arch_create_var = tk.BooleanVar(value=False)

        # 描述类多行文本框在 setup_ui 中创建（tk.Text 无法在无父容器时创建），
        # 用普通变量先保存内容，供语言切换重建界面时回填
        self._desc_cache = ""
        self._large_desc_cache = ""
        self._licence_cache = ""

    # ---------------------------------------------------------------
    def setup_ui(self):
        write_log("开始构建 UI...")
        self._build_header()

        body = tk.Frame(self.root, bg=Theme.BG)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(0, weight=0, minsize=380)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_left_panel(body)
        self._build_right_panel(body)
        self._build_bottom_bar()

        write_log("UI 构建完成")

    # ---- 顶部标题栏（含语言切换）----
    def _build_header(self):
        header = tk.Frame(self.root, bg=Theme.HEADER_BG, height=64)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)
        pad = tk.Frame(header, bg=Theme.HEADER_BG)
        pad.pack(fill=tk.BOTH, expand=True, padx=22, pady=10)

        badge = tk.Canvas(pad, width=40, height=40, highlightthickness=0, bg=Theme.HEADER_BG)
        badge.create_oval(2, 2, 38, 38, fill=Theme.ACCENT, outline="")
        badge.create_text(20, 21, text="OIV", fill="#ffffff", font=(Theme.FAMILY, 9, 'bold'))
        badge.pack(side=tk.LEFT, padx=(0, 12))

        text_wrap = tk.Frame(pad, bg=Theme.HEADER_BG)
        text_wrap.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(text_wrap, text=self.t('header_title'), style='Header.TLabel').pack(anchor=tk.W)
        ttk.Label(text_wrap, text=self.t('header_subtitle'), style='HeaderSub.TLabel').pack(anchor=tk.W)

        # 语言切换（放在右上角）
        lang_wrap = tk.Frame(pad, bg=Theme.HEADER_BG)
        lang_wrap.pack(side=tk.RIGHT)
        self.lang_display_var = tk.StringVar(value=LANG_DISPLAY_NAMES.get(self.lang, self.lang))
        lang_combo = ttk.Combobox(lang_wrap, textvariable=self.lang_display_var, state='readonly',
                                   style='Lang.TCombobox', width=11,
                                   values=[LANG_DISPLAY_NAMES[c] for c in ordered_lang_codes()])
        lang_combo.pack(side=tk.RIGHT)
        lang_combo.bind("<<ComboboxSelected>>", self.on_lang_changed)
        self._lang_combo = lang_combo
        globe = tk.Label(lang_wrap, text="🌐", bg=Theme.HEADER_BG, fg='#ffffff', font=(Theme.FAMILY, 11))
        globe.pack(side=tk.RIGHT, padx=(0, 6))

    # ---- 左侧：元数据 / 作者 / 颜色（可滚动） ----
    def _build_left_panel(self, parent):
        outer = tk.Frame(parent, bg=Theme.BG)
        outer.grid(row=0, column=0, sticky='nsew', padx=(16, 8), pady=16)

        canvas = tk.Canvas(outer, bg=Theme.BG, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient=tk.VERTICAL, command=canvas.yview, style='Vertical.TScrollbar')
        canvas.configure(yscrollcommand=vsb.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        scroll_frame = tk.Frame(canvas, bg=Theme.BG)
        win = canvas.create_window((0, 0), window=scroll_frame, anchor='nw')

        def on_configure(e):
            canvas.configure(scrollregion=canvas.bbox('all'))

        def on_canvas_resize(e):
            canvas.itemconfig(win, width=e.width)

        scroll_frame.bind('<Configure>', on_configure)
        canvas.bind('<Configure>', on_canvas_resize)

        def on_mousewheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units')
        canvas.bind_all('<MouseWheel>', on_mousewheel)

        self._build_basic_card(scroll_frame)
        self._build_author_card(scroll_frame)
        self._build_description_card(scroll_frame)
        self._build_colors_card(scroll_frame)

    def _build_basic_card(self, parent):
        outer, body = card(parent, self.t('card_basic_title'), self.t('card_basic_subtitle'))
        outer.pack(fill=tk.X, pady=(0, 12))

        labeled_entry(body, self.t('field_mod_name'), self.name_var)[0].pack(fill=tk.X, pady=(0, 10))

        ver_wrap = tk.Frame(body, bg=Theme.CARD)
        ver_wrap.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(ver_wrap, text=self.t('field_version'), style='Field.TLabel').pack(anchor=tk.W)
        ver_row = tk.Frame(ver_wrap, bg=Theme.CARD)
        ver_row.pack(fill=tk.X, pady=(4, 0))
        ttk.Entry(ver_row, textvariable=self.ver_major, style='Modern.TEntry', width=5).pack(side=tk.LEFT)
        ttk.Label(ver_row, text=".", style='Field.TLabel').pack(side=tk.LEFT, padx=4)
        ttk.Entry(ver_row, textvariable=self.ver_minor, style='Modern.TEntry', width=5).pack(side=tk.LEFT)
        ttk.Label(ver_row, text=self.t('version_tag_hint'), style='CardSub.TLabel').pack(side=tk.LEFT, padx=(12, 6))
        ttk.Entry(ver_row, textvariable=self.ver_tag, style='Modern.TEntry', width=12).pack(side=tk.LEFT, fill=tk.X, expand=True)

        game_wrap = tk.Frame(body, bg=Theme.CARD)
        game_wrap.pack(fill=tk.X)
        ttk.Label(game_wrap, text=self.t('field_target_game'), style='Field.TLabel').pack(anchor=tk.W)
        game_combo = ttk.Combobox(game_wrap, textvariable=self.target_display_var, state='readonly',
                                   style='Modern.TCombobox',
                                   values=[f"{gid} - {GAME_LABELS[gid]}" for gid in GAME_IDS])
        self.target_display_var.set(f"{self.target_var.get()} - {GAME_LABELS[self.target_var.get()]}")
        game_combo.pack(fill=tk.X, pady=(4, 0))
        game_combo.bind("<<ComboboxSelected>>", self.on_target_changed)
        self._game_combo = game_combo
        ttk.Label(game_wrap, text=self.t('hint_target_game'), style='CardSub.TLabel').pack(anchor=tk.W, pady=(4, 0))

    def _build_author_card(self, parent):
        outer, body = card(parent, self.t('card_author_title'), self.t('card_author_subtitle'))
        outer.pack(fill=tk.X, pady=(0, 12))

        labeled_entry(body, self.t('field_author_name'), self.author_var)[0].pack(fill=tk.X, pady=(0, 10))

        row1 = tk.Frame(body, bg=Theme.CARD)
        row1.pack(fill=tk.X, pady=(0, 10))
        labeled_entry(row1, self.t('field_author_web'), self.author_web_var)[0].pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        labeled_entry(row1, self.t('field_author_action_link'), self.author_action_var)[0].pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

        row2 = tk.Frame(body, bg=Theme.CARD)
        row2.pack(fill=tk.X, pady=(0, 10))
        labeled_entry(row2, self.t('field_author_facebook'), self.author_fb_var)[0].pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        labeled_entry(row2, self.t('field_author_twitter'), self.author_tw_var)[0].pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

        row3 = tk.Frame(body, bg=Theme.CARD)
        row3.pack(fill=tk.X)
        labeled_entry(row3, self.t('field_author_youtube'), self.author_yt_var)[0].pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        yt_kind_wrap = tk.Frame(row3, bg=Theme.CARD)
        yt_kind_wrap.pack(side=tk.LEFT, padx=(6, 0))
        ttk.Label(yt_kind_wrap, text=self.t('field_youtube_kind'), style='Field.TLabel').pack(anchor=tk.W)
        ttk.Combobox(yt_kind_wrap, textvariable=self.author_yt_kind, values=YOUTUBE_LINK_KINDS,
                     state='readonly', style='Modern.TCombobox', width=10).pack(pady=(4, 0))

    def _build_description_card(self, parent):
        outer, body = card(parent, self.t('card_description_title'), self.t('card_description_subtitle'))
        outer.pack(fill=tk.X, pady=(0, 12))

        ttk.Label(body, text=self.t('field_description'), style='Field.TLabel').pack(anchor=tk.W)
        self.desc_text = self._make_text_box(body, height=5)
        self.desc_text.pack(fill=tk.X, pady=(4, 12))
        self.desc_text.set(self._desc_cache)

        ttk.Label(body, text=self.t('field_large_description'), style='Field.TLabel').pack(anchor=tk.W)
        ttk.Entry(body, textvariable=self.large_desc_name_var, style='Modern.TEntry').pack(fill=tk.X, pady=(4, 4))
        self.large_desc_text = self._make_text_box(body, height=4)
        self.large_desc_text.pack(fill=tk.X, pady=(0, 12))
        self.large_desc_text.set(self._large_desc_cache)

        ttk.Label(body, text=self.t('field_licence'), style='Field.TLabel').pack(anchor=tk.W)
        self.licence_text = self._make_text_box(body, height=3)
        self.licence_text.pack(fill=tk.X, pady=(4, 0))
        self.licence_text.set(self._licence_cache)

    def _make_text_box(self, parent, height=4):
        wrap = tk.Frame(parent, bg=Theme.BORDER)
        inner = tk.Frame(wrap, bg='#f7f8fc')
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        txt = tk.Text(inner, height=height, wrap=tk.WORD, bg='#f7f8fc', fg=Theme.TEXT,
                       relief=tk.FLAT, font=(Theme.FAMILY, 10), padx=8, pady=6,
                       insertbackground=Theme.TEXT, highlightthickness=0)
        txt.pack(fill=tk.BOTH, expand=True)
        wrap._text_widget = txt
        wrap.get = lambda: txt.get("1.0", tk.END).rstrip('\n')
        wrap.set = lambda v: (txt.delete("1.0", tk.END), txt.insert("1.0", v or ''))
        return wrap

    def _build_colors_card(self, parent):
        outer, body = card(parent, self.t('card_colors_title'), self.t('card_colors_subtitle'))
        outer.pack(fill=tk.X, pady=(0, 24))

        c1 = tk.Frame(body, bg=Theme.CARD)
        c1.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(c1, text=self.t('field_header_bg'), style='Field.TLabel').pack(anchor=tk.W)
        hb_row = tk.Frame(c1, bg=Theme.CARD)
        hb_row.pack(fill=tk.X, pady=(4, 0))
        ttk.Entry(hb_row, textvariable=self.header_bg_var, style='Modern.TEntry').pack(side=tk.LEFT, fill=tk.X, expand=True)
        RoundButton(hb_row, self.t('btn_pick_color'), command=self.pick_header_color, kind='secondary', width=64, height=30).pack(side=tk.LEFT, padx=(6, 0))

        c2 = tk.Frame(body, bg=Theme.CARD)
        c2.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(c2, text=self.t('field_icon_bg'), style='Field.TLabel').pack(anchor=tk.W)
        ib_row = tk.Frame(c2, bg=Theme.CARD)
        ib_row.pack(fill=tk.X, pady=(4, 0))
        ttk.Entry(ib_row, textvariable=self.icon_bg_var, style='Modern.TEntry').pack(side=tk.LEFT, fill=tk.X, expand=True)
        RoundButton(ib_row, self.t('btn_pick_color'), command=self.pick_icon_color, kind='secondary', width=64, height=30).pack(side=tk.LEFT, padx=(6, 0))

        ttk.Checkbutton(body, text=self.t('check_header_black_text'), variable=self.header_black_var,
                         style='Modern.TCheckbutton', command=self.update_preview).pack(anchor=tk.W, pady=(0, 10))

        ttk.Label(body, text=self.t('label_presets'), style='Field.TLabel').pack(anchor=tk.W, pady=(0, 4))
        preset_frame = tk.Frame(body, bg=Theme.CARD)
        preset_frame.pack(fill=tk.X, pady=(0, 12))
        presets = [
            (self.t('preset_default_blue'), "$FF23366A", "$FF3b5998"),
            (self.t('preset_dark_red'), "$FF8B0000", "$FFDC143C"),
            (self.t('preset_dark_gold'), "$FFB8860B", "$FFDAA520"),
            (self.t('preset_dark_green'), "$FF006400", "$FF228B22"),
            (self.t('preset_purple'), "$FF4B0082", "$FF800080"),
            (self.t('preset_black'), "$FF000000", "$FF1A1A1A"),
        ]
        for i, (name, h, ic) in enumerate(presets):
            row, col = divmod(i, 3)
            b = RoundButton(preset_frame, name, command=lambda h=h, ic=ic: self.apply_preset(h, ic),
                             kind='ghost', width=112, height=30)
            b.grid(row=row, column=col, padx=4, pady=4, sticky='w')

        preview_wrap = tk.Frame(body, bg=Theme.BORDER)
        preview_wrap.pack(fill=tk.X)
        preview_inner = tk.Frame(preview_wrap, bg='#f7f8fc')
        preview_inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        self.preview_label = tk.Label(preview_inner, text=self.t('preview_text'),
                                       font=(Theme.FAMILY, 12, "bold"),
                                       fg="white", bg="#23366A", pady=14)
        self.preview_label.pack(fill=tk.X)
        self.update_preview()

    # ---- 右侧：归档 / 内容配置 ----
    def _build_right_panel(self, parent):
        outer = tk.Frame(parent, bg=Theme.BG)
        outer.grid(row=0, column=1, sticky='nsew', padx=(8, 16), pady=16)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        card_outer, body = card(outer, self.t('card_content_title'), self.t('card_content_subtitle'))
        card_outer.pack(fill=tk.BOTH, expand=True)
        card_outer.pack_propagate(True)

        split = tk.Frame(body, bg=Theme.CARD)
        split.pack(fill=tk.BOTH, expand=True)
        split.columnconfigure(0, weight=0, minsize=260)
        split.columnconfigure(1, weight=1)
        split.rowconfigure(0, weight=1)

        # --- 归档树 ---
        left = tk.Frame(split, bg=Theme.CARD)
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 14))

        tree_wrap = tk.Frame(left, bg=Theme.BORDER)
        tree_wrap.pack(fill=tk.BOTH, expand=True)
        tree_inner = tk.Frame(tree_wrap, bg='#ffffff')
        tree_inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        self.tree = ttk.Treeview(tree_inner, show="tree", style='Modern.Treeview')
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        btn_frame = tk.Frame(left, bg=Theme.CARD)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        RoundButton(btn_frame, self.t('btn_add_top_archive'), command=self.add_top, kind='primary', width=112).pack(side=tk.LEFT, padx=(0, 6))
        RoundButton(btn_frame, self.t('btn_add_child_archive'), command=self.add_child, kind='secondary', width=100).pack(side=tk.LEFT, padx=(0, 6))
        RoundButton(btn_frame, self.t('btn_delete'), command=self.delete_node, kind='danger', width=80).pack(side=tk.LEFT)

        # --- 归档详情 + 文件列表 ---
        right = tk.Frame(split, bg=Theme.CARD)
        right.grid(row=0, column=1, sticky='nsew')
        right.rowconfigure(2, weight=1)
        right.columnconfigure(0, weight=1)

        detail = tk.Frame(right, bg=Theme.CARD)
        detail.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        detail.columnconfigure(0, weight=1)

        path_wrap = tk.Frame(detail, bg=Theme.CARD)
        path_wrap.grid(row=0, column=0, sticky='ew')
        ttk.Label(path_wrap, text=self.t('field_archive_path'), style='Field.TLabel').pack(anchor=tk.W)
        path_row = tk.Frame(path_wrap, bg=Theme.CARD)
        path_row.pack(fill=tk.X, pady=(4, 0))
        self.arch_path_entry = ttk.Entry(path_row, textvariable=self.arch_path_var, style='Modern.TEntry')
        self.arch_path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.arch_path_entry.bind("<FocusOut>", lambda e: self.update_archive_meta())
        self.arch_path_entry.bind("<Return>", lambda e: self.update_archive_meta())
        RoundButton(path_row, self.t('btn_browse_folder'), command=self.browse_folder, kind='secondary', width=104, height=30).pack(side=tk.LEFT)

        meta_row = tk.Frame(detail, bg=Theme.CARD)
        meta_row.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        type_wrap = tk.Frame(meta_row, bg=Theme.CARD)
        type_wrap.pack(side=tk.LEFT)
        ttk.Label(type_wrap, text=self.t('field_archive_type'), style='Field.TLabel').pack(anchor=tk.W)
        self.arch_type_combo = ttk.Combobox(type_wrap, textvariable=self.arch_type_var, state='readonly',
                                             style='Modern.TCombobox', width=12,
                                             values=GAME_ARCHIVE_TYPES[self.target_var.get()])
        self.arch_type_combo.pack(pady=(4, 0))
        self.arch_type_combo.bind("<<ComboboxSelected>>", lambda e: self.update_archive_meta())

        create_wrap = tk.Frame(meta_row, bg=Theme.CARD)
        create_wrap.pack(side=tk.LEFT, padx=(24, 0))
        ttk.Label(create_wrap, text="createIfNotExist", style='Field.TLabel').pack(anchor=tk.W)
        ttk.Checkbutton(create_wrap, text=self.t('check_create_if_not_exist'), variable=self.arch_create_var,
                         style='Modern.TCheckbutton',
                         command=self.update_archive_meta).pack(anchor=tk.W, pady=(4, 0))

        # --- 文件表格 ---
        file_header = tk.Frame(right, bg=Theme.CARD)
        file_header.grid(row=1, column=0, sticky='ew', pady=(4, 6))
        ttk.Label(file_header, text=self.t('label_file_ops_list'), style='Field.TLabel').pack(side=tk.LEFT)

        list_wrap = tk.Frame(right, bg=Theme.BORDER)
        list_wrap.grid(row=2, column=0, sticky='nsew')
        list_inner = tk.Frame(list_wrap, bg='#ffffff')
        list_inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self.file_tree = ttk.Treeview(list_inner, columns=("source", "op", "target"), show="headings",
                                       style='Modern.Treeview')
        self.file_tree.heading("source", text=self.t('col_source'))
        self.file_tree.heading("op", text=self.t('col_op'))
        self.file_tree.heading("target", text=self.t('col_target'))
        self.file_tree.column("source", width=340)
        self.file_tree.column("op", width=90, anchor=tk.CENTER)
        self.file_tree.column("target", width=220)

        vsb = ttk.Scrollbar(list_inner, orient=tk.VERTICAL, command=self.file_tree.yview,
                             style='Vertical.TScrollbar')
        self.file_tree.configure(yscrollcommand=vsb.set)
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.file_tree.bind("<Double-1>", self.on_double_click)
        self.file_tree.bind("<Button-1>", self.on_single_click_op)

        file_btn = tk.Frame(right, bg=Theme.CARD)
        file_btn.grid(row=3, column=0, sticky='ew', pady=(10, 0))
        RoundButton(file_btn, self.t('btn_add_file'), command=self.add_single_file, kind='primary', width=104).pack(side=tk.LEFT, padx=(0, 6))
        RoundButton(file_btn, self.t('btn_delete_selected'), command=self.delete_file, kind='danger', width=104).pack(side=tk.LEFT, padx=(0, 6))
        RoundButton(file_btn, self.t('btn_reset_targets'), command=self.reset_targets, kind='secondary', width=126).pack(side=tk.LEFT)

    # ---- 底部操作栏 ----
    def _build_bottom_bar(self):
        bar = tk.Frame(self.root, bg='#dfe4f2')
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        inner = tk.Frame(bar, bg='#dfe4f2')
        inner.pack(fill=tk.X, padx=16, pady=10)

        self.status = ttk.Label(inner, text=self.t('status_ready'), style='Status.TLabel')
        self.status.pack(side=tk.LEFT, fill=tk.X, expand=True)

        RoundButton(inner, self.t('btn_generate'), command=self.generate, kind='primary', width=190, height=38).pack(side=tk.RIGHT)
        RoundButton(inner, self.t('btn_view_log'), command=self.show_log, kind='ghost', width=100, height=38).pack(side=tk.RIGHT, padx=(0, 10))

    # =================================================================
    # 事件处理
    # =================================================================

    def on_lang_changed(self, event=None):
        disp = self._lang_combo.get()
        code = LANG_NAME_TO_CODE.get(disp)
        if not code or code == self.lang:
            return
        self.set_language(code)

    def set_language(self, code):
        write_log(f"切换界面语言: {self.lang} -> {code}")
        # 重建界面前先把多行文本框内容缓存下来，重建后回填，避免丢失已填写内容
        try:
            self._desc_cache = self.desc_text.get()
            self._large_desc_cache = self.large_desc_text.get()
            self._licence_cache = self.licence_text.get()
        except Exception:
            pass

        self.lang = code
        for w in self.root.winfo_children():
            w.destroy()

        self.root.title(self.t('app_title'))
        self.tree_items = {}
        self.current_archive = None
        self.setup_ui()
        self.refresh_tree()

    def on_target_changed(self, event=None):
        val = self._game_combo.get()
        gid = val.split(' - ')[0] if ' - ' in val else val
        if gid not in GAME_IDS:
            return
        self.target_var.set(gid)
        write_log(f"目标游戏切换为: {gid}")
        allowed = GAME_ARCHIVE_TYPES[gid]
        self.arch_type_combo.configure(values=allowed)
        if self.current_archive and self.current_archive.get('type') not in allowed:
            self.current_archive['type'] = allowed[0]
            self.arch_type_var.set(allowed[0])
            self.update_archive_meta()

    # ---- 颜色相关 ----
    def pick_header_color(self):
        write_log("打开标题栏颜色选择器")
        color = colorchooser.askcolor(title=self.t('field_header_bg'))
        if color and color[1]:
            hex_val = color[1].lstrip('#').upper()
            self.header_bg_var.set(f"$FF{hex_val}")
            self.update_preview()

    def pick_icon_color(self):
        write_log("打开图标背景色选择器")
        color = colorchooser.askcolor(title=self.t('field_icon_bg'))
        if color and color[1]:
            hex_val = color[1].lstrip('#').upper()
            self.icon_bg_var.set(f"$FF{hex_val}")
            self.update_preview()

    def apply_preset(self, h, ic):
        write_log(f"应用颜色预设: header={h} icon={ic}")
        self.header_bg_var.set(h)
        self.icon_bg_var.set(ic)
        self.update_preview()

    def update_preview(self):
        bg = self.header_bg_var.get().strip()
        if bg.startswith('$FF') and len(bg) >= 9:
            rgb = bg[3:]
        elif bg.startswith('#'):
            rgb = bg[1:]
        else:
            rgb = bg
        try:
            self.preview_label.config(bg=f"#{rgb}")
            fg = "black" if self.header_black_var.get() else "white"
            self.preview_label.config(fg=fg)
        except Exception as e:
            write_log(f"update_preview 异常: {e}")

    # ---- 归档树操作 ----
    def refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.tree_items.clear()
        for arch in self.archives:
            self._insert("", arch)

    def _insert(self, parent, arch):
        nid = self.tree.insert(parent, tk.END, text=arch['path'] or self.t('tree_unnamed'), open=True)
        arch['tree_id'] = nid
        self.tree_items[nid] = arch
        for c in arch.get('children', []):
            self._insert(nid, c)

    # ---- 自绘居中弹窗（避免 simpledialog 在部分 Windows 环境下定位到桌面左上角）----
    def ask_text(self, title, prompt, initial=''):
        result = {'value': None}

        dlg = tk.Toplevel(self.root)
        dlg.withdraw()
        dlg.title(title)
        dlg.configure(bg=Theme.CARD)
        dlg.resizable(False, False)
        dlg.transient(self.root)

        wrap = tk.Frame(dlg, bg=Theme.CARD, padx=22, pady=18)
        wrap.pack(fill=tk.BOTH, expand=True)

        ttk.Label(wrap, text=prompt, style='Field.TLabel').pack(anchor=tk.W)
        var = tk.StringVar(value=initial)
        entry = ttk.Entry(wrap, textvariable=var, style='Modern.TEntry', width=42)
        entry.pack(fill=tk.X, pady=(8, 16))

        btn_row = tk.Frame(wrap, bg=Theme.CARD)
        btn_row.pack(fill=tk.X)

        def on_ok():
            result['value'] = var.get()
            dlg.destroy()

        def on_cancel():
            result['value'] = None
            dlg.destroy()

        RoundButton(btn_row, self.t('dlg_cancel'), command=on_cancel, kind='secondary', width=76, height=32).pack(side=tk.RIGHT)
        RoundButton(btn_row, self.t('dlg_confirm'), command=on_ok, kind='primary', width=76, height=32).pack(side=tk.RIGHT, padx=(0, 8))

        dlg.bind("<Return>", lambda e: on_ok())
        dlg.bind("<Escape>", lambda e: on_cancel())
        dlg.protocol("WM_DELETE_WINDOW", on_cancel)

        dlg.update_idletasks()
        w = dlg.winfo_reqwidth()
        h = dlg.winfo_reqheight()
        self.root.update_idletasks()
        px, py = self.root.winfo_rootx(), self.root.winfo_rooty()
        pw, ph = self.root.winfo_width(), self.root.winfo_height()
        x = px + max((pw - w) // 2, 0)
        y = py + max((ph - h) // 3, 0)
        dlg.geometry(f"{w}x{h}+{x}+{y}")
        dlg.deiconify()

        entry.focus_set()
        dlg.grab_set()
        self.root.wait_window(dlg)
        return result['value']

    def add_top(self):
        write_log("添加顶层归档")
        p = self.ask_text(self.t('dlg_add_top_title'), self.t('dlg_add_top_prompt'))
        if p:
            allowed = GAME_ARCHIVE_TYPES[self.target_var.get()]
            a = new_archive(p.strip(), allowed[0])
            self.archives.append(a)
            self.refresh_tree()
            write_log(f"已添加顶层归档: {p.strip()}")

    def add_child(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning(self.t('msg_warning_title'), self.t('msg_select_parent_first'))
            return
        parent = self.tree_items.get(sel[0])
        if not parent:
            return
        p = self.ask_text(self.t('dlg_add_child_title'), self.t('dlg_add_child_prompt'))
        if p:
            allowed = GAME_ARCHIVE_TYPES[self.target_var.get()]
            c = new_archive(p.strip(), allowed[0])
            parent.setdefault('children', []).append(c)
            self.refresh_tree()
            write_log(f"已添加子归档: {p.strip()}")

    def delete_node(self):
        sel = self.tree.selection()
        if not sel:
            return
        a = self.tree_items.get(sel[0])
        if not a:
            return
        for p in self.archives:
            if self._rm(p, a):
                break
        else:
            if a in self.archives:
                self.archives.remove(a)
        self.refresh_tree()
        self.current_archive = None
        self.file_tree.delete(*self.file_tree.get_children())
        write_log("已删除节点")

    def _rm(self, parent, target):
        if target in parent.get('children', []):
            parent['children'].remove(target)
            return True
        for c in parent.get('children', []):
            if self._rm(c, target):
                return True
        return False

    def on_tree_select(self, e):
        sel = self.tree.selection()
        if sel:
            self.current_archive = self.tree_items.get(sel[0])
            if self.current_archive:
                self.arch_path_var.set(self.current_archive.get('path', ''))
                allowed = GAME_ARCHIVE_TYPES[self.target_var.get()]
                self.arch_type_combo.configure(values=allowed)
                cur_type = self.current_archive.get('type', allowed[0])
                if cur_type not in allowed:
                    cur_type = allowed[0]
                    self.current_archive['type'] = cur_type
                self.arch_type_var.set(cur_type)
                self.arch_create_var.set(bool(self.current_archive.get('create')))
                self.refresh_files()

    def update_archive_meta(self):
        if not self.current_archive:
            return
        self.current_archive['path'] = self.arch_path_var.get().strip()
        self.current_archive['type'] = self.arch_type_var.get()
        self.current_archive['create'] = self.arch_create_var.get()
        self.refresh_tree()

    # ---- 文件操作 ----
    def browse_folder(self):
        if not self.current_archive:
            messagebox.showwarning(self.t('msg_warning_title'), self.t('msg_select_archive_first'))
            return
        f = filedialog.askdirectory(title=self.t('dialog_select_folder'))
        if f:
            count = 0
            for rel in scan_folder(f):
                self.current_archive['files'].append(new_file_entry(rel))
                count += 1
            self.refresh_files()
            self.status.config(text=self.t('status_scanned_files', count=count))
            write_log(f"浏览文件夹完成: {count} 个文件")

    def add_single_file(self):
        if not self.current_archive:
            messagebox.showwarning(self.t('msg_warning_title'), self.t('msg_select_archive_first'))
            return
        f = filedialog.askopenfilename(title=self.t('dialog_select_file'))
        if f:
            name = os.path.basename(f)
            self.current_archive['files'].append(new_file_entry(name))
            self.refresh_files()
            write_log(f"添加单个文件: {name}")

    def refresh_files(self):
        self.file_tree.delete(*self.file_tree.get_children())
        if self.current_archive:
            for f in self.current_archive.get('files', []):
                self.file_tree.insert("", tk.END, values=(f['source'], f['op'], f['target']))

    def on_double_click(self, e):
        region = self.file_tree.identify_region(e.x, e.y)
        if region != "cell":
            return
        col = self.file_tree.identify_column(e.x)
        row_id = self.file_tree.identify_row(e.y)
        if not row_id or not self.current_archive:
            return
        if col not in ("#1", "#3"):
            return

        bbox = self.file_tree.bbox(row_id, col)
        if not bbox:
            return
        x, y, w, h = bbox

        values = list(self.file_tree.item(row_id, 'values'))
        idx = 0 if col == "#1" else 2
        entry = ttk.Entry(self.file_tree, width=max(w // 8, 10), style='Modern.TEntry')
        entry.place(x=x, y=y, width=w, height=h)
        entry.insert(0, values[idx])
        entry.focus()

        def commit(evt=None):
            new_val = entry.get().strip()
            if new_val:
                values[idx] = new_val
                self.file_tree.item(row_id, values=values)
                i = self.file_tree.index(row_id)
                if 0 <= i < len(self.current_archive['files']):
                    if col == "#1":
                        self.current_archive['files'][i]['source'] = new_val
                    else:
                        self.current_archive['files'][i]['target'] = new_val
                    write_log(f"编辑文件: col={col} -> {new_val}")
            entry.destroy()

        entry.bind("<Return>", commit)
        entry.bind("<FocusOut>", commit)

    def on_single_click_op(self, e):
        region = self.file_tree.identify_region(e.x, e.y)
        if region != "cell":
            return
        col = self.file_tree.identify_column(e.x)
        row_id = self.file_tree.identify_row(e.y)
        if col != "#2" or not row_id or not self.current_archive:
            return
        self.file_tree.after(150, lambda: self._show_op_menu(row_id))

    def _show_op_menu(self, row_id):
        menu = tk.Menu(self.file_tree, tearoff=0)
        for op in FILE_OPS:
            menu.add_command(label=op, command=lambda o=op, r=row_id: self.set_op(r, o))
        try:
            x = self.file_tree.winfo_pointerx()
            y = self.file_tree.winfo_pointery()
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def set_op(self, row_id, op):
        i = self.file_tree.index(row_id)
        if 0 <= i < len(self.current_archive['files']):
            self.current_archive['files'][i]['op'] = op
            self.refresh_files()
            write_log(f"设置操作: {op}")

    def delete_file(self):
        sel = self.file_tree.selection()
        if not sel or not self.current_archive:
            return
        for s in sel:
            i = self.file_tree.index(s)
            if 0 <= i < len(self.current_archive['files']):
                removed = self.current_archive['files'].pop(i)
                write_log(f"删除文件: {removed['source']}")
        self.refresh_files()

    def reset_targets(self):
        if not self.current_archive:
            return
        for f in self.current_archive['files']:
            f['target'] = os.path.basename(f['source'])
        self.refresh_files()
        write_log("重置所有目标路径为默认")

    # ---- 生成 ----
    def _collect_data(self):
        return {
            'name': self.name_var.get(),
            'ver_major': self.ver_major.get().strip() or '1',
            'ver_minor': self.ver_minor.get().strip() or '0',
            'ver_tag': self.ver_tag.get(),
            'target': self.target_var.get(),
            'author': self.author_var.get(),
            'author_web': self.author_web_var.get(),
            'author_action_link': self.author_action_var.get(),
            'author_facebook': self.author_fb_var.get(),
            'author_twitter': self.author_tw_var.get(),
            'author_youtube': self.author_yt_var.get(),
            'author_youtube_kind': self.author_yt_kind.get(),
            'description': self.desc_text.get(),
            'large_description': self.large_desc_text.get(),
            'large_description_name': self.large_desc_name_var.get(),
            'licence': self.licence_text.get(),
            'colors': {
                'header_bg': self.header_bg_var.get(),
                'icon_bg': self.icon_bg_var.get(),
                'header_black_text': self.header_black_var.get(),
            },
        }

    def generate(self):
        write_log("开始生成流程")
        data = self._collect_data()

        try:
            xml = generate_assembly(data, self.archives, lang=self.lang)
        except ValidationError as e:
            write_log(f"校验失败: {e}")
            messagebox.showwarning(self.t('msg_please_complete'), str(e))
            return
        except Exception as e:
            write_log(f"generate_assembly 异常: {e}")
            log_exception("generate_assembly")
            messagebox.showerror(self.t('msg_error_title'),
                                  self.t('msg_generate_failed', error=e, log_path=LOG_PATH))
            return

        path = filedialog.asksaveasfilename(title=self.t('dialog_save_assembly'),
                                             initialfile="assembly.xml",
                                             filetypes=[("XML", "*.xml")])
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(xml)
                self.status.config(text=self.t('status_generated_to', path=path))
                messagebox.showinfo(self.t('msg_success_title'), self.t('msg_saved_to', path=path))
                write_log(f"文件已保存: {path}")
            except Exception as e:
                write_log(f"保存文件异常: {e}")
                log_exception("保存文件")
                messagebox.showerror(self.t('msg_error_title'), self.t('msg_save_failed', error=e))

    def show_log(self):
        """在系统默认文本编辑器中打开日志"""
        try:
            os.startfile(LOG_PATH)
        except Exception:
            messagebox.showinfo(self.t('msg_log_path_title'), self.t('msg_log_path_body', log_path=LOG_PATH))


# ==================== Main（带全局异常兜底）====================

def main():
    write_log("进入 main()")
    root = None
    try:
        root = tk.Tk()
        write_log("Tk 根窗口创建成功")
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
            write_log("DPI 感知已设置")
        except Exception:
            pass
        app = App(root)
        write_log("App 实例化完成，进入 mainloop")
        root.mainloop()
        write_log("mainloop 正常退出")
    except Exception as e:
        write_log(f"main() 异常: {e}")
        log_exception("main() 未捕获异常")
        try:
            if root is not None:
                messagebox.showerror("Fatal Error / 致命错误",
                                      f"{e}\n\n{LOG_PATH}")
        except Exception:
            pass
        print(f"程序崩溃，日志: {LOG_PATH}")
        print(traceback.format_exc())
        input("按回车退出...")
        sys.exit(1)


if __name__ == '__main__':
    main()
