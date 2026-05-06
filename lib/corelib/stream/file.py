import filecmp
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

import yaml

_IS_WINDOWS = "win32" in sys.platform


# Visually identical files might be different when generated on different OSs
def files_are_identical(file_path1, file_path2):
    if not os.path.exists(file_path1):
        raise Exception(f"File {file_path1} not found!")
    if not os.path.exists(file_path2):
        raise Exception(f"File {file_path2} not found!")
    filecmp.clear_cache()
    return filecmp.cmp(file_path1, file_path2, shallow=False)


def recreate_folder(folder_path):
    if os.path.exists(folder_path):
        delete_folder(folder_path)
    os.makedirs(folder_path)


"""
Return true if each string in the given lines is part of the correspondent line in the given file

Ex:
lines = ["abc", "123", "xyz"]
file foo.txt:
abc ok 1
123 456
ok xyz

returns true
"""


def file_contains_line_by_line(lines, file_path, start_line=0):
    if not isinstance(lines, list):
        raise Exception("Argument lines should be a list")
    if not os.path.exists(file_path):
        raise Exception(f"File {file_path} not found!")

    with open(file_path, "r") as __file:
        __file_lines = __file.readlines()
    __file_lines_count = len(__file_lines)

    if len(lines) > __file_lines_count:
        raise Exception(f"Param lines is greater than file lines ({__file_lines_count})")

    if (start_line + 1) > __file_lines_count:
        raise Exception(f"Starting line {(start_line + 1)} is greater than file lines ({__file_lines_count})")

    __count = start_line
    for line in lines:
        if line not in __file_lines[__count]:
            print(
                f'Line {__count} with content \n"{line}" \n'
                f"not in file line {__count} with content \n"
                f'"{__file_lines[__count]}"'
            )
            return False
        __count += 1

    return True


def is_folder_empty(folder_path):
    return len(os.listdir(folder_path)) == 0


def delete_folder(folder_path):
    if not _IS_WINDOWS:
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path, ignore_errors=False, onexc=remove_readonly)
    else:  # Windows might take some time to release the lock on a folder or file
        retries = 5
        retries_wait_seconds = 2
        for attempt in range(retries):
            try:
                if os.path.exists(folder_path):
                    shutil.rmtree(folder_path, ignore_errors=False, onerror=remove_readonly)
                return  # Success
            except Exception as e:
                if attempt < retries - 1:
                    print(f"Waiting {retries_wait_seconds}s for Windows to release the lock at folder {folder_path}")
                    time.sleep(retries_wait_seconds)
                else:
                    raise  # Re-raise the last exception


def remove_readonly(func, path, excinfo):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def get_yaml_content_from_file(yaml_file_path):
    with open(yaml_file_path, encoding="utf-8") as yaml_file:
        content = yaml.safe_load(yaml_file.read())
    return content


def get_json_content_from_file(json_file_path):
    with open(json_file_path, encoding="utf-8") as json_file:
        content = json.load(json_file)
    return content


def get_file_content(file_path):
    with open(file_path, encoding="utf-8") as f:
        content = f.read()
    return content


def get_the_most_recent_folder(_src_folder_path):
    src_path = Path(_src_folder_path)

    if not src_path.exists() or not src_path.is_dir():
        raise ValueError(f"The provided path is not valid or not a directory: {_src_folder_path}")

    sub_dirs = [d for d in src_path.iterdir() if d.is_dir()]
    if not sub_dirs:
        raise ValueError(f"No subdirectories found in the specified path: {_src_folder_path}")

    most_recent_folder = max(sub_dirs, key=lambda d: d.stat().st_ctime)

    # Return the name of the most recent folder
    return most_recent_folder.name
