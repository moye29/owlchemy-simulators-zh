#!/usr/bin/env python3
"""Job Simulator 气泡台词汉化补丁（改数据路线）。

把日语字幕库（CaptionLibraryData-ja-JP / InfiniteOvertimeCaptionLibrary-ja-JP）
里的台词按 ja_to_zh.json 映射原地等长替换为中文：中文 UTF-8 字节数不超过
原日语字节数，尾部补 ASCII 空格，长度前缀与文件大小不变。
游戏里把字幕语言切到「日本語」即可看到中文气泡台词。

用法：
    python apply_bubble_patch.py [resources.assets 路径]

不给路径时默认找脚本同目录的 resources.assets。首次运行会把原文件备份为
同目录下的 resources.assets.orig（已存在则不覆盖）。重复运行是安全的：
已打过的槽位会被识别并跳过。对不上原文的槽位会报错计数，不会静默跳过。

仅适用于 Steam PC 版 Job Simulator 的 JobSimulator_Data/resources.assets
（文件大小 76,839,488 字节）。需要你拥有正版游戏；本脚本不包含任何游戏数据。
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPPING = HERE / "ja_to_zh.json"


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "resources.assets"
    if not target.is_file():
        print(f"找不到目标文件：{target}")
        return 1
    doc = json.loads(MAPPING.read_text(encoding="utf-8"))
    entries = doc["entries"]

    data = bytearray(target.read_bytes())
    if len(data) != doc["target_size"]:
        print(f"文件大小不符：期望 {doc['target_size']}，实际 {len(data)}。"
              "版本不对，已中止，未做任何修改。")
        return 1

    backup = target.with_name(target.name + ".orig")
    if not backup.exists():
        shutil.copy2(target, backup)
        print(f"已备份原文件：{backup}")

    applied = already = 0
    errors = []
    for e in entries:
        off, ln = e["offset"], e["length"]
        ja_b = e["ja"].encode("utf-8")
        zh_b = e["zh"].encode("utf-8")
        if len(ja_b) != ln or len(zh_b) > ln:
            errors.append((e, "映射条目字节数异常"))
            continue
        padded = zh_b + b" " * (ln - len(zh_b))
        cur = bytes(data[off:off + ln])
        if cur == ja_b:
            data[off:off + ln] = padded
            applied += 1
        elif cur == padded:
            already += 1
        else:
            errors.append((e, "槽位内容与日语原文不符"))

    print(f"映射条目 {len(entries)}：新应用 {applied}，已是中文 {already}，"
          f"异常 {len(errors)}")
    for e, why in errors[:20]:
        print(f"  异常 {e['object']}|条目{e['index']}|{e['slot']}：{why}")
    if errors:
        print("存在异常槽位，未写入文件。请确认游戏版本与映射一致。")
        return 1

    if applied:
        target.write_bytes(bytes(data))
        assert target.stat().st_size == doc["target_size"]
        print(f"已写入 {target}（大小不变：{doc['target_size']} 字节）")
    else:
        print("没有需要写入的变更（补丁此前已完整应用）。")
    print("进游戏后把字幕语言切到「日本語」，气泡台词即为中文。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
