import os, re

path = os.path.join(r'e:\Appointment booking system', 'templates', 'admin', 'user_detail.html')
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix all split {{ ... }} tags (across lines)
def fix_split_tags(text):
    pattern = r'\{\{([^}]*?)\s*\r?\n\s*\}\}'
    def replacer(m):
        inner = ' '.join(m.group(1).split())
        return '{{ ' + inner + ' }}'
    while re.search(pattern, text):
        text = re.sub(pattern, replacer, text)
    return text

content = fix_split_tags(content)

with open(path, 'w', encoding='utf-8', newline='') as f:
    f.write(content)

# Verify
with open(path, 'r', encoding='utf-8') as f:
    verify = f.read()

for i, line in enumerate(verify.split('\n'), 1):
    if '{{' in line and '}}' not in line and '{%' not in line:
        print(f"WARNING: Line {i} still has split tag: {line.strip()[:80]}")
    
print("Fix complete")
