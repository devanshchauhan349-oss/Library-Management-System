import os

dirs = ['frontend/user', 'frontend/admin', 'frontend']
for d in dirs:
    if not os.path.exists(d):
        continue
    for f in os.listdir(d):
        if not f.endswith('.html'):
            continue
        path = os.path.join(d, f)
        with open(path, 'r', encoding='utf-8') as file:
            content = file.read()
        content = content.replace('../shared/style.css', '/shared/style.css')
        content = content.replace('../shared/app.js', '/shared/app.js')
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)
        print('Fixed: ' + path)

print('All done!')