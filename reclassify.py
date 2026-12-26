import json
import re
from pathlib import Path

HERE = Path(__file__).parent
rm = json.loads((HERE / 'route_map.json').read_text(encoding='utf-8'))
d = open(r'D:\LBEX全剧情分支V1.0\branches.txt', 'rb').read().decode('gbk', 'ignore').splitlines()


def lab(h):
    if 'RF线' in h or h in ('修学旅行', '最后的梦', 'Epilogue'):
        return 'RF线'
    if '沙耶线' in h or h == '彩' or '学园革命线' in h:
        return '沙耶线'
    if '小毬线' in h:
        return '小毬线'
    if '佐佐美线' in h:
        return '佐佐美线'
    if '铃线' in h:
        return '铃线'
    if '找猫' in h:
        return '叶留佳线'
    if '叶留佳' in h:
        return '叶留佳线'
    if '佳奈多' in h:
        return '佳奈多线'
    if '库特' in h:
        return '库特线'
    if '来谷' in h:
        return '来谷线'
    if '美鱼' in h:
        return '美鱼线'
    if h.startswith('5月'):
        return '共通线'
    return '其他/短篇'


changed = 0
for l in d:
    m = re.match(r'^\[seen(\d+)-(.+?)\]', l)
    if not m:
        continue
    nm = 'SEEN%04d' % int(m.group(1))
    h = m.group(2).strip()
    if nm in rm:
        nl = lab(h)
        if rm[nm] != nl:
            rm[nm] = nl
            changed += 1
    else:
        print('not in route_map:', nm, h)

(HERE / 'route_map.json').write_text(json.dumps(rm, ensure_ascii=False, indent=0), encoding='utf-8')
from collections import Counter
print('changed', changed, Counter(rm.values()).most_common())
