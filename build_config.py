# -*- coding: utf-8 -*-
"""graph-fracture 的构建配置（引擎见 _series/tools/bookkit/book.py）。"""

ROOT_NAME = 'graph-fracture'

FRONT = [
    ('题记', 'front_epigraph.html', 'epigraph'),
    ('导论\u3000两本账，一张图', 'front_introduction.html', 'intro'),
    ('怎么读这本书：两条轨，三条路线', 'front_quickstart.html', 'quickstart'),
    ('五个人，五张脸（故事轨）', 'front_cast.html', 'cast'),
    ('术语与符号', 'front_terms.html', 'terms'),
    ('路线图', 'front_roadmap.html', 'roadmap'),
    ('图表速查', 'front_figures.html', 'figures'),
    ('两书对偶', 'front_dual.html', 'dual'),
]

BACK = [
    ('结论', 'back_conclusion.html', 'conclusion'),
    ('证据矩阵', 'back_matrix.html', 'matrix'),
    ('术语表', 'back_glossary.html', 'glossary'),
    ('主题索引', 'back_index.html', 'termindex'),
    ('附录 A\u3000形式化与证明', 'appendix_a.html', 'apxA'),
    ('附录 B\u3000数据与复现', 'appendix_b.html', 'apxB'),
    ('附录 C\u3000协议与稳健性', 'appendix_c.html', 'apxC'),
    ('附录 D\u3000可证伪登记簿', 'appendix_d.html', 'apxD'),
    ('附录 E\u3000工具与清单', 'appendix_e.html', 'apxE'),
    ('附录 F\u3000否证线总表', 'appendix_f.html', 'apxF'),
    ('参考文献与来源', 'back_references.html', 'references'),
    ('阅读指南', 'back_guide.html', 'guide'),
    ('本系列', 'back_series.html', 'series'),
    ('后记', 'back_postscript.html', 'postscript'),
]

# 特性开关：默认全关；打开即改变版式，改前先量页数
MERGE_PARAGRAPHS = False
FORMULA_LAB = True
FLOW_TABLES = True
PART_ART = True
EXTRA_TERMS = True

# 引擎读取的键名（小写）
merge_paragraphs = False
formula_lab = FORMULA_LAB
flow_tables = FLOW_TABLES
part_art = PART_ART
extra_terms = EXTRA_TERMS
inject_titles = False
front = FRONT
back = BACK
