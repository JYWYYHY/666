# -*- coding: utf-8 -*-
"""
批量把 mp3 文件 ID3 标签里内嵌的图片转成 JPG 格式
====================================================
用法：
  1. 安装依赖（只需一次）：  pip install mutagen pillow
  2. 把本文件放到 mp3 所在文件夹，双击运行。

可选：把 RECURSIVE 改成 True，会连同子文件夹一起处理。
"""

import io
import sys
from pathlib import Path

# ============ 可选配置 ============
RECURSIVE = True      # True = 连子文件夹里的 mp3 一起处理
JPEG_QUALITY = 95      # 转出来的 JPG 质量（1-95）
# =================================


def pause():
    try:
        input("\n按回车键退出...")
    except EOFError:
        pass


try:
    from mutagen.id3 import ID3, ID3NoHeaderError
    from PIL import Image
except ImportError as e:
    print("缺少依赖：", e)
    print("请先在命令行执行：pip install mutagen pillow")
    pause()
    sys.exit(1)


def script_dir() -> Path:
    if getattr(sys, "frozen", False):          # 被 PyInstaller 打包的情况
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def is_jpeg(data: bytes) -> bool:
    return data[:3] == b"\xff\xd8\xff"


def to_jpeg(data: bytes) -> bytes:
    """把任意图片字节流转成 JPEG 字节流"""
    img = Image.open(io.BytesIO(data))
    img.load()

    # JPEG 不支持透明通道，先铺一层白底
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")

    out = io.BytesIO()
    img.save(out, format="JPEG", quality=JPEG_QUALITY)
    return out.getvalue()


def process_file(path: Path):
    """处理单个 mp3，返回 (是否修改了文件, 说明文字)"""
    try:
        tags = ID3(path)
    except ID3NoHeaderError:
        return False, "没有 ID3 标签，跳过"
    except Exception as e:
        return False, f"读取标签失败：{e}"

    apic_keys = [k for k in tags.keys() if k.startswith("APIC")]
    if not apic_keys:
        return False, "没有内嵌图片"

    changed = False
    notes = []

    for key in apic_keys:
        apic = tags[key]
        data = apic.data or b""
        mime = (apic.mime or "").lower()

        if is_jpeg(data):
            # 数据本来就是 JPG，只是 MIME 标错了，顺手修一下
            if mime not in ("image/jpeg", "image/jpg"):
                apic.mime = "image/jpeg"
                changed = True
                notes.append(f"{key}: MIME 修正为 image/jpeg")
            continue

        try:
            new_data = to_jpeg(data)
        except Exception as e:
            notes.append(f"{key}: 转换失败（{e}）")
            continue

        apic.data = new_data
        apic.mime = "image/jpeg"
        changed = True
        notes.append(
            f"{key}: {mime or '未知格式'} -> image/jpeg"
            f"（{len(data)} -> {len(new_data)} 字节）"
        )

    if not changed:
        return False, "；".join(notes) if notes else "图片已经是 JPG"

    # 尽量保持原来的 ID3v2 版本（3 或 4），免得播放器不认
    try:
        major, minor, _ = tags.version
    except Exception:
        major, minor = 0, 0
    v2_version = minor if (major == 2 and minor in (3, 4)) else 3

    try:
        tags.save(path, v2_version=v2_version)
    except Exception as e:
        return False, f"保存失败：{e}"

    return True, "；".join(notes)


def main():
    root = script_dir()

    try:
        if RECURSIVE:
            files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() == ".mp3"]
        else:
            files = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"]
    except Exception as e:
        print(f"读取目录失败：{e}")
        pause()
        return

    files.sort()

    if not files:
        print(f"这个目录里没有找到 mp3 文件：\n{root}")
        pause()
        return

    print(f"工作目录：{root}")
    print(f"找到 {len(files)} 个 mp3 文件\n")

    ok = 0
    for i, p in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {p.name}")
        changed, msg = process_file(p)
        print(f"    {'[已修改] ' if changed else ''}{msg}")
        if changed:
            ok += 1

    print(f"\n完成：共检查 {len(files)} 个文件，修改了 {ok} 个。")
    pause()


if __name__ == "__main__":
    main()