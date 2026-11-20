#!/usr/bin/env bash
# Run after setup_ubuntu.sh fails to resolve MixinGradle:dcfaf61.
set -euo pipefail
cd "$(dirname "$0")/.."
project_dir="$PWD"
mkdir -p outputs .runtime
exec > >(tee -a outputs/minerl-recovery.log) 2>&1
source "$HOME/miniforge3/etc/profile.d/conda.sh"
conda activate minecraft-parkour
python -c 'import sys; assert sys.version_info[:2] == (3, 8), "Expected Python 3.8"'
java8_compiler="$(find /usr/lib/jvm -path '*/java-8-*/bin/javac' -print -quit)"
[[ -n "$java8_compiler" ]] || { echo 'Java 8 JDK is missing.' >&2; exit 1; }
export JAVA_HOME="$(dirname "$(dirname "$java8_compiler")")"
export PATH="$JAVA_HOME/bin:$PATH"
java -version
javac -version

# Keep recovery sources separate from the project and retain them for retries.
if [[ ! -d .runtime/minerl-0.4.4-source ]]; then
  git clone --depth 1 --branch v0.4.4 https://github.com/minerllabs/minerl.git \
    .runtime/minerl-0.4.4-source
fi
if [[ ! -d .runtime/MixinGradle-source ]]; then
  git clone https://github.com/SpongePowered/MixinGradle.git .runtime/MixinGradle-source
fi
minerl_source="$project_dir/.runtime/minerl-0.4.4-source"
mixin_source="$project_dir/.runtime/MixinGradle-source"
git -C "$mixin_source" checkout --detach dcfaf61
git -C "$mixin_source" rev-parse HEAD
git -C "$minerl_source" rev-parse HEAD

# Compile the original plugin sources with MineRL's Gradle 4.10.2 wrapper.
# A minimal build avoids the old publishing/license plugins, which are not
# needed to produce the runtime jar. Preserve the dependencies and plugin marker.
cat > "$mixin_source/recovery.gradle" <<'GRADLE'
apply plugin: 'groovy'
apply plugin: 'maven'
group = 'com.github.SpongePowered'
version = 'dcfaf61'
archivesBaseName = 'MixinGradle'
sourceCompatibility = '1.8'
targetCompatibility = '1.8'
repositories { mavenCentral() }
dependencies {
    compile gradleApi()
    compile localGroovy()
    compile 'com.google.guava:guava:17.0'
    compile 'org.ow2.asm:asm-debug-all:5.0.3'
}
processResources { from 'LICENSE.txt' }
install {
    repositories.mavenInstaller.pom.artifactId = 'MixinGradle'
}
GRADLE
minecraft_source="$minerl_source/minerl/Malmo/Minecraft"
bash "$minecraft_source/gradlew" --no-daemon -p "$mixin_source" -b "$mixin_source/recovery.gradle" install

# Add local Maven only to this copy of MineRL, preserving its dependency pin.
python - "$minecraft_source/build.gradle" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
anchor = 'buildscript {\n    repositories {'
patched = anchor + '\n        mavenLocal() // parkour recovery: upstream dcfaf61 built locally'
if patched not in text:
    if text.count(anchor) != 1:
        raise RuntimeError('Unexpected MineRL build.gradle; refusing to patch')
    path.write_text(text.replace(anchor, patched, 1))
PY
# ForgeGradle's legacy asset task hardcodes HTTP. Preload its supported local
# Minecraft cache over HTTPS so the task copies verified files without HTTP.
python -u - <<'PY'
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha1
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen

def fetch(url, expected_hash=None, expected_size=None):
    if not url.startswith('https://'):
        raise RuntimeError('Refusing non-HTTPS download: ' + url)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                if not response.geturl().startswith('https://'):
                    raise RuntimeError('Download redirected away from HTTPS')
                data = response.read()
            if expected_hash and sha1(data).hexdigest() != expected_hash:
                raise RuntimeError('Checksum mismatch: ' + url)
            if expected_size is not None and len(data) != expected_size:
                raise RuntimeError('Size mismatch: ' + url)
            return data
        except Exception:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)

manifest = json.loads(fetch('https://launchermeta.mojang.com/mc/game/version_manifest.json'))
version = next(v for v in manifest['versions'] if v['id'] == '1.11.2')
metadata = json.loads(fetch(version['url'], version.get('sha1')))
index_info = metadata['assetIndex']
index = json.loads(fetch(index_info['url'], index_info['sha1'], index_info['size']))
cache = Path.home() / '.minecraft' / 'assets' / 'objects'

def ensure_asset(asset):
    digest, size = asset['hash'], asset['size']
    if not re.fullmatch('[0-9a-f]{40}', digest):
        raise RuntimeError('Invalid asset digest')
    target = cache / digest[:2] / digest
    if target.is_file():
        data = target.read_bytes()
        if len(data) == size and sha1(data).hexdigest() == digest:
            return
    data = fetch('https://resources.download.minecraft.net/' + digest[:2] + '/' + digest,
                 digest, size)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix('.parkour-download')
    temporary.write_bytes(data)
    temporary.replace(target)

assets = {a['hash']: a for a in index['objects'].values()}
print('Caching {} Minecraft assets over HTTPS...'.format(len(assets)), flush=True)
with ThreadPoolExecutor(max_workers=6) as pool:
    futures = [pool.submit(ensure_asset, asset) for asset in assets.values()]
    for count, future in enumerate(as_completed(futures), 1):
        future.result()
        if count % 50 == 0 or count == len(futures):
            print('Verified assets: {}/{}'.format(count, len(futures)), flush=True)
PY
python -m pip install -v --no-build-isolation --no-deps "$minerl_source"
python -m pip install -r requirements-runtime.txt
python -m pip check
python -m pip freeze > outputs/runtime-lock.txt
conda env export > outputs/environment.yml
python -m parkour doctor
echo 'Recovery installation finished. Next: unit tests, then live smoke (no training).'
