import xml.etree.ElementTree as ET
import os, py_compile, zipfile
here = os.path.dirname(os.path.abspath(__file__)); src = os.path.join(here, 'src')
out = os.path.join(here, 'Quick_start_platoon_%s.wotmod' % ET.parse(os.path.join(src, 'meta.xml')).findtext('version'))
assert ET.parse(os.path.join(src, 'meta.xml')).findtext('id') == 'daniel.platoon_quick_ready'
z = zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED)
z.write(os.path.join(src, 'meta.xml'), 'meta.xml')
for root, dirs, files in os.walk(os.path.join(src, 'res')):
    dirs.sort(); rel = os.path.relpath(root, src).replace(os.sep, '/')
    z.writestr(zipfile.ZipInfo(rel + '/'), '')
    for n in sorted(files):
        p = os.path.join(root, n)
        if n.endswith('.py'):
            py_compile.compile(p, p + 'c', rel + '/' + n, doraise=True)
            z.write(p + 'c', rel + '/' + n + 'c'); os.remove(p + 'c')
        elif n.endswith(('.png', '.swf', '.txt')):
            z.write(p, rel + '/' + n)
z.close(); print out
