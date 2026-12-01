"""Refresh only outer README files in already-tested 0.4.11 release ZIPs."""
from pathlib import Path
import hashlib
import json
import re
import zipfile


def refresh(folder):
    source = Path(__file__).resolve().parent
    instructions = (source / 'READ ME FIRST.txt').read_bytes()
    mac_help = (source / 'macos' / '\u5148\u8bfb\u6211.txt').read_bytes()
    for data in (instructions, mac_help):
        assert not re.search(r'[\u3400-\u9fff]', data.decode('utf-8'))
    expected = {
        'Windows-x64': {'1e61e7f46b7305aab89411097ed555c4fb53f18903e233861b17cf253362d886', '393e44fad6e5e6fbc073eeb49ae022ad4f329cfc82ff7c7bebf3fd15d482e26a'},
        'macOS-Apple-Silicon': {'fbeb2ed5519cae1038cede3af4dd5770eb8daa6aaf76a2ff3f738ca612d984ae', '456f538d7a9fda5309fccdbff5289a4053adccf32e01f7d3d7e38356f1e9f2cb'},
        'macOS-Intel': {'556a16b38416832dc60adf73bd3aa4bf117dc22d337c84787c6f4eb6059029fc', '5e6b56c0836892d18f1a0fe9ab0e09894b712574c3731925d562243633f3cf45'},
    }
    original = folder / 'original'
    original.mkdir()
    report = []
    sums = []
    for target, hashes in expected.items():
        name = f'VoteLab-0.4.11-{target}.zip'
        package = folder / name
        assert hashlib.sha256(package.read_bytes()).hexdigest() in hashes, name
        prior = original / name
        package.rename(prior)
        changed = set()
        with zipfile.ZipFile(prior) as src, zipfile.ZipFile(package, 'w') as dst:
            for item in src.infolist():
                old = item.filename
                data = src.read(item)
                if old.startswith('__MACOSX/') and '\u5148\u8bfb\u6211' in old:
                    changed.add(old)
                    continue
                if old.endswith('READ ME FIRST.txt'):
                    assert '/Contents/' not in old and not old.startswith('app/'), old
                    data = instructions
                    changed.add(old)
                elif old.endswith('/\u5148\u8bfb\u6211.txt') or old == '\u5148\u8bfb\u6211.txt':
                    item.filename = old.rsplit('/', 1)[0] + '/MAC FIRST RUN.txt' if '/' in old else 'MAC FIRST RUN.txt'
                    data = mac_help
                    changed.add(old)
                dst.writestr(item, data)
        assert any(p.endswith('READ ME FIRST.txt') for p in changed)
        with zipfile.ZipFile(prior) as src, zipfile.ZipFile(package) as dst:
            assert dst.testzip() is None
            for item in src.infolist():
                if item.filename not in changed:
                    assert src.read(item) == dst.read(item.filename), item.filename
            for name_in_zip in dst.namelist():
                if name_in_zip.endswith(('READ ME FIRST.txt', 'MAC FIRST RUN.txt')):
                    assert not re.search(r'[\u3400-\u9fff]', dst.read(name_in_zip).decode('utf-8'))
        digest = hashlib.sha256(package.read_bytes()).hexdigest()
        sums.append(f'{digest}  {name}')
        report.append({'name': name, 'sha256': digest, 'other_file_bytes_unchanged': True,
                       'zip_integrity': 'passed', 'readme_chinese_characters': 0})
    (folder / 'SHA256SUMS.txt').write_text('\n'.join(sums) + '\n', encoding='ascii')
    (folder / 'READ-ME-FIRST-0.4.11.txt').write_bytes(instructions)
    (folder / 'english-readme-verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    import sys
    refresh(Path(sys.argv[1]))
