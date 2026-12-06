"""Validate this buildless GitHub Pages project and the complete dataset gallery."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
errors = []
LABEL_KEYS = ('Binding', 'Mathematical_type', 'Mathematical_meanings', 'Same_mathematical_meanings', 'Rationales')


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8'))


def read_jsonl(relative):
    return [json.loads(line) for line in (ROOT / relative).read_text(encoding='utf-8').splitlines()]

class Gallery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.articles = 0
        self.links = set()
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.articles += 1
        if 'id' in attrs:
            self.anchors.add(attrs['id'])
        for key in ['src', 'href']:
            if key not in attrs:
                continue
            value = attrs[key]
            parsed = urlsplit(value)
            if parsed.scheme or parsed.netloc:
                if parsed.scheme != 'https':
                    errors.append('Unexpected external/local scheme: ' + value)
            elif parsed.path:
                if parsed.path.startswith('/'):
                    errors.append('Root-relative link would escape the project URL: ' + value)
                self.links.add(unquote(parsed.path))
            elif parsed.fragment:
                self.links.add('#' + unquote(parsed.fragment))

page = (ROOT / 'index.html').read_text(encoding='utf-8')
gallery = Gallery()
gallery.feed(page)
for target in gallery.links:
    if target.startswith('#'):
        if target[1:] not in gallery.anchors:
            errors.append('Missing anchor: ' + target)
    elif not (ROOT / target).is_file():
        errors.append('Missing linked file: ' + target)

annotations = read_json('annotations.json')
stats = read_json('dataset_stats.json')
release = read_json('sources/SOURCE_REGISTRY.json')['release']
total = len(annotations)
pair_ids = [row['pair_id'] for row in annotations]
if sorted(p.name for p in (ROOT / 'pairs').iterdir() if p.is_dir()) != sorted(pair_ids):
    errors.append('Published pair directories do not match the annotation IDs')
if (ROOT / 'pair_id_map.json').is_file():
    mapping = read_json('pair_id_map.json')
    baseline = stats.get('baseline_version', '').partition(' ')[0]
    if (mapping['to_version'] not in {release, baseline} or list(mapping['old_to_new'].values()) != pair_ids
            or pair_ids != [f'AVP{i:04d}' for i in range(1, total + 1)]):
        errors.append('Pair ID mapping does not match the published release')
archive_count = sum('image_archive' in a[side] for a in annotations for side in ('left', 'right'))
if total != stats['pair_count'] or gallery.articles != total:
    errors.append('Dataset statistics, annotations and displayed pairs disagree')
if page.count('<h3>Rationales</h3>') != total:
    errors.append('Expected one rationale per pair')
if page.count('<b>Mathematical type</b>') != total or page.count('<b>Binding</b>') != total:
    errors.append('Expected binding and category labels for every displayed pair')
if {a['schema_version'] for a in annotations} != {release} or stats['schema_version'] != release:
    errors.append('Release metadata disagrees with the dataset')
if read_jsonl('manifest.jsonl') != annotations:
    errors.append('Manifest does not match published annotations')
if read_jsonl('labels.jsonl') != [{'pair_id': a['pair_id'], 'label': a['label']} for a in annotations]:
    errors.append('Reference labels export does not match published annotations')
inputs = read_jsonl('evaluation_inputs.jsonl')
expected_inputs = [
    {'pair_id': a['pair_id'], 'images': [a[s].get('image_archive') or a[s]['image_path'] for s in ('left', 'right')],
     'prompt': a['prompt']} for a in annotations
]
if inputs != expected_inputs:
    errors.append('Model inputs do not match the published prompts and source images')
if page.count('original image ↗') != 2 * total - archive_count or page.count('official archive ↗') != archive_count:
    errors.append('Unexpected count of original-image or source-archive links')
for annotation in annotations:
    pair_id = annotation['pair_id']
    folder = Path('pairs') / pair_id
    label = read_json(folder / 'labels.json')
    if (annotation['label'] != label or read_json(folder / 'label.json') != label
            or tuple(label) != LABEL_KEYS or any(type(value) is not str for value in label.values())):
        errors.append(pair_id + ': label mismatch')
    prompt = read_json(folder / 'prompt.json')
    target = annotation['target']['visual_information']
    if (set(prompt) != {'System_prompt', 'Shared_or_similar_visual_information'}
            or prompt['Shared_or_similar_visual_information'] != target
            or annotation['prompt'] != f"{prompt['System_prompt']}\n\nShared or similar visual feature: {target}"
            or read_json(folder / 'annotation.json') != annotation):
        errors.append(pair_id + ': prompt or annotation mismatch')
    for side in ['left', 'right']:
        entity = annotation[side]
        archive = entity.get('image_archive')
        if archive:
            if (entity['image_path'] is not None or archive['member'] != entity['original_relative_path']
                    or archive['start'] < 0 or archive['length'] <= 0 or archive['method'] not in (0, 8)):
                errors.append(pair_id + ': invalid source archive reference, ' + side)
            if any((ROOT / 'pairs' / pair_id).glob(f'{side}.*')) or (ROOT / 'pairs' / pair_id / 'preview.jpg').exists():
                errors.append(pair_id + ': archive-hosted image copied to the site, ' + side)
            continue
        image = ROOT / entity['image_path']
        if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != entity['sha256']:
            errors.append(pair_id + ': source-image mismatch, ' + side)
    comparison = (ROOT / 'pairs' / pair_id / 'comparison.md').read_text(encoding='utf-8')
    for name in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', comparison):
        if not (ROOT / 'pairs' / pair_id / name).is_file():
            errors.append(pair_id + ': broken comparison image link')
script = re.search(r'<script>(.*?)</script>', page, re.S).group(1)
syntax = subprocess.run(['node', '--check'], input=script, text=True, capture_output=True)
if syntax.returncode:
    errors.append('Gallery script syntax error: ' + syntax.stderr)
archive_syntax = subprocess.run(['node', '--check', str(ROOT / 'scripts/archive_images.js')], capture_output=True, text=True)
if archive_syntax.returncode:
    errors.append('Source archive script syntax error: ' + archive_syntax.stderr)
if not (ROOT / '.nojekyll').is_file():
    errors.append('Missing .nojekyll')
if (ROOT / '.openai').exists() or (ROOT / 'CNAME').exists():
    errors.append('Unexpected hosting-specific metadata')
if re.search(r'chatgpt\.site|regalscarf14|file:///|[CDE]:[\\/]', page):
    errors.append('Unexpected previous host or local path in the public page')
files = [p for p in ROOT.rglob('*') if p.is_file() and '.git' not in p.relative_to(ROOT).parts]
report = dict(status='passed' if not errors else 'failed',
    pair_count=len(annotations), gallery_articles=gallery.articles,
    local_original_images_verified=2 * total - archive_count, archive_image_references=archive_count,
    local_html_targets=len(gallery.links),
    files=len(files), total_bytes=sum(p.stat().st_size for p in files),
    javascript_syntax='passed' if not (syntax.returncode or archive_syntax.returncode) else 'failed', errors=errors)
print(json.dumps(report, indent=2))
if errors:
    raise SystemExit(1)
