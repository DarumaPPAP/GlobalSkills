from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]/'skills'
skills=list(root.glob('*/SKILL.md'))
assert skills, 'No skills'
for p in skills:
    s=p.read_text(encoding='utf-8'); parts=s.split('---',2); assert len(parts)==3 and not parts[0].strip()
    assert re.search(r'^name: '+re.escape(p.parent.name)+r'$',parts[1],re.M)
    assert re.search(r'^description: .+',parts[1],re.M)
    for rel in re.findall(r'`(references/[^\x60]+\.md)`',s): assert (p.parent/rel).is_file(),rel
print('PASS: basic frontmatter and referenced Markdown files (not full Agent Skills conformance)')
