from PIL import Image, ImageDraw
import os

os.makedirs('icons', exist_ok=True)

sizes = [16, 48, 128, 512]
colors = ['#58a6ff', '#8b5cf6']

for i, size in enumerate(sizes):
    img = Image.new('RGB', (size, size), color='#0d1117')
    draw = ImageDraw.Draw(img)
    margin = size // 8
    color = colors[i % 2]
    draw.rectangle([margin, margin, size-margin, size-margin], outline=color, width=max(1, size // 16))
    img.save(f'icons/icon-{size}.png')
    print(f'✓ Created icon-{size}.png')

print('✅ All icons created successfully!')
