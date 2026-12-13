# Configuration file for the Sphinx documentation builder.

import os
import sys
sys.setrecursionlimit(5000)

# -- Project information -----------------------------------------------------
project = 'Nhut Nguyen'
copyright = '2026, Nhut Nguyen'
author = 'Nhut Nguyen'
release = '1.0'

# -- General configuration ---------------------------------------------------
extensions = [
    'myst_parser',
    'sphinx_design',
    'sphinx.ext.todo',
    'sphinx.ext.viewcode',
    'sphinx_copybutton',
]

# -- Options for sphinx-copybutton -------------------------------------------
copybutton_prompt_text = r">>> |\.\.\. |\$ |# "
copybutton_prompt_is_regexp = True
copybutton_remove_prompts = True
copybutton_only_copy_prompt_lines = True
copybutton_line_continuation_character = "\\"

templates_path = ['_templates']
exclude_patterns = [
    'build', '_build', 'Thumbs.db', '.DS_Store',
    'headline/**', 'topics/**',
    'projects/project_alpha.rst', 'projects/project_beta.rst',
]

myst_enable_extensions = [
    'colon_fence',
    'deflist',
    'fieldlist',
    'html_admonition',
    'html_image',
    'linkify',
    'replacements',
    'smartquotes',
    'strikethrough',
    'substitution',
    'tasklist',
]

# -- Options for HTML output -------------------------------------------------
html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['custom.css']

html_title = 'Nhut Nguyen'

html_theme_options = {
    'light_css_variables': {
        'color-brand-primary': '#0066cc',
        'color-brand-content': '#0066cc',
    },
    'dark_css_variables': {
        'color-brand-primary': '#00aaff',
        'color-brand-content': '#00aaff',
    },
    'sidebar_hide_name': True,
    'navigation_with_keys': True,
}

suppress_warnings = ['myst.header']