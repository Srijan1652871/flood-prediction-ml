import os

def dir_size_mb(path):
    total = 0
    for dp, dn, filenames in os.walk(path):
        for f in filenames:
            fp = os.path.join(dp, f)
            if os.path.exists(fp):
                total += os.path.getsize(fp)
    return total / 1024 / 1024

print('=== FILES EXCEEDING 100MB (GitHub hard limit) ===')
for dirpath, dirnames, filenames in os.walk('data'):
    for f in filenames:
        fp = os.path.join(dirpath, f)
        size = os.path.getsize(fp) / 1024 / 1024
        if size > 50:
            flag = '[EXCEEDS 100MB LIMIT]' if size > 100 else '[WARNING >50MB]'
            print(f'  {flag} {fp}: {size:.1f} MB')

print()
print('=== TOTAL SIZES ===')
for d in ['data/terrain', 'data/risk_algorithm/rainfall', 'data/map_data',
          'data/proneness_algorithm', 'data/image_processing', 'data/projections', 'models']:
    if os.path.isdir(d):
        print(f'  {d}: {dir_size_mb(d):.1f} MB')
print(f'  TOTAL data: {dir_size_mb("data"):.1f} MB')
print(f'  TOTAL models: {dir_size_mb("models"):.1f} MB')
