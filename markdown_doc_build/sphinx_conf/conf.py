"""Sphinx configuration wrapper for the Markdown export build."""

import os
import sys


CONF_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(CONF_DIR))
MD_BUILD = os.path.dirname(CONF_DIR)
sys.path.insert(0, MD_BUILD)

old_cwd = os.getcwd()
try:
    os.chdir(ROOT)
    root_conf = os.path.join(ROOT, "conf.py")
    with open(root_conf, encoding="utf-8") as source:
        exec(compile(source.read(), root_conf, "exec"), globals(), globals())
finally:
    os.chdir(old_cwd)

extensions.append("md_ext")
html_static_path = []
html_extra_path = []
html_logo = None
